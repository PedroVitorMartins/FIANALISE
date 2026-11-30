import hashlib, json, os, time, uuid
from functools import wraps
from pathlib import Path
import requests
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, request, send_from_directory, session
from google.auth.transport.requests import Request
from google.oauth2 import id_token
from waitress import serve
from backend.db import ROOT, DATA, database, initialize, end_db
from backend.analysis import pages_from_pdf, analyze
from backend.billing import PLANS, mp, entitlement

load_dotenv(ROOT / ".env")
BASE = os.getenv("APP_URL","http://localhost:5000").rstrip("/")
app = Flask(__name__, static_folder=None)
app.config.update(MAX_CONTENT_LENGTH=12*1024*1024, SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=BASE.startswith("https:"))
app.secret_key = os.getenv("SESSION_SECRET")
if not app.secret_key or len(app.secret_key) < 32:
    if not BASE.startswith("http://localhost:") and not BASE.startswith("http://127.0.0.1:"):
        raise RuntimeError("Defina SESSION_SECRET para produção.")
    import secrets
    DATA.mkdir(exist_ok=True)
    secret_file = DATA / "local-session.key"
    if not secret_file.exists():
        secret_file.write_text(secrets.token_hex(32))
    app.secret_key = secret_file.read_text().strip()
app.teardown_appcontext(end_db)
with app.app_context():
    initialize()

@app.before_request
def check_origin():
    if request.method == "POST" and request.headers.get("Origin") != BASE:
        abort(403)

@app.after_request
def protect(resp):
    resp.headers["X-Content-Type-Options"]="nosniff"
    resp.headers["Referrer-Policy"]="strict-origin-when-cross-origin"
    if request.path.startswith("/api/"):
        resp.headers["Cache-Control"]="no-store"
    return resp

def login_required(fn):
    @wraps(fn)
    def wrapper(*args,**kwargs):
        if not session.get("uid"):
            return jsonify(error="Entre com Google para continuar."),401
        return fn(*args,**kwargs)
    return wrapper

@app.errorhandler(ValueError)
def invalid(e):
    return jsonify(error=str(e)),400

@app.errorhandler(requests.RequestException)
def upstream(e):
    return jsonify(error="O serviço externo não concluiu a operação. Tente novamente."),503

@app.get("/")
def home():
    return send_from_directory(ROOT/"public","index.html")

@app.get("/<path:name>")
def asset(name):
    return send_from_directory(ROOT/"public",name)

@app.get("/api/config")
def config():
    return jsonify(client=os.getenv("GOOGLE_CLIENT_ID",""),user=session.get("email"))

@app.post("/api/login")
def login():
    client = os.getenv("GOOGLE_CLIENT_ID")
    if not client:
        raise ValueError("Configure GOOGLE_CLIENT_ID no servidor.")
    try:
        profile = id_token.verify_oauth2_token(request.json["credential"],Request(),client)
    except (KeyError,ValueError):
        abort(401)
    if not profile.get("email_verified"):
        abort(401)
    db = database()
    db.execute("INSERT INTO users VALUES(?,?) ON CONFLICT(id) DO UPDATE SET email=excluded.email",
               (profile["sub"],profile["email"]))
    db.commit()
    session.clear()
    session.update(uid=profile["sub"],email=profile["email"])
    return jsonify(ok=True)

@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)

@app.get("/api/account")
@login_required
def account():
    owner=session["uid"]
    plan, cycle, limit=entitlement(owner)
    used=database().execute("SELECT COUNT(*) FROM reports WHERE owner=? AND cycle=?",(owner,cycle)).fetchone()[0]
    return jsonify(plan=plan,remaining=None if limit is None else max(0,limit-used))

@app.post("/api/checkout/<plan>")
@login_required
def checkout(plan):
    if plan not in PLANS: abort(404)
    if not BASE.startswith("https://"):
        raise ValueError("Configure uma APP_URL HTTPS pública para o checkout.")
    owner=session["uid"]
    active,_,_=entitlement(owner)
    if active != "gratis": raise ValueError("Já existe uma assinatura paga neste ciclo.")
    db=database()
    previous=db.execute("SELECT * FROM subscriptions WHERE owner=? AND provider_id IS NOT NULL ORDER BY created DESC",(owner,)).fetchall()
    for old in previous:
        state=mp("GET","/preapproval/"+old["provider_id"])
        if state.get("status")=="authorized":
            raise ValueError("Uma assinatura já está autorizada. Aguarde a confirmação do pagamento.")
        if state.get("status")=="pending":
            if old["plan"]==plan: return jsonify(url=old["checkout"])
            raise ValueError("Há outro checkout pendente. Cancele-o no Mercado Pago antes de trocar de plano.")
    ref=uuid.uuid4().hex
    now=int(time.time())
    db.execute("BEGIN IMMEDIATE")
    if db.execute("SELECT 1 FROM subscriptions WHERE owner=? AND created>=?",(owner,now-60)).fetchone():
        db.rollback()
        raise ValueError("Um checkout acaba de ser solicitado. Aguarde e tente novamente.")
    db.execute("INSERT INTO subscriptions VALUES(?,?,?,NULL,NULL,?)",(ref,owner,plan,now))
    db.commit()
    sub=mp("POST","/preapproval",json={"reason":"FII Analyzer • "+plan,
        "external_reference":ref,"payer_email":session["email"],"back_url":BASE+"/planos.html",
        "auto_recurring":{"frequency":1,"frequency_type":"months","currency_id":"BRL",
                          "transaction_amount":PLANS[plan][0]},"status":"pending"})
    db.execute("UPDATE subscriptions SET provider_id=?,checkout=? WHERE ref=?",(sub["id"],sub["init_point"],ref))
    db.commit()
    return jsonify(url=sub["init_point"])

@app.get("/api/reports")
@login_required
def reports():
    rows=database().execute("SELECT id,created,content FROM reports WHERE owner=? ORDER BY created DESC",(session["uid"],))
    return jsonify([{"id":r["id"],"created":r["created"],"ticker":json.loads(r["content"]).get("ticker","Relatório")} for r in rows])

@app.get("/api/reports/<rid>")
@login_required
def report(rid):
    row=database().execute("SELECT content FROM reports WHERE owner=? AND id=?",(session["uid"],rid)).fetchone()
    if not row: abort(404)
    return jsonify(json.loads(row[0]))

@app.get("/api/pdf/<rid>")
@login_required
def pdf(rid):
    row=database().execute("SELECT digest FROM reports WHERE owner=? AND id=?",(session["uid"],rid)).fetchone()
    if not row: abort(404)
    return send_from_directory(DATA/"pdf",row[0]+".pdf",mimetype="application/pdf")

@app.post("/api/analyze")
@login_required
def upload():
    file=request.files.get("pdf")
    if not file: raise ValueError("Selecione um PDF.")
    raw=file.read()
    if not raw.startswith(b"%PDF-"): raise ValueError("Arquivo PDF inválido.")
    owner=session["uid"]
    digest=hashlib.sha256(raw).hexdigest()
    db=database()
    existing=db.execute("SELECT id FROM reports WHERE owner=? AND digest=?",(owner,digest)).fetchone()
    if existing: return jsonify(id=existing[0])
    plan,cycle,limit=entitlement(owner)
    token=uuid.uuid4().hex
    now=int(time.time())
    db.execute("BEGIN IMMEDIATE")
    db.execute("DELETE FROM locks WHERE expires<?",(now,))
    if db.execute("SELECT 1 FROM locks WHERE owner=?",(owner,)).fetchone():
        db.rollback()
        return jsonify(error="Você já tem uma análise em andamento."),409
    used=db.execute("SELECT COUNT(*) FROM reports WHERE owner=? AND cycle=?",(owner,cycle)).fetchone()[0]
    if limit is not None and used>=limit:
        db.rollback()
        return jsonify(error="Sua franquia terminou. Escolha um plano.",plans=True),402
    db.execute("INSERT INTO locks VALUES(?,?,?)",(owner,token,now+900))
    db.commit()
    try:
        result=analyze(pages_from_pdf(raw))
        folder=DATA/"pdf"
        folder.mkdir(exist_ok=True)
        tmp=folder/(token+".tmp")
        tmp.write_bytes(raw)
        tmp.replace(folder/(digest+".pdf"))
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM locks WHERE owner=? AND token=?",(owner,token)).fetchone():
            db.rollback()
            raise ValueError("O processamento expirou. Envie novamente.")
        db.execute("INSERT INTO reports VALUES(?,?,?,?,?,?)",(token,owner,digest,cycle,now,json.dumps(result)))
        db.commit()
        return jsonify(id=token)
    finally:
        db.rollback()
        db.execute("DELETE FROM locks WHERE owner=? AND token=?",(owner,token))
        db.commit()

@app.get("/api/quote/<ticker>")
@login_required
def quote(ticker):
    import re
    if not re.fullmatch(r"[A-Z0-9]{4}11",ticker): abort(400)
    token=os.getenv("BRAPI_TOKEN")
    if not token: return jsonify({}),200
    data=requests.get("https://brapi.dev/api/quote/"+ticker,params={"token":token},timeout=12)
    data.raise_for_status()
    item=data.json()["results"][0]
    if item.get("symbol")!=ticker or not item.get("regularMarketTime") or not item.get("regularMarketPrice"):
        return jsonify({})
    return jsonify(price=item["regularMarketPrice"],time=item["regularMarketTime"])

if __name__=="__main__":
    serve(app,host=os.getenv("HOST","127.0.0.1"),port=int(os.getenv("PORT","5000")),threads=8)
