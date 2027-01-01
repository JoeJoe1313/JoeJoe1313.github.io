---
Title: MCP, Message by Message
Date: 2026-12-31 19:00
Category: Computer Science
Tags: cs, ai, llm, mcp, http, python
Slug: mcp-message-by-message
Status: published
---

[TOC]

When you ask an AI assistant to cancel an order, and the order really gets cancelled, a handful of small JSON messages have travelled between the assistant and the shop. The [Model Context Protocol](https://modelcontextprotocol.io/specification/2026-07-28) (MCP) defines what these messages look like. In this post we are going to follow one question from the user to the final answer, and read every message on the way.

There is a second reason to look this closely. The revision of July 2026 [removed the handshake and the sessions](https://modelcontextprotocol.io/specification/2026-07-28/changelog) from MCP and made it a **stateless** protocol: a server doesn't have to remember anything from one request to the next. I wanted to see what that changes in practice. So in the second half we hold the same conversation with the old protocol, put two copies of the server behind a load balancer, and look at what breaks.

For a shorter introduction, see [API Requests vs. MCP]({filename}/tech-notes/2026-11-16-api-requests-vs-mcp.md). [Building an MCP Server]({filename}/study-notes/2026-12-08-building-an-mcp-server.md) covers the server side in more detail.

!!! note
    "New" means the 2026-07-28 revision of the specification, and "old" means the one before it, 2025-11-25. Everything was run with version 2.4.1 of the Python SDK, `mcp`, which speaks both. The code: [orders_server.py]({static}/code/2026-12-31-mcp-message-by-message/orders_server.py), [orders.sql]({static}/code/2026-12-31-mcp-message-by-message/orders.sql), [shop_assistant.py]({static}/code/2026-12-31-mcp-message-by-message/shop_assistant.py), [balancer.py]({static}/code/2026-12-31-mcp-message-by-message/balancer.py), and [experiments.py]({static}/code/2026-12-31-mcp-message-by-message/experiments.py). The recorded messages are in [recording.json]({static}/code/2026-12-31-mcp-message-by-message/recording.json). In the text they are shortened, and some keys are reordered.

# The Example

## Who Talks to Whom?

MCP has three roles. The **host** is the AI application. It creates an MCP **client** for each **server** it wants to use, and the server gives access to something, in our case the orders of a small shop. **Figure 1** below shows them together with the user and the model.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-31-mcp-message-by-message/who_speaks_mcp.svg" width="760" height="330" class="zoomable" style="display: block; margin: 0 auto" alt="A user chats with the host, shop_assistant.py. Inside the host, a chat loop sends tool definitions and results to the model, and gets text or proposed calls back. The loop runs calls through an MCP client, which talks JSON-RPC with the MCP server, orders_server.py. Only this link is MCP. The server uses SQL to reach the order database.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The roles in our example, and the one link that is MCP</figcaption>
</figure>

It is worth noticing how small the MCP part is. **The model never speaks MCP.** It receives tool definitions in the format of its own API, and it can only propose a call. The host decides whether the call runs, and only then does the client send a message to the server.

## The Orders Server

Our server has two tools. `get_order` looks up an order, and `cancel_order` cancels one that hasn't shipped yet. This is the heart of it:

```python
class Refund(BaseModel):
    refund_to: Literal["card", "store_credit"]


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
```

The interesting part is the `refund` parameter. Before the shop cancels an order, it has to know where the money goes, and only the customer can say that. So the server asks. MCP calls this **elicitation**, and `Resolve(ask_refund)` tells the SDK to fill the parameter with the answer to that question.

## The Whole Conversation

The host is a loop of about 100 lines around a model. I used Qwen3-4B, which runs locally. Let's start the conversation:

```bash
sqlite3 orders.db < orders.sql
uv run shop_assistant.py "uv run orders_server.py" \
    "Has my order ORD-8817 shipped? If it hasn't, please cancel it."
```

which would result in (with the two long lines wrapped):

```text
[model proposes] get_order({'order_id': 'ORD-8817'})
[tool result] {"order_id":"ORD-8817","item":"Desk lamp",
    "total_eur":49.0,"status":"processing"}
[model proposes] cancel_order({'order_id': 'ORD-8817'})
[host asks] Run cancel_order({'order_id': 'ORD-8817'})? [y/n] y
[server asks] Refund 49.00 EUR to: [card/store_credit] card
[tool result] ORD-8817 is cancelled. Refund to: card.
[model] Your order ORD-8817 has been successfully cancelled, and a
    refund has been initiated to your card.
```

The user was asked twice, by two different parties. First **the host** asked for permission to run a tool that changes something. The specification says there [should always be a human](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) who can deny a tool call. Then **the server** asked for a piece of information it was missing.

Behind these lines, the client sent exactly five requests to the server. **Figure 2** shows where each one belongs.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-31-mcp-message-by-message/five_messages.svg" width="760" height="740" class="zoomable" style="display: block; margin: 0 auto" alt="A sequence diagram of the user, the model, the MCP client, and the MCP server. Request 1, server/discover, returns versions and capabilities. Request 2, tools/list, returns get_order and cancel_order. The user asks whether ORD-8817 has shipped and to cancel it if not. The model proposes get_order. Request 3, tools/call get_order, returns processing. The model proposes cancel_order, and the user allows it. Request 4, tools/call cancel_order, returns that input is required. The user picks card. Request 5, tools/call cancel_order again, returns cancelled. The model writes the answer.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 2.</strong> The five MCP requests, and what happens between them</figcaption>
</figure>

# The Five Requests

The messages are [JSON-RPC 2.0](https://www.jsonrpc.org/specification): a request has an `id`, a `method`, and `params`, and the response repeats the `id`. They are the same over both of MCP's transports. Over **stdio**, the client starts the server as a subprocess, and each message is one line on its standard input or output. Over **Streamable HTTP**, each request is a POST to a single URL.

!!! note
    Over stdio you can read the messages of any server yourself, by starting it as `tee in.jsonl | python orders_server.py | tee out.jsonl`.

## Request 1: Who Are You?

The client begins with `server/discover`:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "server/discover",
  "params": {
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientInfo": {
        "name": "shop-assistant",
        "version": "1.0"
      },
      "io.modelcontextprotocol/clientCapabilities": {
        "elicitation": {}
      }
    }
  }
}
```

The method has no parameters of its own, so all we see is `_meta`. It says which version of the protocol the client speaks, who it is, and what it can do. Our client declares one capability, `elicitation`: it is able to ask its user a question. The server answers with the same kind of information about itself:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "resultType": "complete",
    "supportedVersions": ["2026-07-28"],
    "capabilities": { "tools": { "listChanged": true } },
    "instructions": "Look up and cancel the shop's orders.",
    "_meta": {
      "io.modelcontextprotocol/serverInfo": {
        "name": "orders",
        "version": "1.0"
      }
    }
  }
}
```

This looks like a handshake, but it isn't one. The request is [optional](https://modelcontextprotocol.io/specification/2026-07-28/server/discover), and the server doesn't write down who called. That is why `_meta` is in **every** request that follows. From here on I leave it out of the examples, together with `jsonrpc`.

## Request 2: What Can You Do?

Next, the client sends `tools/list`, and gets the definitions of both tools. This is the one of `cancel_order`:

```json
{
  "name": "cancel_order",
  "description": "Cancel an order that hasn't shipped yet, and refund it.",
  "inputSchema": {
    "type": "object",
    "properties": { "order_id": { "type": "string" } },
    "required": ["order_id"]
  },
  "annotations": { "destructiveHint": true }
}
```

The SDK built it from the Python function: the docstring became the description, and the type hints became the schema. But something is missing. The function has two parameters, and the schema has only `order_id`. The model will never learn that `refund` exists, so it can't make up a value for it.

The host now rewrites the definitions for the model's API and sends them along with the user's question. This is the point where MCP pauses and the model works.

## Request 3: Look Up the Order

The model proposes `get_order`. It is a read-only tool, so our host runs it without asking, and the client sends `tools/call`. **Figure 3** shows the request as it travels over HTTP, without the routine headers.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-31-mcp-message-by-message/request_anatomy.svg" width="760" height="432" class="zoomable" style="display: block; margin: 0 auto" alt="An HTTP POST request in four parts. The headers MCP-Protocol-Version, Mcp-Method, and Mcp-Name are copied from the body, so that a balancer can read them without parsing JSON. The envelope has jsonrpc 2.0 and id 3, which the response repeats. The call has the method tools/call, the name get_order, and the arguments. The context, in _meta, has the protocol version, the client's name, and its capabilities, which the old protocol sent only once.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 3.</strong> The parts of a tool call over HTTP</figcaption>
</figure>

The request is complete on its own: the call and everything needed to understand it are in one message. To see that this is really true, let's start the server over HTTP with `uv run orders_server.py 8000`, and send the call with `curl`, with no client, no SDK, and nothing before it:

```bash
curl -s http://127.0.0.1:8000/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2026-07-28' \
  -H 'Mcp-Method: tools/call' \
  -H 'Mcp-Name: get_order' \
  -d '{"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
        "name": "get_order", "arguments": {"order_id": "ORD-8817"},
        "_meta": {
          "io.modelcontextprotocol/protocolVersion": "2026-07-28",
          "io.modelcontextprotocol/clientCapabilities": {}}}}'
```

The result comes back twice in one response, as text for the model and as structured data for the program:

```json
{
  "id": 3,
  "result": {
    "resultType": "complete",
    "isError": false,
    "content": [
      {
        "type": "text",
        "text": "{\"order_id\":\"ORD-8817\",\"item\":\"Desk lamp\",...}"
      }
    ],
    "structuredContent": {
      "order_id": "ORD-8817",
      "item": "Desk lamp",
      "total_eur": 49.0,
      "status": "processing"
    }
  }
}
```

## Request 4: A Question Comes Back

The order is still processing, so the model proposes `cancel_order`, and the user allows it. The client sends another `tools/call`, with the same `order_id`. This time the response isn't a result yet:

```json
{
  "id": 4,
  "result": {
    "resultType": "input_required",
    "inputRequests": {
      "__main__:ask_refund": {
        "method": "elicitation/create",
        "params": {
          "mode": "form",
          "message": "Refund 49.00 EUR to:",
          "requestedSchema": {
            "type": "object",
            "properties": {
              "refund_to": {
                "type": "string",
                "enum": ["card", "store_credit"]
              }
            },
            "required": ["refund_to"]
          }
        }
      }
    },
    "requestState": "v1..."
  }
}
```

The `resultType` says that the call isn't finished and that the server needs something first. `inputRequests` holds the question, with a schema from which the host can draw a form. The key `__main__:ask_refund` is the name that the SDK gave to it.

`requestState`, shortened here, is a string of 353 characters that only the server understands. The client has to send it back unchanged, and [must not look inside](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr). We will come back to it.

At this point request 4 is over. The response is complete, the connection can close, and **nothing on the server is waiting**. The order hasn't been touched.

## Request 5: The Same Call, With the Answer

The user picks the card. The client sends the same call again, as a new request with a new `id`, and adds the answer and the `requestState`:

```json
{
  "id": 5,
  "method": "tools/call",
  "params": {
    "name": "cancel_order",
    "arguments": { "order_id": "ORD-8817" },
    "inputResponses": {
      "__main__:ask_refund": {
        "action": "accept",
        "content": { "refund_to": "card" }
      }
    },
    "requestState": "v1..."
  }
}
```

Now the server has everything, and the result is `ORD-8817 is cancelled. Refund to: card.` The specification calls this pattern a **multi round-trip request**. **Figure 4** puts the two halves of `cancel_order` side by side: one parameter comes from the model and the other from the user, and neither needs to know about the other.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-31-mcp-message-by-message/two_sources.svg" width="760" height="330" class="zoomable" style="display: block; margin: 0 auto" alt="The function cancel_order has two parameters. The model fills order_id: it sees the input schema in response 2, and its value ORD-8817 arrives in request 4. The user fills refund: they see the question Refund 49.00 EUR to, with card and store_credit, in response 4, and their answer card arrives in request 5.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 4.</strong> The two parameters of <code>cancel_order</code>, and who fills them</figcaption>
</figure>

## When Something Goes Wrong

There are two kinds of failures, and the difference is who can do something about them. If the tool fails, the response is a normal result with `isError` set to `true`. It goes to the model, which can correct itself or tell the user. If the request itself is wrong, the response is a JSON-RPC `error` with a code, and it is the client's problem. I sent a few bad requests to the server to see both:

| What I sent | Answer | Goes to |
| --- | --- | --- |
| An order that doesn't exist | <code style="white-space: nowrap">isError</code>: "No order ORD-1." | <span style="word-break: normal; overflow-wrap: normal">Model</span> |
| An order that has already shipped | <code style="white-space: nowrap">isError</code>: "ORD-8790 is shipped, can't cancel it." | <span style="word-break: normal; overflow-wrap: normal">Model</span> |
| Protocol version <code style="white-space: nowrap">2027-01-01</code> | Error <code style="white-space: nowrap">-32022</code>, with the supported versions | <span style="word-break: normal; overflow-wrap: normal">Client</span> |
| The header <code style="white-space: nowrap">Mcp-Name: get_order</code> on a call to <code style="white-space: nowrap">cancel_order</code> | Error <code style="white-space: nowrap">-32020</code> | <span style="word-break: normal; overflow-wrap: normal">Client</span> |
| A cancellation from a client that can't ask questions | Error <code style="white-space: nowrap">-32021</code>, with the missing capability | <span style="word-break: normal; overflow-wrap: normal">Client</span> |

The fourth one matters more than it seems. A balancer or a gateway may decide what to allow by looking at the headers only. If the headers could say one thing and the body another, a forbidden call could slip through, so the server [must reject](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) a request where they don't match.

# How It Used to Work

## A Handshake and a Session

Let's hold the same conversation with the old protocol. The SDK can do this with `mode="legacy"`, and `orders_server.py` answers without any changes. Over HTTP, the client now sends eight requests:

| <span style="white-space: nowrap">Request</span> | Purpose |
| --- | --- |
| <code style="white-space: nowrap">initialize</code> | Agree on the version and exchange capabilities. The response has a session ID |
| <code style="white-space: nowrap">GET</code> | Open a stream on which the server can send messages at any time |
| <code style="white-space: nowrap">initialized</code> | Confirm that the handshake is complete |
| <code style="white-space: nowrap">tools/list</code> | List the tools |
| <code style="white-space: nowrap">get_order</code> | Look up the order |
| <code style="white-space: nowrap">cancel_order</code> | Cancel it. The question comes back on the response stream |
| <span style="white-space: nowrap">Answer</span> | Send the answer to the question |
| <code style="white-space: nowrap">DELETE</code> | End the session |

Four of the eight are there only to manage the connection: the first three and the last one. In exchange, the others are very short. This is all of `tools/list`:

```json
{ "jsonrpc": "2.0", "id": 2, "method": "tools/list" }
```

There is no version in it, no client, and no capabilities. The server knows them, because it stored them during `initialize`. The only link to that memory is a header with the session ID, which the client adds to every request.

## A Question on an Open Connection

The bigger difference is in how the server asks its question. In the old protocol the server could send requests too, so while `cancel_order` was running, it sent an `elicitation/create` request to the client. The call stayed open, and the function stayed paused until the answer came. **Figure 5** compares the two.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-31-mcp-message-by-message/while_the_user_thinks.svg" width="760" height="452" class="zoomable" style="display: block; margin: 0 auto" alt="Left, the old protocol: the client calls cancel_order on copy A of the server, and the question comes back on a stream that stays open. While the user thinks, copy A holds the paused function and the stream. The answer must reach copy A, and the result comes back on the same stream. Right, the new protocol: copy A returns the question and a requestState, and the response is complete. While the user thinks, no server holds anything. The client sends cancel_order again with the answer and the requestState, and copy B can finish it.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 5.</strong> What the server holds while the user thinks</figcaption>
</figure>

The user may think for a second, or go and make coffee. In the old protocol, a paused function and an open connection wait for them on one particular machine, and the answer has to find its way back to exactly that machine. With a single server this works well. The trouble starts with the second one.

# Two Copies Behind a Load Balancer

## Five Setups

A service that has to handle more traffic, or survive a crash, runs in several copies behind a **load balancer**. The simplest kind is **round robin**: the first request goes to copy A, the second to copy B, the third to A again. The authors of the change [name exactly this](https://modelcontextprotocol.io/seps/2575-stateless-mcp) as the main problem with the old protocol, so I tried it. `experiments.py` starts two copies of our server behind a small balancer that records every message, and repeats the conversation in five setups:

| <span style="word-break: normal; overflow-wrap: normal">Setup</span> | <span style="word-break: normal; overflow-wrap: normal">List tools</span> | <span style="word-break: normal; overflow-wrap: normal">Look up</span> | <span style="word-break: normal; overflow-wrap: normal">Cancel</span> | <span style="word-break: normal; overflow-wrap: normal">HTTP requests</span> |
| --- | --- | --- | --- | --- |
| <span style="word-break: normal; overflow-wrap: normal">Old, round robin</span> | <span style="word-break: normal; overflow-wrap: normal">404</span> | <span style="word-break: normal; overflow-wrap: normal">Works</span> | <span style="word-break: normal; overflow-wrap: normal">404</span> | <span style="word-break: normal; overflow-wrap: normal">7</span> |
| <span style="word-break: normal; overflow-wrap: normal">Old, sticky sessions</span> | <span style="word-break: normal; overflow-wrap: normal">Works</span> | <span style="word-break: normal; overflow-wrap: normal">Works</span> | <span style="word-break: normal; overflow-wrap: normal">Works</span> | <span style="word-break: normal; overflow-wrap: normal">8</span> |
| <span style="word-break: normal; overflow-wrap: normal">Old, no sessions</span> | <span style="word-break: normal; overflow-wrap: normal">Works</span> | <span style="word-break: normal; overflow-wrap: normal">Works</span> | <span style="word-break: normal; overflow-wrap: normal">Can't ask</span> | <span style="word-break: normal; overflow-wrap: normal">5</span> |
| <span style="word-break: normal; overflow-wrap: normal">New, no shared key</span> | <span style="word-break: normal; overflow-wrap: normal">Works</span> | <span style="word-break: normal; overflow-wrap: normal">Works</span> | <span style="word-break: normal; overflow-wrap: normal">Rejected</span> | <span style="word-break: normal; overflow-wrap: normal">5</span> |
| <span style="word-break: normal; overflow-wrap: normal">New, shared key</span> | <span style="word-break: normal; overflow-wrap: normal">Works</span> | <span style="word-break: normal; overflow-wrap: normal">Works</span> | <span style="word-break: normal; overflow-wrap: normal">Works</span> | <span style="word-break: normal; overflow-wrap: normal">5</span> |

**Figure 6** shows what happens in the first setup and in the last one.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-31-mcp-message-by-message/behind_a_balancer.svg" width="760" height="400" class="zoomable" style="display: block; margin: 0 auto" alt="Left, the old protocol: initialize goes to copy A, which holds the session. tools/list, with the session ID, goes to copy B, which answers 404 Session not found. Right, the new protocol: requests 1, 3, and 5 go to copy A, and 2 and 4 go to copy B. Neither has a session, both have the shared key, and all requests succeed. In both, the copies share the order database.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 6.</strong> Left: old protocol, round robin | Right: new protocol, shared key</figcaption>
</figure>

- **Old, round robin**: `initialize` went to copy A, which keeps the session in its memory. `tools/list` went to copy B, which had never heard of it: `404 Session not found`. Looking up the order worked only because it was A's turn again. The specification tells a client to start a new session after such a 404. Ours didn't, but it wouldn't have helped for long, since the request after that would have gone to the other copy.
- **Old, sticky sessions**: the usual fix is a balancer that reads the session ID and always sends a session to the same copy. It works, but the balancer now has to remember things too, and when a copy crashes, its sessions are gone.
- **Old, no sessions**: sessions were [optional](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports), and without them any copy can answer. But then the server has no way to ask: the call ended with "Cannot send 'elicitation/create': this transport context has no back-channel for server-initiated requests."
- **New, shared key**: five requests, alternating between the copies, and nobody noticed.

## The State Has to Go Somewhere

The fourth setup was a surprise for me. The new protocol is stateless, and still the last request failed, with "Invalid or expired requestState". The reason is a nice illustration of what "stateless" really means.

Between requests 4 and 5, somebody has to remember that a question was asked. The server doesn't, so it hands this memory to the client, as the `requestState`. But the client could change it. The specification therefore tells servers to [treat it as input from an attacker](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr), and to protect it if anything important depends on it. The SDK encrypts it with a key, and unless we give it one, it makes up a random key when the process starts. Copy B sealed the state in request 4, and copy A couldn't open it in request 5.

The fix is one setting, `RequestStateSecurity(keys=[STATE_KEY])`, with the same secret for all copies. It is easy to miss, because everything works on a laptop with one copy, and in production every tool that doesn't ask a question works as well.

What does this seal protect? I tried to cheat with a valid `requestState` from request 4:

- **Changing one character** of it: rejected.
- **Using it for a different order**: rejected. The SDK puts the tool's name and a digest of its arguments inside.
- **Sending request 5 a second time**: the `requestState` was accepted, but `ask_refund` ran again, saw that the order was already cancelled, and refused. The seal doesn't make a request single-use. That is still the job of our own code.

There is also a time limit, which is 10 minutes by default in this version of the SDK. So the user can go and make coffee, but not have lunch.

## See It for Yourself

**Figure 7** replays the recorded messages of all five setups. Step through them with the buttons or the arrow keys. For each message it shows the content, and what each copy of the server has to remember at that moment. Try **Old, sticky sessions** up to the question, and then compare it with **New, shared key**.

<figure style="margin: 1.5rem auto; max-width: 100%">
<iframe src="{static}/code/2026-12-31-mcp-message-by-message/conversation.html" title="Interactive figure: the recorded messages between the client and two copies of the server, in five setups, with the content of each message and what each copy remembers" loading="lazy" style="display: block; width: 100%; height: 600px; box-sizing: border-box; border: 1px solid #dce2e8; border-radius: 10px"></iframe>
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 7.</strong> The same conversation in five setups, message by message</figcaption>
</figure>

# What Does It Cost?

Being stateless isn't free. In the recording:

- **The messages are bigger.** The five new requests have 1,964 bytes of JSON in their bodies, and the eight old ones only 588. About half of the 1,964 bytes is the same `_meta`, sent five times.
- **Some work is done twice.** `ask_refund` ran for request 4 and again for request 5, so code that runs before a question has to be safe to repeat.
- **State that belongs to the application needs a name.** A server that kept a shopping cart in the session now has to return something like a `basket_id`, which the model passes to the next call. This is what the [proposal to remove sessions](https://modelcontextprotocol.io/seps/2567-sessionless-mcp) recommends. Our `order_id` has always worked like this.

I think it is a good trade. A few hundred bytes are nothing next to the text that a model reads, while a server that remembers nothing can be restarted, copied, or replaced between any two requests.

Does it matter for your server? It depends on where it runs:

- Over **stdio**, for one user on one machine, there is one process and no balancer, and you will hardly notice the difference.
- Over **HTTP**, with one copy, the old protocol works too, but the paused calls are lost with every restart.
- Over **HTTP**, with several copies, the new protocol removes the need for sticky sessions. Remember the shared key if your tools ask questions.

The old protocol won't disappear overnight, and a server or a client [may support both](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning). With the Python SDK, both sides already did, without any setting for it.

# Conclusion

MCP turned out to be simpler than I expected: five requests, each one a small JSON message that makes sense by itself. The new revision didn't make the state disappear. It moved it to where it can be seen: the order is in the database, the open question travels with the client, and the server is free to forget. I like protocols that you can understand by reading one message, and now MCP is one of them.
