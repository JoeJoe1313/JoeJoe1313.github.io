---
Title: Tool Search
Date: 2026-12-08 09:45
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: tool-search
Status: published
Series: CCDV-F Domain 8: Tools and MCP
---

**Tool search lets Claude load tool definitions on demand: you send every definition, mark most of them with `defer_loading`, and Claude sees only a search tool and a few core tools until a search finds the ones a task needs.** See [Tool search tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool) in the Claude docs.

The examples use the Python SDK `anthropic` 2.18.0 and Claude Opus 5.5, and continue the support assistant from [Client Tools vs. Server Tools]({filename}/study-notes/2026-12-08-client-tools-vs-server-tools.md).

## What problem does it solve?

The shop's support assistant started with two order tools. A year later it has 120: orders, refunds, inventory, the CRM, carriers, Slack, Jira, and billing. Most of Dana's questions still need two or three of them.

Without tool search, every request carries all 120 definitions. They count as input tokens each time, and they crowd Claude's choice. The docs give numbers for both: five typical MCP servers (GitHub, Slack, Sentry, Grafana, and Splunk) take about 55,000 tokens of definitions before any work starts, and Claude's ability to pick the right tool degrades past 30 to 50 tools. Tool search typically cuts the definition tokens by over 85 percent.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-08-tool-search/sent_and_seen.svg" width="760" height="400" class="zoomable" style="display: block; margin: 0 auto" alt="Left, the tools array sent on every request: the search tool, three loaded tools (orders_get, orders_search, refunds_create), and 117 deferred definitions. Right, what Claude sees. Before a search: the search tool and the three loaded tools. After a search for a product's stock level: the same four, plus inventory_get_stock and inventory_list_restocks, which the API expanded from tool references.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Every definition is still sent, because the API searches them and expands the matches. Only the loaded tools and the ones a search returns reach Claude's context.</figcaption>
</figure>

## How do I turn it on?

Add a tool search tool to `tools`, keep the tools you use most loaded, and mark every other definition with `"defer_loading": true`. `CATALOG` holds all 120 definitions, written as in [Designing Tools for Claude]({filename}/study-notes/2026-12-08-designing-tools-for-claude.md).

```python
SEARCH = {
    "type": "tool_search_tool_bm25_20251119",
    "name": "tool_search_tool_bm25",
}
ALWAYS_LOADED = {"orders_get", "orders_search", "refunds_create"}


def build_tools(catalog: list[dict]) -> list[dict]:
    tools = [SEARCH]
    for tool in catalog:
        if tool["name"] not in ALWAYS_LOADED:
            tool = {**tool, "defer_loading": True}
        tools.append(tool)
    return tools


TOOLS = build_tools(CATALOG)
```

The rest of the code doesn't change. Tool search is a server tool, so the loop from the [previous note]({filename}/study-notes/2026-12-08-client-tools-vs-server-tools.md) handles it: the search runs at Anthropic, and your code runs only the `tool_use` calls that follow. `run_tool` needs a handler for every tool in the catalog, since any of them can be found.

The docs suggest keeping the three to five most-used tools loaded, so common requests need no search, and adding a line to the system prompt that names the categories Claude can search for, such as "You can search for tools for refunds, inventory, the CRM, carriers, Slack, Jira, and billing."

There are two variants. With `tool_search_tool_regex_20251119`, Claude writes a Python regular expression of up to 200 characters, matched without regard to case, such as `inventory_.*`. With `tool_search_tool_bm25_20251119`, it writes a query in plain words, of up to 500 characters. Both search tool names, descriptions, argument names, and argument descriptions.

## What happens during a search?

Dana writes: "ORD-8817 arrived broken. Is LAMP-3 in stock for a replacement?" No loaded tool checks stock. In this example Claude's replies are scripted, so the run is repeatable. The response held three blocks:

```json
[
  {
    "type": "server_tool_use",
    "id": "srvtoolu_01",
    "name": "tool_search_tool_bm25",
    "input": {
      "query": "check stock level for a product"
    }
  },
  {
    "type": "tool_search_tool_result",
    "tool_use_id": "srvtoolu_01",
    "content": {
      "type": "tool_search_tool_search_result",
      "tool_references": [
        {
          "type": "tool_reference",
          "tool_name": "inventory_get_stock"
        },
        {
          "type": "tool_reference",
          "tool_name": "inventory_list_restocks"
        }
      ]
    }
  },
  {
    "type": "tool_use",
    "id": "toolu_01",
    "name": "inventory_get_stock",
    "input": {
      "sku": "LAMP-3"
    }
  }
]
```

- **`server_tool_use`** is Claude's search, with the ID prefix `srvtoolu_`. It runs at Anthropic, so your code never sends a result for it.
- **`tool_search_tool_result`** lists the matches as `tool_reference` blocks, up to 5 by default. Before Claude sees them, the API expands each reference into the full definition from your `tools` array.
- **`tool_use`** is an ordinary call to a tool that was deferred a moment ago. Your code runs it and returns a `tool_result`, as for any client tool.

In the offline run, the loop passed all three blocks back unchanged and sent one `tool_result`, for `toolu_01`. The API expands references throughout the conversation history, so in later turns Claude can call `inventory_get_stock` again without another search. A search that matches nothing returns an empty list of references, not an error.

You can also run your own search, for example over embeddings, as a client tool. Its `tool_result` returns `tool_reference` blocks, and the API expands them in the same way.

## What should I watch out for?

- **Something has to stay loaded.** If every tool is deferred, the request fails with a 400 error. Never defer the search tool itself.
- **A deferred tool can't carry `cache_control`.** That is also a 400 error. Put the cache breakpoint on a loaded tool. Deferred tools don't break the cache: the API appends the definitions it discovers to the conversation instead of changing the prefix.
- **Adding a tool partway through a conversation does break the cache.** A new entry in the `tools` array changes the prefix. Declare the tool as deferred from the first request instead, and let a search load it.
- **Every referenced tool must be in `tools`.** A `tool_reference` that names a tool missing from the array returns a 400 error, so send the whole catalog on every request.
- **Claude finds what the words say.** A tool whose name and description don't contain the words a search uses stays hidden. Prefix names by service (`inventory_`, `crm_`), put the terms customers use into descriptions, and check which tools Claude discovers in real runs.
- **MCP servers set it on the toolset.** With the API's MCP connector, `defer_loading` goes in the `mcp_toolset` entry's `default_config` or `configs`, not on single tools. [Building an MCP Server]({filename}/study-notes/2026-12-08-building-an-mcp-server.md) shows that entry. Claude Code already defers MCP tools by default: in an offline run of Claude Code 2.1.337, an MCP tool appeared only by name until Claude loaded it.

Tool search isn't billed as a separate server tool. The definitions it loads count as input tokens, like any other definition.

## When is it worth it?

The docs recommend tool search when any of these hold: 10 or more tools, more than 10,000 tokens of definitions, selection accuracy that drops as you add tools, several MCP servers with 200 or more tools between them, or a tool library that keeps growing. Below 10 tools, or when every tool is used on every request, send them all.

The support assistant passed that line long ago. Turn on tool search, keep `orders_get`, `orders_search`, and `refunds_create` loaded, and compare `usage.input_tokens` per request before and after, as in [Diagnosing API Costs]({filename}/study-notes/2026-12-07-diagnosing-api-costs.md). If Claude starts missing tools it needs, fix their names and descriptions before loading more of them up front.
