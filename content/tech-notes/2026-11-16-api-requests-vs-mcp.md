---
Title: API Requests vs. MCP
Date: 2026-11-16 07:00
Modified: 2026-12-01 17:20
Category: Computer Science
Tags: cs, api, http, mcp, ai, tech-notes
Slug: api-requests-vs-mcp
Status: published
---

**A direct API request calls a service through its own interface. MCP gives AI applications one shared protocol for finding and using tools from many services.** The Model Context Protocol can sit in front of an existing API, so one workflow can use both. See the [MCP architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture).

Here, *API request* means a direct call to an HTTP API. This note describes MCP's 2026-07-28 specification.

## How are they different?

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-11-16-api-requests-vs-mcp/direct_vs_mcp.svg" width="760" height="430" class="zoomable" style="display: block; margin: 0 auto" alt="With a direct request, your application calls the Orders API itself. With MCP, an AI application called the host contains a model and one MCP client per server. Each client sends tools/list and tools/call to its own MCP server, and the server calls the API or queries the database.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> With MCP, the host talks to every server in the same way. Each server knows how to reach its own service.</figcaption>
</figure>

MCP has three roles. The **host** is the AI application, such as a chat app or coding agent. It creates one **client** for each **server** it connects to. The server exposes tools and does the work, for example by calling an API.

## What does each request look like?

Suppose we look up order `123`. The examples leave out authentication and routine headers.

### Direct API: call the endpoint

Your code knows the URL, the parameters, and the response format. It may have learned them from an [OpenAPI description](https://spec.openapis.org/oas/latest.html), documentation, or an SDK.

```http
GET /orders/123 HTTP/1.1
Host: api.example.com
Accept: application/json
```

```json
{
  "id": 123,
  "status": "shipped"
}
```

### MCP: find the tool, then call it

The client asks the server what it offers with `tools/list`. The server replies with definitions such as this one:

```json
{
  "name": "get_order",
  "description": "Retrieve an order's shipping status by its ID.",
  "inputSchema": {
    "type": "object",
    "properties": {
      "order_id": { "type": "integer" }
    },
    "required": ["order_id"],
    "additionalProperties": false
  }
}
```

The host shows the definition to the model. If the model proposes using the tool, the host decides whether to run it, and its client sends `tools/call` with these parameters:

```json
{
  "name": "get_order",
  "arguments": { "order_id": 123 }
}
```

`tools/list` and `tools/call` are standard MCP methods, sent as JSON-RPC. `get_order` and `order_id` belong to this server, which makes the same `GET /orders/123` request, or queries a database, and returns a result. The result can be text, structured data, or other supported content. [MCP tools specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)

## How do they compare?

| Aspect | Direct HTTP API request | MCP |
| --- | --- | --- |
| Finding operations | Documentation, SDK, or OpenAPI | `tools/list` |
| Calling one | The service's own URLs and methods | `tools/call` |
| Who picks the call | Your code | Usually the model, through the host |
| Contract | Set by each service | Shared protocol, with tool names and schemas set by each server |
| Reuse | One integration per service | One server works with many compatible hosts |
| Cost | Maintain the integration | Maintain a server too; a remote one adds a network hop |

MCP messages travel over **stdio** (to a subprocess on your machine) or **Streamable HTTP** (to a server over the network). Each request is self-contained: it carries the protocol version and the client's capabilities, so there is no connection handshake. Older versions began with an `initialize` exchange. [Transports](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports) and [changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog)

## What should I watch out for?

- **MCP doesn't grant permission.** A tool definition doesn't give anyone access to an order. The server still has to authenticate and authorize each request.
- **Users should be able to refuse.** The specification says a person should always be able to deny a tool call, and hosts must get consent before invoking tools.
- **Don't trust a server's descriptions by default.** Annotations that say how a tool behaves count as untrusted unless the server is trusted.
- **MCP doesn't choose tools or check that arguments are right.** It also doesn't manage conversation memory. Those belong to the model and the host.
- **MCP isn't required for AI tool use.** A model can call a direct API through a function your application supplies.

The specification also defines **resources** (contextual data) and **prompts** (message templates). [MCP specification](https://modelcontextprotocol.io/specification/2026-07-28)

## Which should I use?

Use **direct API requests** for a known workflow in a web app, backend, or script, especially when you need close control over requests and latency. Use **MCP** when several AI applications should use the same tools or data. An MCP server can expose part of an existing API, so you don't have to choose one for everything.
