from datetime import datetime, timezone

from fastapi import FastAPI, Request

app = FastAPI(title="web")

events: list[dict] = []


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/events", status_code=201)
async def create_event(request: Request) -> dict:
    data = await request.json()
    record = {
        "id": len(events) + 1,
        "received_at": datetime.now(timezone.utc).isoformat(),
        "data": data,
    }
    events.append(record)
    return record


@app.get("/events")
def list_events() -> list[dict]:
    return events
