"""Hold the same conversation in five setups, and record every HTTP message.

A setup is two copies of orders_server.py behind balancer.py. The setups run at
the same time, each with its own ports and database. Writes recording.json, and
puts the same data into conversation.html.
"""

import asyncio
import json
import os
import secrets
import sqlite3
import sys
import tempfile
from pathlib import Path

from mcp import Client
from mcp.shared.exceptions import MCPError
from mcp.types import ElicitationCapability, ElicitResult, Implementation

HERE = Path(__file__).parent
FIRST_PORT = 8200
KEY = secrets.token_hex(32)
DATA_TAG = '<script type="application/json" id="recording">'

# name: (client mode, server flags, balancer flags, key shared by the copies)
SETUPS = {
    "old, round robin": ("legacy", [], [], None),
    "old, sticky sessions": ("legacy", [], ["--sticky"], None),
    "old, no sessions": ("legacy", ["--stateless"], [], None),
    "new, no shared key": ("auto", [], [], None),
    "new, shared key": ("auto", [], [], KEY),
}


async def choose_card(context, params) -> ElicitResult:
    await asyncio.sleep(0.3)  # the user thinks
    return ElicitResult(action="accept", content={"refund_to": "card"})


async def converse(url: str, mode: str) -> dict[str, str]:
    """List the tools, look up the order, and cancel it."""
    client = Client(
        url,
        mode=mode,
        client_info=Implementation(name="shop-assistant", version="1.0"),
        elicitation_callback=choose_card,
        elicitation_capabilities=ElicitationCapability(),
        read_timeout_seconds=10,
        # Otherwise the client lists the tools again whenever a list failed.
        validate_tool_results=False,
    )
    order = {"order_id": "ORD-8817"}
    outcome = {}
    async with client:
        steps = {
            "tools/list": lambda: client.list_tools(),
            "get_order": lambda: client.call_tool("get_order", order),
            "cancel_order": lambda: client.call_tool("cancel_order", order),
        }
        for name, step in steps.items():
            try:
                result = await step()
                failed = getattr(result, "is_error", False)
                outcome[name] = "error result" if failed else "ok"
            except MCPError as error:
                outcome[name] = str(error)
    return outcome


async def wait_until_ready(port: int) -> None:
    for _ in range(300):
        try:
            _, writer = await asyncio.open_connection("127.0.0.1", port)
        except OSError:
            await asyncio.sleep(0.05)
        else:
            writer.close()
            return
    raise TimeoutError(f"nothing listens on port {port}")


async def run(index: int, name: str, folder: Path) -> dict:
    mode, server_flags, balancer_flags, key = SETUPS[name]
    port, port_a, port_b = (FIRST_PORT + 10 * index + i for i in range(3))
    database, log = folder / f"{index}.db", folder / f"{index}.jsonl"
    with sqlite3.connect(database) as db:
        db.executescript((HERE / "orders.sql").read_text())

    env = os.environ | {"ORDERS_DB": str(database), "LOG": str(log)}
    env.pop("STATE_KEY", None)
    if key:
        env["STATE_KEY"] = key
    commands = [
        ["orders_server.py", port_a, *server_flags],
        ["orders_server.py", port_b, *server_flags],
        ["balancer.py", port, port_a, port_b, *balancer_flags],
    ]
    processes = [
        await asyncio.create_subprocess_exec(
            sys.executable,
            *map(str, command),
            cwd=HERE,
            env=env,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        for command in commands
    ]
    try:
        await asyncio.gather(*map(wait_until_ready, (port, port_a, port_b)))
        outcome = await converse(f"http://127.0.0.1:{port}/mcp", mode)
    finally:
        for process in processes:
            process.terminate()
        await asyncio.gather(*(process.wait() for process in processes))

    query = "SELECT status FROM orders WHERE id = 'ORD-8817'"
    with sqlite3.connect(database) as db:
        status = db.execute(query).fetchone()[0]
    exchanges = [json.loads(line) for line in log.read_text().splitlines()]
    exchanges.sort(key=lambda exchange: exchange["n"])
    return {"outcome": outcome, "order": status, "exchanges": exchanges}


def embed(recording: dict, page: Path) -> None:
    """Replace the recording inside the interactive figure."""
    before, rest = page.read_text().split(DATA_TAG)
    after = rest.split("</script>", 1)[1]
    data = json.dumps(recording, separators=(",", ":")).replace("</", "<\\/")
    page.write_text(f"{before}{DATA_TAG}{data}</script>{after}")


async def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        runs = await asyncio.gather(
            *(run(i, name, Path(folder)) for i, name in enumerate(SETUPS))
        )
    recording = dict(zip(SETUPS, runs))
    path = HERE / "recording.json"
    path.write_text(json.dumps(recording, indent=1) + "\n")
    embed(recording, HERE / "conversation.html")
    for name, result in recording.items():
        print(f"{name}: {len(result['exchanges'])} HTTP requests")
        for step, outcome in result["outcome"].items():
            print(f"  {step:<13} {outcome}")
        print(f"  the order is  {result['order']}")


if __name__ == "__main__":
    asyncio.run(main())
