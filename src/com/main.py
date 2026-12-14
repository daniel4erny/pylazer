import asyncio
import json
import os

import httpx

WEB_URL = os.getenv("WEB_URL", "http://localhost:8000")
EVENTS_PATH = os.getenv("EVENTS_PATH", "/api/events")
EVENTS_URL = f"{WEB_URL.rstrip('/')}{EVENTS_PATH}"


async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            async for line in reader:
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    print("gg")
                    continue

                try:
                    response = await client.post(EVENTS_URL, json=data)
                    response.raise_for_status()
                except httpx.HTTPError as exc:
                    print(f"forward to web failed: {exc}")
    finally:
        writer.close()
        await writer.wait_closed()


async def main() -> None:
    server = await asyncio.start_server(handle, "0.0.0.0", 9000)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
