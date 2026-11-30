import os
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import requests
from .db import database

PLANS = {"investidor": (19.90, 30), "ilimitado": (39.90, None)}
API = "https://api.mercadopago.com"

def mp(method, path, **kwargs):
    token = os.getenv("MERCADO_PAGO_ACCESS_TOKEN")
    if not token:
        raise ValueError("Configure o Access Token do Mercado Pago no servidor.")
    response = requests.request(method, API + path, headers={"Authorization":"Bearer " + token},
                                timeout=15, **kwargs)
    response.raise_for_status()
    return response.json()

def entitlement(owner):
    db = database()
    rows = db.execute("SELECT * FROM subscriptions WHERE owner=? AND provider_id IS NOT NULL ORDER BY created DESC", (owner,))
    now = datetime.now(timezone.utc)
    for row in rows:
        items = mp("GET", "/authorized_payments/search", params={
            "preapproval_id":row["provider_id"], "limit":12,
            "sort":"date_created:desc"}).get("results", [])
        for entry in items:
            payment_id = (entry.get("payment") or {}).get("id")
            if not payment_id or str(entry.get("preapproval_id")) != row["provider_id"]:
                continue
            p = mp("GET", "/v1/payments/" + str(int(payment_id)))
            price, limit = PLANS[row["plan"]]
            if (p.get("status") != "approved" or p.get("currency_id") != "BRL"
                or Decimal(str(p.get("transaction_amount",0))) != Decimal(str(price))
                or float(p.get("transaction_amount_refunded") or 0) > 0):
                continue
            start = datetime.fromisoformat(p["date_approved"].replace("Z","+00:00"))
            from calendar import monthrange
            year = start.year + (start.month == 12)
            month = start.month % 12 + 1
            end = start.replace(year=year, month=month, day=min(start.day, monthrange(year,month)[1]))
            if start <= now < end:
                return row["plan"], "mp:" + str(payment_id), limit
    return "gratis", "trial", 1
