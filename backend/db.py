import sqlite3
from pathlib import Path
from flask import g

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "instance"

def database():
    if "db" not in g:
        DATA.mkdir(exist_ok=True)
        db = sqlite3.connect(DATA / "app.sqlite3", timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        g.db = db
    return g.db

def initialize():
    database().executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS subscriptions(
      ref TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users, plan TEXT NOT NULL,
      provider_id TEXT, checkout TEXT, created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS reports(
      id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users, digest TEXT NOT NULL,
      cycle TEXT NOT NULL, created INTEGER NOT NULL, content TEXT NOT NULL,
      UNIQUE(owner,digest));
    CREATE INDEX IF NOT EXISTS reports_usage ON reports(owner,cycle);
    CREATE TABLE IF NOT EXISTS locks(owner TEXT PRIMARY KEY, token TEXT, expires INTEGER);
    """)

def end_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()
