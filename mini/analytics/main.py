import os

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

WEB_URL = os.getenv("WEB_URL", "http://localhost:8000")

app = FastAPI(title="analytics")


class TrackEvent(BaseModel):
    name: str
    payload: dict = Field(default_factory=dict)


@app.get("/health")
def health() -> dict:
    return {"ok": True, "web_url": WEB_URL}


@app.post("/track", status_code=202)
async def track(event: TrackEvent) -> dict:
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(f"{WEB_URL}/events", json=event.model_dump())
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"web unreachable: {exc}") from exc

    if response.is_error:
        raise HTTPException(status_code=502, detail=response.text)

    return {"forwarded": True, "web_response": response.json()}
