---
Title: Client Tools vs. Server Tools
Date: 2026-12-08 09:30
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: client-tools-vs-server-tools
Status: published
Series: CCDV-F Domain 8: Tools and MCP
---

**A client tool runs in your application, so your code executes each call and sends back the result, while a server tool runs on Anthropic's infrastructure, which executes the call and puts the result into Claude's response.** See [Server tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/server-tools) and the [Tool reference](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-reference) in the Claude docs.

The examples use the Python SDK `anthropic` 2.18.0 and Claude Opus 5.5, and build on the order tools from [Designing Tools for Claude]({filename}/study-notes/2026-12-08-designing-tools-for-claude.md).

## Why does it matter where a tool runs?

Dana writes to the shop's support assistant again: "ORD-8817 hasn't moved in three days. Is the carrier having problems?" Claude needs two things to answer. The order's status and carrier are in the shop's database, which only your code can reach with your credentials, so `orders_get` is a client tool. The carrier's service alerts are on the public web, and Anthropic's web search tool can find them without any code from you, so that part is a server tool.

Both kinds go in the same `tools` array, and Claude calls both in the same way. What differs is who runs each call, what comes back in the response, and what your loop has to send back. Get that wrong and the API rejects the request.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-08-client-tools-vs-server-tools/what_runs_where.svg" width="760" height="420" class="zoomable" style="display: block; margin: 0 auto" alt="Two zones. In your application, your loop and the order tools, which reach the shop's database. At Anthropic, Claude and the web search tool. 1: your loop sends the messages and the tools. 2: the response holds a server_tool_use block for web_search, with ID srvtoolu_01 and no result yet, and a tool_use block for orders_get, with ID toolu_01. 3: your loop runs orders_get and sends one tool_result for toolu_01 only. 4: Anthropic runs the waiting search, and the next response starts with a web_search_tool_result for srvtoolu_01.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> A turn that calls both kinds of tool. Your loop answers only the <code>toolu_</code> call. The search waits for your result and then runs at Anthropic, so its result arrives in the next response.</figcaption>
</figure>

## What comes back when Claude uses both?

In this example Claude's replies are scripted, so the run is repeatable. The first response asked for both tools at once:

```json
[
  {
    "type": "text",
    "text": "I'll check the order and look for carrier alerts."
  },
  {
    "type": "server_tool_use",
    "id": "srvtoolu_01",
    "name": "web_search",
    "input": {
      "query": "UPS service alerts December 2026"
    }
  },
  {
    "type": "tool_use",
    "id": "toolu_01",
    "name": "orders_get",
    "input": {
      "order_id": "ORD-8817"
    }
  }
]
```

The response's `stop_reason` is `tool_use`. A `server_tool_use` block carries an ID that starts with `srvtoolu_`, and a client `tool_use` block one that starts with `toolu_`. When Claude calls a server tool together with one of yours, the API doesn't run the server tool yet. It returns at once so that your code can run `orders_get`, then runs the search when your result arrives, and the next response starts with the `web_search_tool_result` block for `srvtoolu_01`. The two blocks pair up by ID, not by position.

When Claude calls only server tools, each call and its result arrive together in the same response, and your code has nothing to run.

## How do I handle both in one loop?

Add the server tool to `tools`. `max_uses` caps the searches in one turn.

```python
WEB_SEARCH = {
    "type": "web_search_20260318",
    "name": "web_search",
    "max_uses": 3,
}
TOOLS = [ORDERS_GET, ORDERS_SEARCH, WEB_SEARCH]
```

The loop is the usual tool loop with one more case, `pause_turn`. `client` is an `anthropic.Anthropic()` client, and `run_tool` comes from the [previous note]({filename}/study-notes/2026-12-08-designing-tools-for-claude.md).

```python
MAX_REQUESTS = 10


def answer(question: str) -> str:
    messages = [{"role": "user", "content": question}]
    container = None
    for _ in range(MAX_REQUESTS):
        response = client.messages.create(
            model="claude-opus-5-5",
            max_tokens=16000,
            tools=TOOLS,
            messages=messages,
            container=container,
        )
        if response.container:
            container = response.container.id
        blocks = response.content
        messages.append({"role": "assistant", "content": blocks})
        if response.stop_reason == "end_turn":
            return "".join(b.text for b in blocks if b.type == "text")
        if response.stop_reason == "pause_turn":
            continue  # Anthropic paused its own loop: send it all back
        if response.stop_reason != "tool_use":
            return f"Needs review: stopped with {response.stop_reason}"
        # Results for your own tools only, never for srvtoolu_ IDs
        results = [run_tool(b) for b in blocks if b.type == "tool_use"]
        messages.append({"role": "user", "content": results})
    return "Needs review: request limit reached"
```

What each branch does:

- **`tool_use`:** your code runs only the `tool_use` blocks. `server_tool_use` blocks and their results go back to the API unchanged, inside the assistant message.
- **`pause_turn`:** Anthropic runs server tools in its own loop, which pauses after 10 iterations by default. The response goes back as it is, with no new user message, and the turn continues. A paused turn can end with a server tool that hasn't run yet.
- **`container`:** web search from `web_search_20260209` onward filters its results with code execution, which runs in a container. Sending the container's ID back keeps its files for the rest of the turn.
- **`TOOLS`:** the same list on every request. A resume that no longer defines the waiting server tool fails with a 400 error.

In the offline run, the loop sent one `tool_result`, for `toolu_01`, and none for `srvtoolu_01`. It resent a paused response with no new user message and with the container's ID, and it returned "Needs review" for a `max_tokens` stop and after 10 requests.

## How do they compare?

| | Client tool | Server tool |
| --- | --- | --- |
| <span style="word-break: normal">Runs in</span> | Your application | Anthropic's infrastructure |
| <span style="word-break: normal">You write</span> | The code and the `tool_result` | Only the entry in `tools` |
| <span style="word-break: normal">In the response</span> | `tool_use`, ID `toolu_...` | `server_tool_use`, ID `srvtoolu_...`, and its result block |
| <span style="word-break: normal">You send back</span> | One `tool_result` per call | Nothing beyond the unchanged blocks |
| <span style="word-break: normal">A failure</span> | Your `tool_result` with `is_error` | An error code inside the result block |
| <span style="word-break: normal">Cost</span> | Tokens | Tokens, plus a fee for some tools |
| <span style="word-break: normal">Can reach</span> | Your systems, data, and credentials | The public web, a sandbox, your tool list |

As of December 2026, web search costs $10 per 1,000 searches on top of tokens, web fetch costs only tokens, and code execution is free when it runs with the newer web search or web fetch versions ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)).

Anthropic provides tools of both kinds. The server tools are web search, web fetch, code execution, tool search, the advisor tool, and the MCP connector. The bash, text editor, memory, computer use, and browser use tools are client tools: Anthropic defines their schemas, and Claude is trained on them, but your application runs every call.

## What should I watch out for?

- **A `tool_result` for a `srvtoolu_` ID is rejected.** Answer only `tool_use` blocks. The loop above filters on `b.type == "tool_use"`, which leaves out `server_tool_use`.
- **After a mixed turn, send only results.** Text after the `tool_result` blocks ends the turn while the server tool is still waiting, and the request fails with a 400 error that names the unresolved tool. To add something, wait until the turn has ended, then send it as a new user message.
- **`pause_turn` isn't an error.** A loop that treats every stop other than `end_turn` as a failure throws away work the server tools already did. Resend the response, and cap the continuations as you would any retry.
- **Server tool errors arrive with HTTP status 200.** When web search exceeds `max_uses`, the result block holds an error object with the code `max_uses_exceeded` instead of a list of results, and your code doesn't raise.
- **Anthropic-defined client tools run on your machine.** The bash tool runs whatever command Claude asks for wherever your loop runs. The docs say to run such a session in a container or a virtual machine, as a user with the fewest permissions that can do the work.
- **Web results are untrusted input.** A page can carry instructions written by someone else, as described in [Direct vs. Indirect Prompt Injection]({filename}/study-notes/2026-12-08-direct-vs-indirect-prompt-injection.md). Use `allowed_domains` or `blocked_domains` on the tool to limit where it can reach.

## Which should I use?

Use a server tool when Anthropic already provides the capability and the data is public: searching the web, fetching a page, or running code in a sandbox. Don't rebuild web search as a client tool. Use a client tool when the call touches your own systems, data, or credentials, or when it needs approval logic that you control. For Dana's question, `orders_get` stays a client tool because only your code can reach the database, and the carrier's alerts come from web search. One loop handles both, as long as it answers only the `toolu_` calls and sends paused turns back unchanged.
