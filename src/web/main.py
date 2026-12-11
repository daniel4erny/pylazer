import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException

DB_PATH = os.getenv("DB_PATH", "events.db")

app = FastAPI(title="web")


def query(sql: str, params: dict | None = None) -> list[dict]:
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.row_factory = sqlite3.Row
        with db:  # commit
            return [dict(row) for row in db.execute(sql, params or {})]


query("""
CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    received_at TEXT,
    ts          REAL,
    level       TEXT,
    logger      TEXT,
    msg         TEXT,
    remote_ip   TEXT,
    client_ip   TEXT,
    proto       TEXT,
    method      TEXT,
    host        TEXT,
    uri         TEXT,
    user_agent  TEXT,
    referer     TEXT,
    status      INTEGER,
    size        INTEGER,
    bytes_read  INTEGER,
    duration    REAL,
    raw         TEXT
)
""")


def save_event(data: dict[str, Any]) -> None:
    request = data.get("request") or {}
    headers = request.get("headers") or {}

    row: dict[str, Any] = {"received_at": datetime.now(timezone.utc).isoformat()}
    for key in ("ts", "level", "logger", "msg", "status", "size", "bytes_read", "duration"):
        row[key] = data.get(key)
    for key in ("remote_ip", "client_ip", "proto", "method", "host", "uri"):
        row[key] = request.get(key)
    # Caddy sends every header as a list
    row["user_agent"] = ", ".join(headers.get("User-Agent") or []) or None
    row["referer"] = ", ".join(headers.get("Referer") or []) or None
    row["raw"] = json.dumps(data)

    columns = ", ".join(row)
    values = ", ".join(f":{key}" for key in row)
    query(f"INSERT INTO events ({columns}) VALUES ({values})", row)


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/api/events", status_code=201)
def create_event(data: dict) -> dict:
    save_event(data)
    return {"ok": True}


@app.get("/api/events/all")
def list_events() -> list[dict]:
    return query("SELECT * FROM events ORDER BY id")

@app.get("/api/lenght")
def len_events() -> int:
    with closing(sqlite3.connect(DB_PATH)) as db:
        cursor = db.cursor()
        count = count = cursor.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    return count

@app.get("/api/events")
def last_hundred() -> list[dict]:
    return query("select * from events order by rowid desc LIMIT 100")
