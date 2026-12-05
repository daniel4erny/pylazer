from datetime import datetime, timezone

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="web")

events: list[dict] = []


class Event(BaseModel):
    name: str
    payload: dict = Field(default_factory=dict)


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/events", status_code=201)
def create_event(event: Event) -> dict:
    record = {
        "id": len(events) + 1,
        "name": event.name,
        "payload": event.payload,
        "received_at": datetime.now(timezone.utc).isoformat(),
    }
    events.append(record)
    return record


@app.get("/events")
def list_events() -> list[dict]:
    return events
