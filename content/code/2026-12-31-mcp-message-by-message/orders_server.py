"""An MCP server for a shop's orders, with two tools.

python orders_server.py                     over stdio
python orders_server.py <port>              over Streamable HTTP
python orders_server.py <port> --stateless  without old-style sessions

Create the database first: sqlite3 orders.db < orders.sql
"""

import os
import sqlite3
import sys
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.resolve import Elicit, Resolve
from mcp.server.request_state import RequestStateSecurity
from mcp.types import ToolAnnotations
from pydantic import BaseModel

DB = os.environ.get("ORDERS_DB", "orders.db")

# Every copy of the server needs the same key. Without one, the SDK makes up
# a random key when the process starts.
STATE_KEY = os.environ.get("STATE_KEY")

mcp = MCPServer(
    "orders",
    version="1.0",
    instructions="Look up and cancel the shop's orders.",
    request_state_security=(
        RequestStateSecurity(keys=[STATE_KEY]) if STATE_KEY else None
    ),
)


class Order(BaseModel):
    order_id: str
    item: str
    total_eur: float
    status: str


class Refund(BaseModel):
    refund_to: Literal["card", "store_credit"]


def find_order(order_id: str) -> Order:
    query = "SELECT item, total_eur, status FROM orders WHERE id = ?"
    with sqlite3.connect(DB) as db:
        row = db.execute(query, (order_id,)).fetchone()
    if row is None:
        raise ToolError(f"No order {order_id}.")
    item, total_eur, status = row
    return Order(
        order_id=order_id,
        item=item,
        total_eur=total_eur,
        status=status,
    )


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def get_order(order_id: str) -> Order:
    """Get an order's item, total, and status by its ID."""
    return find_order(order_id)


def ask_refund(order_id: str) -> Elicit[Refund]:
    order = find_order(order_id)
    if order.status != "processing":
        raise ToolError(f"{order_id} is {order.status}, can't cancel it.")
    return Elicit(f"Refund {order.total_eur:.2f} EUR to:", Refund)


@mcp.tool(annotations=ToolAnnotations(destructiveHint=True))
def cancel_order(
    order_id: str,
    refund: Annotated[Refund, Resolve(ask_refund)],
) -> str:
    """Cancel an order that hasn't shipped yet, and refund it."""
    update = "UPDATE orders SET status = 'cancelled' WHERE id = ?"
    with sqlite3.connect(DB) as db:
        db.execute(update, (order_id,))
    return f"{order_id} is cancelled. Refund to: {refund.refund_to}."


if __name__ == "__main__":
    if len(sys.argv) == 1:
        mcp.run()
    else:
        mcp.run(
            transport="streamable-http",
            port=int(sys.argv[1]),
            stateless_http="--stateless" in sys.argv,
        )
