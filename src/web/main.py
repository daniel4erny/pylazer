import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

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


@app.post("/api/events", status_code=201) #DO NOT CHANGE EVER NEVER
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


@app.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))


@app.get("/api/stats")
def stats(tz: int = 0) -> dict:
    """Aggregates for the dashboard. tz = browser's UTC offset in minutes, so "today" is local."""
    p = {"mod": f"{int(tz):+d} minutes"}
    t = "datetime(received_at, :mod)"
    today = f"date({t}) = date('now', :mod)"
    return {
        "summary": query(f"""
            SELECT COUNT(*) AS requests,
                   COUNT(DISTINCT client_ip) AS visitors,
                   ROUND(AVG(duration) * 1000, 1) AS avg_ms,
                   COALESCE(SUM(size), 0) AS bytes,
                   SUM(status >= 400) AS errors
            FROM events WHERE {today}""", p)[0],
        "total": query("SELECT COUNT(*) AS n FROM events")[0]["n"],
        "urls": query(f"""
            SELECT host || uri AS url, COUNT(*) AS n FROM events WHERE {today}
            GROUP BY url ORDER BY n DESC LIMIT 12""", p),
        "hosts": query(f"""
            SELECT host, COUNT(*) AS n FROM events WHERE {today}
            GROUP BY host ORDER BY n DESC LIMIT 8""", p),
        "statuses": query(f"""
            SELECT (status / 100) || 'xx' AS status, COUNT(*) AS n FROM events WHERE {today}
            GROUP BY 1 ORDER BY 1""", p),
        "grid": query(f"""
            SELECT date({t}) AS day, CAST(strftime('%H', {t}) AS INTEGER) AS hour, COUNT(*) AS n
            FROM events WHERE date({t}) >= date('now', :mod, '-6 days')
            GROUP BY day, hour""", p),
    }
