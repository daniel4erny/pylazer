import asyncio, json

async def handle(reader : asyncio.StreamReader, writer: asyncio.StreamWriter):
    try:
        async for line in reader:
            try:
                data = json.loads(line)
                print(data)
            except:
                print("gg")
    finally:
        writer.close()

async def main():
    server = await asyncio.start_server(handle, "0.0.0.0", 9000)
    async with server:
        await server.serve_forever()

asyncio.run(main())
