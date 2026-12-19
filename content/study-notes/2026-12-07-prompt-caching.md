---
Title: Prompt Caching
Date: 2026-12-07 23:00
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: prompt-caching
Status: published
Series: CCDV-F Domain 5: Model Selection and Optimization
---

**Prompt caching lets the Claude API keep the processed start of a prompt, so that later requests beginning with exactly the same content read it at a fraction of the input price instead of paying for it again.** See [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) in the Claude docs.

The examples continue the support desk from [Diagnosing API Costs]({filename}/study-notes/2026-12-07-diagnosing-api-costs.md), where the reply bot sends the same 25,000-token system prompt, the support rules and the returns policy manual, with each of its 4,000 daily replies. They use Claude Opus 5.5 and the Python SDK `anthropic` 2.18.0. Prices are as of December 2026.

## What problem does it solve?

Without caching, the API processes every request from its first token. The reply bot pays for the manual 4,000 times a day, $0.10 a request on Opus 5.5, or $400 of the day's $472. The manual didn't change between those requests. Only the customer's message did.

Caching works on the *prefix*: the request in the order tools, system, messages, up to a block you mark with `cache_control`. That mark is a *cache breakpoint*. The first request with a given prefix writes a cache entry, a hash of everything up to the breakpoint. A later request reads the entry only if its prefix is the same, byte for byte, up to that point. Whatever comes after the breakpoint is processed as usual.

## How do I turn it on?

Make the system prompt a list of blocks, and mark the last block that stays the same:

```python
SYSTEM = [
    {
        "type": "text",
        "text": SUPPORT_RULES,  # the rules and the 25,000-token manual
        "cache_control": {"type": "ephemeral"},
    }
]
```

Then pass `system=SYSTEM` in `reply` from [Streaming Responses]({filename}/study-notes/2026-12-07-streaming-responses.md), and log each reply's usage with `log_usage` from Diagnosing API Costs:

```python
import anthropic

client = anthropic.Anthropic()


def reply(history: list[dict], show) -> str:
    with client.messages.stream(
        model="claude-opus-5-5",
        max_tokens=16000,
        system=SYSTEM,
        messages=history,
    ) as stream:
        for text in stream.text_stream:
            show(text)
        message = stream.get_final_message()

    log_usage("replies", message)
    if message.stop_reason != "end_turn":
        show(f"\n[This reply is incomplete: {message.stop_reason}]")
    return "".join(b.text for b in message.content if b.type == "text")
```

Nothing else changes, and breakpoints are free: you pay only for what is written and read. A request can have up to four. For a conversation that keeps growing, such as an agent loop, you can also pass `cache_control={"type": "ephemeral"}` to the request itself. That's *automatic caching*: the API puts a breakpoint on the last cacheable block and moves it forward as the conversation grows.

## How do I know it works?

Read the usage. Three fields together make up the input:

- `cache_read_input_tokens`: tokens read from the cache.
- `cache_creation_input_tokens`: tokens this request wrote to the cache.
- `input_tokens`: only the tokens after the last breakpoint.

This prints them for each logged reply:

```python
import json

for line in open("usage.jsonl"):
    usage = json.loads(line)["usage"]
    read = usage["cache_read_input_tokens"] or 0
    wrote = usage["cache_creation_input_tokens"] or 0
    print(
        f"read {read:>6,}  wrote {wrote:>6,}  "
        f"uncached {usage['input_tokens']:>3,}"
    )
```

Three customers open chats a few seconds apart. In this example a local stand-in for the API applies the cache's prefix rule, so the run is repeatable, and its token counts are estimates:

```text
read      0  wrote 25,000  uncached  18
read 25,000  wrote      0  uncached  19
read 25,000  wrote      0  uncached  21
```

The first request writes the entry, and the next two read it, although they come from other customers: an entry belongs to a prefix, not to a conversation. Within a workspace, every request with the same prefix shares it. Priced with `cost_parts` from Diagnosing API Costs, the manual costs $0.125 to write, at 1.25 times the input price, and $0.005 to read, at 0.05 times on Opus 5.5, against $0.10 without caching. A 5-minute entry pays for itself the first time it's read.

## What breaks it?

Any change before the breakpoint. Suppose someone starts the system prompt with the time to the second, `f"Current time: {now}\n\n{SUPPORT_RULES}"`, so the bot can tell customers whether an order placed now ships today. The same three chats:

```text
read      0  wrote 25,009  uncached  18
read      0  wrote 25,009  uncached  19
read      0  wrote 25,009  uncached  21
```

Every request now writes the whole prefix, and none reads it. That's worse than no caching: each request pays 1.25 times the input price for the manual, $0.125 instead of $0.10. Nothing fails and no error appears, so only the usage shows it. The fix is to move the time after the breakpoint, into the customer's message when you add it to the history, as `f"[{now}] {text}"`. With that change, the second and third requests read 25,000 tokens again.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-prompt-caching/where_the_time_goes.svg" width="760" height="330" class="zoomable" style="display: block; margin: 0 auto" alt="Two versions of the same reply request, each laid out in prefix order: system, then messages, with the cache breakpoint at the end of the system prompt. Top, the time at the start of the system prompt: the first line differs from the previous request, so the whole 25,000-token prefix is written again at 1.25 times the input price. Bottom, the time in the customer's message: the system prompt is identical, so it is read from the cache at 0.05 times the input price, and only the message after the breakpoint is processed at the full price.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The same timestamp costs either almost nothing or the whole manual, depending on which side of the breakpoint it sits.</figcaption>
</figure>

The cache follows the order tools, system, messages, and a change invalidates its own level and everything after it. The docs' table of [what invalidates the cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#what-invalidates-the-cache), shortened:

| What changes | What is written again |
| --- | --- |
| Anything before the breakpoint: a timestamp, a request ID, JSON keys in a different order, a document retrieved per request | <span style="word-break: normal">Everything from the change on</span> |
| Tool definitions | <span style="word-break: normal">Everything</span> |
| Web search or citations turned on or off, or the speed setting | <span style="word-break: normal">System and messages</span> |
| `tool_choice`, or images added or removed | <span style="word-break: normal">Messages</span> |
| Thinking settings, or the top-level effort | <span style="word-break: normal">Messages, and on some models more</span> |
| The output format of structured outputs | <span style="word-break: normal">That conversation's cache</span> |

## What should I watch out for?

- **A short prefix isn't cached.** On Opus 5.5, Sonnet 5.5, Haiku 5.5, and Fable 5.2 the minimum is 512 tokens, and some older models need more. Below it, there's no error: both cache fields read 0.
- **Entries expire.** An entry lives for 5 minutes, refreshed for free each time it's read, and the time counts from the start of a request, not its end. For gaps between 5 minutes and an hour, use `{"type": "ephemeral", "ttl": "1h"}`, which costs 2 times the input price to write ([pick the cache duration](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence#pick-the-cache-duration)). The desk's replies arrive seconds apart all day, so the 5-minute default suits them.
- **Parallel requests don't wait for each other.** An entry can be read only after the first response that writes it starts. When 50 chats open at 9:00, each can write its own copy. Send one request first, or [pre-warm](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache) the cache with `max_tokens: 0`, which writes it and returns no output, but can't stream.
- **Each workspace has its own cache.** Staging and production write separate entries for the same prompt.
- **A cache can stop working without anyone noticing.** A later change to how the prompt is built can break it, as the timestamp did. Watch the share of input read from the cache, and when it drops, [cache diagnostics](https://platform.claude.com/docs/en/build-with-claude/cache-diagnostics) shows where two requests' prefixes diverged.

## When is it worth it?

Whenever a prefix of at least the minimum length repeats within the cache's lifetime: a long system prompt, tool definitions, a document that many questions ask about, or an agent's growing conversation. Put what stays the same first, and everything that changes per request after the last breakpoint. Then check the usage: from the second request on, the stable part should be read, not written. Caching also raises throughput, because cache reads don't count toward the [input-tokens-per-minute limit](https://platform.claude.com/docs/en/api/rate-limits#cache-aware-itpm).

For the desk, caching the manual takes the day from about $472 to about $95, as Diagnosing API Costs priced it, with the same prompt.
