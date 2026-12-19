---
Title: Designing Tools for Claude
Date: 2026-12-08 09:15
Category: Computer Science
Tags: cs, ai, llm, agents, study-notes
Slug: designing-tools-for-claude
Status: published
Series: CCDV-F Domain 8: Tools and MCP
---

**A tool definition is part of the prompt: Claude picks a tool and its arguments from the names, descriptions, and schemas you write, and then reads whatever the tool returns as context for its next step.** The Claude docs page [Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) calls the description "by far the most important factor in tool performance", and Anthropic's [Writing effective tools for agents](https://www.anthropic.com/research/writing-tools-for-agents) covers the rest of the design.

The examples use the Python SDK `anthropic` 2.18.0 and Claude Opus 5.5. The loop that sends tool results back is the one from [Workflows vs. Agents]({filename}/study-notes/2026-12-07-workflows-vs-agents.md).

## Why does Claude pick the wrong tool?

A shop's support assistant answers customers about their orders. Its first version had two tools: `get_order`, described as "Gets an order", and `search_orders`, described as "Searches orders", which took one free-text `query` and returned every field of every match.

A customer, Dana, writes: "Where is my order ORD-8871?" She mistyped it, and her order is `ORD-8817`. `get_order` answers "Error: not found". Nothing says what to try next, and nothing says when `search_orders` is the right tool, so a run might retry the same ID, give up, or search for the text `8871` and get back pages of full records with addresses, payment data, and audit logs. Every result stays in the context window, so a few calls like that crowd out the conversation.

Claude did what the definitions allowed. The fix is in the definitions and in what the tools return.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-08-designing-tools-for-claude/before_and_after.svg" width="760" height="400" class="zoomable" style="display: block; margin: 0 auto" alt="Dana asks where order ORD-8871 is. Before: get_order returns Error: not found, then search_orders with the query 8871 returns every field of every matching order, and the context fills with records. After: orders_get returns an error with a hint to use orders_search; orders_search with Dana's email and status shipped returns one order, ORD-8817; orders_get for ORD-8817 returns six fields; Claude answers with the status and tracking number.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The same question with two sets of definitions. Claude still chooses each call, but in the second set the error names the next tool and every result holds only what the next step needs.</figcaption>
</figure>

## How do I write the definitions?

Give each tool a name prefixed with its service, and a description of three or four sentences that says what it does, when to use it, when not to, and what it returns. Name the other tool where the two could be confused.

```python
ORDERS_GET = {
    "name": "orders_get",
    "description": (
        "Get one order by its ID, such as ORD-8817. Use this whenever "
        "you know the order ID. Returns the status, carrier, tracking "
        "number, items, and total. Doesn't return payment details. "
        "To find a customer's orders without an ID, use orders_search."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "order_id": {
                "type": "string",
                "description": "The order ID: ORD- followed by digits.",
            }
        },
        "required": ["order_id"],
    },
}
ORDERS_SEARCH = {
    "name": "orders_search",
    "description": (
        "Find a customer's orders when you don't know the order ID. "
        "Filters by the customer's email, the status, and the date "
        "the order was placed. Returns 20 orders per page, newest "
        "first, each with its ID, date, status, and total, and says "
        "how many matched. Don't use it for an order whose ID you "
        "know: use orders_get."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "email": {"type": "string", "description": "Customer email"},
            "status": {
                "type": "string",
                "enum": ["pending", "shipped", "delivered", "returned"],
            },
            "placed_after": {
                "type": "string",
                "description": "ISO 8601 date, such as 2026-11-01",
            },
            "page": {"type": "integer", "minimum": 1},
        },
        "required": ["email"],
    },
    "input_examples": [
        {"email": "dana@example.com", "status": "shipped"},
        {"email": "dana@example.com", "placed_after": "2026-11-01"},
    ],
}
TOOLS = [ORDERS_GET, ORDERS_SEARCH]
```

Each choice here answers a failure from the first version:

- **The descriptions split the work by when, not only by what.** `orders_get` is for a known ID and `orders_search` for everything else, and each names the other. The docs' [troubleshooting table](https://platform.claude.com/docs/en/agents-and-tools/tool-use/troubleshooting-tool-use) gives this fix for "Claude calls tool A when you wanted tool B".
- **The schema rules out bad calls.** `status` is an `enum`, so Claude can't ask for `"in transit"`, and `email` is required, so no search returns every order in the shop.
- **`input_examples` show the formats.** Each example must match the schema, and each costs about 100 input tokens, or about 200 with nested objects. Add them for format-sensitive inputs such as dates.

If a malformed argument would be costly, also set `"strict": true` on the tool, which guarantees that every call matches the schema. See [Structured Outputs]({filename}/study-notes/2026-12-08-structured-outputs.md).

Before you add a tool, check whether an existing one could take a parameter instead. The docs recommend fewer, more capable tools, because overlapping tools are what make the choice ambiguous.

## What should a tool return?

Only what Claude needs for its next step, in pages, with a note when something was left out. `db` stands for your own data access.

```python
import json
import logging
from datetime import date

log = logging.getLogger(__name__)
PAGE_SIZE = 20
SHOWN = ("id", "status", "carrier", "tracking", "items", "total")


class FixableError(Exception):
    """A problem Claude can fix by calling a tool differently."""


def orders_get(order_id: str) -> dict:
    order = db.find_order(order_id)
    if order is None:
        raise FixableError(
            f"No order {order_id}. Order IDs look like ORD-8817. If "
            "the customer is unsure of the ID, use orders_search."
        )
    return {key: order[key] for key in SHOWN}


def orders_search(email, status=None, placed_after=None, page=1):
    if placed_after:
        try:
            date.fromisoformat(placed_after)
        except ValueError:
            raise FixableError(
                f"placed_after must be a date such as 2026-11-01, "
                f"not {placed_after!r}."
            ) from None
    found = db.search_orders(email, status, placed_after)
    start = (page - 1) * PAGE_SIZE
    orders = found[start : start + PAGE_SIZE]
    end = start + len(orders)
    note = f"Showing {start + 1}-{end} of {len(found)}."
    if end < len(found):
        note += f" For more, ask for page {page + 1} or add filters."
    return {
        "orders": [
            {key: o[key] for key in ("id", "placed", "status", "total")}
            for o in orders
        ],
        "note": note,
    }
```

`orders_get` returns six fields and leaves out payment details, audit logs, and internal IDs. `orders_search` returns 20 orders at a time and says how many matched, so Claude knows the list is incomplete and how to get the rest. A list that is cut without a note looks like the whole answer.

If Claude sometimes needs the extra fields, Anthropic's post suggests a `response_format` parameter with `"concise"` and `"detailed"` values, so that Claude asks for more only when it needs it.

Errors need the same care. The loop turns each call into a `tool_result`, and a failure still gets one, marked with `is_error`:

```python
HANDLERS = {"orders_get": orders_get, "orders_search": orders_search}


def run_tool(call) -> dict:
    result = {"type": "tool_result", "tool_use_id": call.id}
    try:
        result["content"] = json.dumps(HANDLERS[call.name](**call.input))
    except FixableError as error:
        result["content"] = str(error)
        result["is_error"] = True
    except Exception:
        log.exception("Tool %s failed", call.name)
        result["content"] = (
            "The order system didn't answer. Try once more. If it fails "
            "again, tell the customer that support will follow up."
        )
        result["is_error"] = True
    return result
```

A `FixableError` tells Claude what went wrong and what to try instead. Any other exception is logged for you, with its stack trace, and Claude gets a short message with a next step rather than the trace.

In an offline test against a stand-in database that held 23 of Dana's orders, `orders_search` for her email returned 20 orders and this note:

```text
Showing 1-20 of 23. For more, ask for page 2 or add filters.
```

`orders_get("ORD-8871")` returned this content, with `is_error` set to `true`:

```text
No order ORD-8871. Order IDs look like ORD-8817. If the customer is
unsure of the ID, use orders_search.
```

## What do common symptoms point to?

Read the transcript of a failing run before you change anything. Each symptom below has a usual cause, and the first fix is almost always in the tool rather than in the model.

| Symptom | Likely cause | First fix |
| --- | --- | --- |
| Claude calls `orders_search` with an order ID | The descriptions overlap | Say when to use each tool, and name the other |
| Claude never calls a tool | A generic description, or two tools with one name | Rename it, describe when to use it, add `input_examples` |
| Wrong argument types or made-up parameters | A loose schema | Enums, required fields, `strict: true` |
| The context fills after a few calls | Large results | Fewer fields, pages, filters |
| Claude repeats a failing call or gives up | An error with no next step | Say what went wrong and what to try |
| Claude calls tools one at a time | Results split across user messages | Send all results in one user message |

## What should I watch out for?

- **More tools rarely fix a wrong choice.** Each tool you add is one more to choose from, and the docs report that selection accuracy drops past 30 to 50 tools. Merge or remove overlapping tools first. For a large set, see [Tool Search]({filename}/study-notes/2026-12-08-tool-search.md).
- **Forcing a tool fails on the newest models.** `tool_choice` set to `any` or `tool` returns a 400 error on Claude Opus 5.5, Sonnet 5.5, Fable 5.2, Fable 5.1, Mythos 5.2, and Mythos 5.1. Use the default `auto` with a clear instruction, `strict: true`, or structured outputs.
- **A tool result isn't a channel for your rules.** Claude treats instructions inside a tool result as possibly untrusted third-party content, and might ask the user to confirm them. A hint about calling the tool differently is fine. Rules such as "always offer free shipping" belong in the system prompt.
- **Every `tool_use` needs its `tool_result`.** The API rejects a request in which one is missing, so return failures and timeouts as results with `is_error`, never by skipping them.
- **A tool with side effects needs a gate in code.** A description that says "ask first" is a request. Put a check in front of anything that refunds, sends, or deletes, as in [Layered Defenses Against Prompt Injection]({filename}/study-notes/2026-12-08-prompt-injection-defenses.md).

## Which fix should I try first?

Fix the definitions before anything else, in this order: say when to use each tool and when not to, merge or remove tools that overlap, tighten the schema with enums, required fields, and `strict: true`, and add `input_examples`. Only then add a line about tool use to the system prompt. Shape every result so that it holds only what the next step needs and says what it left out, and make every error say what to do next. A bigger model or a longer tool list is rarely the first fix, and an [eval]({filename}/study-notes/2026-12-07-code-graders-vs-model-graders.md) on real transcripts tells you whether a change helped.
