"""A small load balancer that records the MCP messages that go through it.

python balancer.py <port> <port of A> <port of B> [--sticky]

Requests go to A and B in turn. With --sticky, a request with a known session
ID goes to the copy that created the session. LOG names the file to write.
"""

import itertools
import json
import os
import sys

import httpx2
import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import StreamingResponse
from starlette.routing import Route

PORT, PORT_A, PORT_B = (int(port) for port in sys.argv[1:4])
COPIES = {"A": PORT_A, "B": PORT_B}
STICKY = "--sticky" in sys.argv
SESSION = "mcp-session-id"

http = httpx2.AsyncClient(timeout=30)
turn = itertools.cycle(COPIES)
numbers = itertools.count(1)
session_owner: dict[str, str] = {}


def interesting(headers) -> dict[str, str]:
    """The headers that matter to MCP."""
    return {
        name: value
        for name, value in headers.items()
        if name.startswith("mcp-") or name in ("accept", "content-type")
    }


async def forward(request: Request) -> StreamingResponse:
    body = await request.body()
    number = next(numbers)
    session = request.headers.get(SESSION)
    if STICKY and session in session_owner:
        copy = session_owner[session]
    else:
        copy = next(turn)

    host = f"127.0.0.1:{COPIES[copy]}"
    upstream = await http.send(
        http.build_request(
            request.method,
            f"http://{host}/mcp",
            headers={**request.headers, "host": host},
            content=body,
        ),
        stream=True,
    )
    if SESSION in upstream.headers:
        session_owner.setdefault(upstream.headers[SESSION], copy)

    async def relay():
        received = b""
        try:
            async for chunk in upstream.aiter_raw():
                received += chunk
                yield chunk
        finally:
            await upstream.aclose()
            exchange = {
                "n": number,
                "copy": copy,
                "method": request.method,
                "request_headers": interesting(request.headers),
                "request_body": body.decode(),
                "status": upstream.status_code,
                "response_headers": interesting(upstream.headers),
                "response_body": received.decode(),
            }
            with open(os.environ["LOG"], "a") as log:
                log.write(json.dumps(exchange) + "\n")

    return StreamingResponse(
        relay(),
        status_code=upstream.status_code,
        headers=dict(upstream.headers),
    )


app = Starlette(
    routes=[Route("/mcp", forward, methods=["GET", "POST", "DELETE"])],
)

if __name__ == "__main__":
    uvicorn.run(app, port=PORT, log_level="warning")
