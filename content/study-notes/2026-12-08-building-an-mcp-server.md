---
Title: Building an MCP Server
Date: 2026-12-08 10:00
Category: Computer Science
Tags: cs, ai, llm, mcp, study-notes
Slug: building-an-mcp-server
Status: published
Series: CCDV-F Domain 8: Tools and MCP
---

**An MCP server exposes a system's tools, data, and prompt templates over the Model Context Protocol, so that any MCP client, such as Claude Code, the Agent SDK, or the Claude API's MCP connector, can use them without an integration of its own.** See [Build an MCP server](https://modelcontextprotocol.io/docs/2026-07-28/develop/build-server) on the MCP site.

The examples use the Python SDK `mcp` 2.3.0, which supports the 2026-07-28 revision of the specification. [API Requests vs. MCP]({filename}/tech-notes/2026-11-16-api-requests-vs-mcp.md) explains the protocol itself: hosts, clients, servers, and the `tools/list` and `tools/call` methods.

## What problem does it solve?

The support assistant from the [earlier notes]({filename}/study-notes/2026-12-08-designing-tools-for-claude.md) runs on the Claude API, with `orders_get` as a client tool. Now the engineers want the same lookup in Claude Code, to answer "why is ORD-8817 stuck?" while they debug. Copying the tool into each client means one definition per client, kept in step by hand.

An MCP server holds the definitions and the code in one place. Every client that speaks MCP lists the server's tools and calls them, and a fix to `orders_get` reaches all of them at once.

## What can a server offer?

A server can offer three kinds of things, which MCP calls *primitives*. What sets them apart is who decides to use each one.

| <span style="white-space: nowrap">Primitive</span> | Who uses it | In the orders server |
| --- | --- | --- |
| <span style="white-space: nowrap">Tools</span> | The model decides to call them | `orders_get` |
| <span style="white-space: nowrap">Resources</span> | The application, or a user, attaches them as context | The returns policy, at `orders://policies/returns` |
| <span style="white-space: nowrap">Prompts</span> | The user picks them, often as a slash command | `late_order`, a template for a reply |

In Claude Code, you attach the policy with `@orders:orders://policies/returns` and run the template as `/mcp__orders__late_order`. The Claude API's MCP connector supports only tools.

## How do I write one?

The SDK turns decorated functions into primitives. `order_tools` holds `orders_get` and `FixableError` from the [first note]({filename}/study-notes/2026-12-08-designing-tools-for-claude.md).

```python
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

import order_tools  # orders_get and FixableError from the first note

mcp = MCPServer(
    "orders",
    instructions="Look up the shop's orders and its returns policy.",
)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def orders_get(order_id: str) -> dict:
    """Get one order by its ID, such as ORD-8817. Use this whenever
    you know the order ID. Returns the status, carrier, tracking
    number, items, and total. To find a customer's orders without
    an ID, use orders_search."""
    try:
        return order_tools.orders_get(order_id)
    except order_tools.FixableError as error:
        raise ToolError(str(error)) from None


@mcp.resource("orders://policies/returns", mime_type="text/markdown")
def returns_policy() -> str:
    """The shop's returns policy, in Markdown."""
    return order_tools.returns_policy()


@mcp.prompt()
def late_order(order_id: str) -> str:
    """Draft a reply to a customer whose order is late."""
    return (
        f"Look up order {order_id} with orders_get, then draft a short "
        "reply that gives its status and tracking number."
    )


if __name__ == "__main__":
    mcp.run()  # stdio, so never print() to stdout
```

- **The docstring becomes the description, and the type hints become the input schema.** Write the docstring as you would any [tool description]({filename}/study-notes/2026-12-08-designing-tools-for-claude.md#how-do-i-write-the-definitions). The SDK also checks each call's arguments against the type hints: a call without `order_id` came back as an error result.
- **`ToolError` becomes a result with `isError` set.** The client passes it to Claude as a failed call with your message, so the hint about `orders_search` still reaches Claude.
- **`readOnlyHint` tells clients that the tool changes nothing.** Claude Code runs read-only calls in parallel with other read-only calls, and can repeat one to an HTTP server after a dropped connection. It is a hint from the server, not a guarantee, so the code behind it must not write.
- **`instructions` reach Claude.** Say what the server is for, which helps most when clients load tools through [tool search]({filename}/study-notes/2026-12-08-tool-search.md).
- **`mcp.run()` uses stdio.** The client starts the server as a subprocess and talks to it over stdin and stdout.

In an offline test, a Python MCP client listed `orders_get`, read the policy, filled in the template, and called the tool. The call for `ORD-8871` returned `isError: true` with this text:

```text
Error executing tool orders_get: No order ORD-8871. Order IDs look like
ORD-8817. If the customer is unsure of the ID, use orders_search.
```

## How do I add it to Claude Code?

In a uv project that holds `orders_server.py`, add the SDK and register the server for the project:

```bash
uv add "mcp[cli]"
claude mcp add --transport stdio --scope project orders \
    -- uv run orders_server.py
```

Everything after `--` is the command that starts the server. The project scope writes `.mcp.json`, which you commit so that the whole team gets the server:

```json
{
  "mcpServers": {
    "orders": {
      "type": "stdio",
      "command": "uv",
      "args": [
        "run",
        "orders_server.py"
      ],
      "env": {}
    }
  }
}
```

Claude Code names the tool `mcp__orders__orders_get`, which is also the name that [permission rules]({filename}/study-notes/2026-12-07-claude-code-permissions.md) and [hooks]({filename}/tech-notes/2026-12-05-claude-code-hooks.md) match. In an offline run of Claude Code 2.1.337 against a stand-in for the API, `claude -p` started the server from `.mcp.json`, called `mcp__orders__orders_get`, and passed the server's `instructions` to Claude.

## stdio or Streamable HTTP?

A server that runs on each engineer's machine is fine for Claude Code. The support agent on the API needs a server it can reach over the network.

| | stdio | Streamable HTTP |
| --- | --- | --- |
| Runs as | A subprocess that the client starts | A web service at one URL |
| Serves | One user on one machine | Many users and clients |
| Credentials | From the environment | OAuth 2.1 access tokens |
| Rule to remember | Only MCP messages on stdout | Check the `Origin` header |

The same file serves HTTP with `mcp.run(transport="streamable-http")`, at `http://127.0.0.1:8000/mcp` by default. When it listened on localhost, the SDK turned on its own `Origin` check: in the offline test, a request with the header `Origin: https://evil.example` got a 403 response.

For a shared server, the [authorization spec](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) makes the MCP server an OAuth 2.1 resource server. An authorization server, which can be your identity provider, issues the tokens, and the MCP server must check that each token was issued for it.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-08-building-an-mcp-server/one_server_many_clients.svg" width="760" height="400" class="zoomable" style="display: block; margin: 0 auto" alt="On an engineer's machine, Claude Code starts orders_server.py as a subprocess and talks to it over stdio. In your infrastructure, the same server runs over Streamable HTTP at https://orders.example.com/mcp, and an authorization server issues OAuth tokens for it. Claude Code can also reach the shared server over HTTP. At Anthropic, the MCP connector of the Messages API reaches the shared server over HTTPS with a token you supply, for tools only. The connector can't reach the stdio server on the engineer's machine.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> One server file, run two ways. Only the HTTP deployment is reachable from Anthropic's side, which is where the MCP connector runs.</figcaption>
</figure>

## How does the Claude API use it?

Through the [MCP connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector), a beta that lets Anthropic's servers call yours. `access_token` comes from an OAuth flow that your application runs and refreshes.

```python
response = client.beta.messages.create(
    model="claude-opus-5-5",
    max_tokens=16000,
    betas=["mcp-client-2025-11-20"],
    mcp_servers=[
        {
            "type": "url",
            "url": "https://orders.example.com/mcp",
            "name": "orders",
            "authorization_token": access_token,  # from your OAuth flow
        }
    ],
    tools=[
        {
            "type": "mcp_toolset",
            "mcp_server_name": "orders",
            "default_config": {"enabled": False},
            "configs": {"orders_get": {"enabled": True}},
        }
    ],
    messages=[{"role": "user", "content": "Where is order ORD-8817?"}],
)
```

The `mcp_toolset` entry turns all of the server's tools off and enables `orders_get` alone, which keeps a new tool on the server from reaching the agent until you allow it. Anthropic runs each call, and the response contains `mcp_tool_use` and `mcp_tool_result` blocks, so your code sends no results for them. The server's URL must start with `https://`, and the connector can't reach a stdio server, read resources, or use prompts. For those, run your own MCP client next to the Anthropic SDK, which has helpers that convert MCP tools, prompts, and resources.

## What should I watch out for?

- **A `print()` in a stdio server breaks it.** The specification says a stdio server must write nothing to stdout except MCP messages. Log with the `logging` module, which writes to stderr by default.
- **Don't pass the user's token through.** A server that calls other APIs must not forward the token it received. The specification requires a separate token, issued for the upstream API.
- **Large results hit client limits.** Claude Code warns when an MCP tool's output passes 10,000 tokens, and by default saves anything over 25,000 to a file instead of the conversation. Return pages and filters, as in the [first note]({filename}/study-notes/2026-12-08-designing-tools-for-claude.md#what-should-a-tool-return).
- **A repository's `.mcp.json` starts programs.** Interactive Claude Code asks before it uses project servers, but `claude -p` and the Agent SDK load them without asking. See [Claude Code in CI]({filename}/study-notes/2026-12-07-claude-code-in-ci.md).
- **Avoid the deprecated parts of the specification.** The 2026-07-28 revision deprecates the older HTTP+SSE transport, dynamic client registration (in favor of Client ID Metadata Documents), and the roots, sampling, and logging features. They still work for at least 12 months, but new servers shouldn't depend on them.

## When is an MCP server worth it?

When more than one client needs the same system. For the shop, the support agent and every engineer's Claude Code use the order lookup, so one server with read-only tools pays for itself. The other options fit other cases:

- **A built-in tool** when the capability is generic and Anthropic already runs it, such as web search ([Client Tools vs. Server Tools]({filename}/study-notes/2026-12-08-client-tools-vs-server-tools.md)).
- **A client tool** in your own application when only that application needs it, or when it needs approval logic you control, such as a refund.
- **A skill** when Claude can already reach the system but doesn't know your procedure, such as the format of a weekly report ([Skills vs. Subagents]({filename}/study-notes/2026-12-07-skills-vs-subagents.md)). A skill can tell Claude which MCP tools to call and in which order.

A rule such as "never touch production" is none of these. It belongs in permission rules or a hook, which enforce it in code.
