"""
Minimal liveness HTTP server for processes that have no WebSocket port.
GET <any path> → 200 {"status": "ok"}
"""
from __future__ import annotations

import asyncio
import json


async def serve_health(host: str = "0.0.0.0", port: int = 8080) -> None:
    server = await asyncio.start_server(_handle, host, port)
    async with server:
        await server.serve_forever()


async def _handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        await reader.read(4096)  # consume the request
        body = json.dumps({"status": "ok"}).encode()
        response = (
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: application/json\r\n"
            b"Content-Length: " + str(len(body)).encode() + b"\r\n"
            b"Connection: close\r\n\r\n"
        ) + body
        writer.write(response)
        await writer.drain()
    finally:
        writer.close()
