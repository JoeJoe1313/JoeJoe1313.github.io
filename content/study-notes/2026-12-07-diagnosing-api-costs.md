---
Title: Diagnosing API Costs
Date: 2026-12-07 22:00
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: diagnosing-api-costs
Status: published
Series: CCDV-F Domain 5: Model Selection and Optimization
---

**Diagnosing API costs means pricing each part of every response's `usage`, finding the part that dominates the bill, and choosing the lever that cuts that part.** See [Pricing](https://platform.claude.com/docs/en/about-claude/pricing) and Anthropic's guide to [optimizing for cost and intelligence](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence) in the Claude docs.

The examples continue the support desk from [Choosing a Claude Model]({filename}/study-notes/2026-12-07-choosing-a-claude-model.md), with the Python SDK `anthropic` 2.18.0. Prices are as of December 2026.

## What problem does it solve?

The desk spends about $470 a day on the Claude API, and the team wants to spend less. The obvious moves are a cheaper tier for the replies or shorter replies. Either one is sure to change quality, and might not change the cost much. Each lever cuts only one part of the bill, so find the biggest part first. Every response reports four, each at its own price:

- **Uncached input**, `input_tokens`, at the input price. Everything you send counts: the system prompt, tool definitions, the conversation, documents.
- **Cache writes**, `cache_creation_input_tokens`, at 1.25 times the input price for the 5-minute cache, or 2 times for the 1-hour cache.
- **Cache reads**, `cache_read_input_tokens`, at 0.05 times the input price on Claude Opus 5.5 and Sonnet 5.5, and 0.1 times on Haiku 5.5.
- **Output**, `output_tokens`, at five times the input price on all four current models. Thinking counts here, and it's billed even when its text isn't returned.

## How do I find where the money goes?

Log the usage of every response, with the name of the part of your application that sent it. `log_usage` appends one JSON line per response:

```python
import json


def log_usage(route: str, message) -> None:
    record = {
        "route": route,
        "model": message.model,
        "usage": message.usage.model_dump(),
    }
    with open("usage.jsonl", "a") as log:
        log.write(json.dumps(record) + "\n")
```

Call it after each request, for example `log_usage("labels", response)` in the labeler. Then price each line. `cost_parts` splits the cost of one response into the four parts:

```python
# USD per million tokens, as of December 2026: input, output, cache read.
# Claude Haiku 5.5's prices are for prompts up to 100,000 tokens.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00, 0.20),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
}


def cost_parts(model: str, usage: dict) -> dict[str, float]:
    price_in, price_out, price_read = PRICES[model]
    writes = usage.get("cache_creation") or {}
    writes_5m = writes.get("ephemeral_5m_input_tokens", 0)
    writes_1h = writes.get("ephemeral_1h_input_tokens", 0)
    reads = usage.get("cache_read_input_tokens") or 0
    per_million = {
        "input": usage["input_tokens"] * price_in,
        "cache write": (writes_5m * 1.25 + writes_1h * 2) * price_in,
        "cache read": reads * price_read,
        "output": usage["output_tokens"] * price_out,
    }
    return {part: d / 1_000_000 for part, d in per_million.items()}
```

`cache_creation` splits the writes by cache duration, and the API can return the cache fields as `null`, so missing values count as zero. The same calculation is in the cost guide's section on [measuring your own workload](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence#measure-on-your-own-workload). Then add up a day's log by route and part, and print the largest:

```python
import json
from collections import Counter

spend = Counter()
for line in open("usage.jsonl"):
    record = json.loads(line)
    parts = cost_parts(record["model"], record["usage"])
    for part, dollars in parts.items():
        spend[record["route"], part] += dollars

total = sum(spend.values())
for (route, part), dollars in spend.most_common(4):
    print(f"{route:8} {part:12} ${dollars:7.2f}  {dollars / total:4.0%}")
print(f"{'total':21} ${total:7.2f}")
```

The log here is a simplified day: 4,000 replies on Claude Opus 5.5 that each send 26,500 tokens and get 600 back, and 6,000 labels on Claude Haiku 5.5:

```text
replies  input        $ 424.00   90%
replies  output       $  48.00   10%
labels   output       $   0.13    0%
labels   input        $   0.05    0%
total                 $ 472.19
```

Nine dollars in ten pay for the input of the replies. The labeler barely shows, though it sends more requests: since its move to Haiku 5.5, volume alone doesn't make a route expensive.

## What is in that input?

A reply's input is the system prompt plus the conversation. Count the system prompt alone with the [token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting) endpoint, which is free and takes the same body as a message. `SUPPORT_RULES` is the reply bot's system prompt from [Streaming Responses]({filename}/study-notes/2026-12-07-streaming-responses.md), which by now holds the full returns policy manual:

```python
count = client.messages.count_tokens(
    model="claude-opus-5-5",
    system=SUPPORT_RULES,
    messages=[{"role": "user", "content": "Hi"}],
)
print(count.input_tokens)
```

In this example the API's response is scripted:

```text
25006
```

So about 25,000 of every reply's 26,500 input tokens are the rules and the manual, the same text on every request. Sending it 4,000 times a day at the full input price is the cost driver, and the lever for it is caching: the API keeps the processed prefix, and later requests read it at 0.05 times the input price on Opus 5.5. [Prompt Caching]({filename}/study-notes/2026-12-07-prompt-caching.md) shows how.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-diagnosing-api-costs/spend_before_and_after.svg" width="760" height="256" class="zoomable" style="display: block; margin: 0 auto" alt="Two bars of the desk's daily spend on one scale. Before caching, $472: the policy manual sent as uncached input costs $400, the conversation $24, and the output $48. After caching the manual, $95: the manual costs $22.40, of which $19.90 is cache reads and $2.50 cache writes, the conversation still costs $24, and the output $48, now the largest part.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The same day priced by <code>cost_parts</code>, before and after caching the manual, assuming the cache is written again 20 times a day. The bill falls by four fifths, and output becomes the largest part, so it's the next one to look at.</figcaption>
</figure>

## What do common patterns point to?

| What the usage shows | Likely cause | Lever |
| --- | --- | --- |
| High `input_tokens`, both cache fields 0, the same text in every request | No caching, or a prefix too short to cache, under 512 tokens on current models | Cache the stable prefix |
| Cache writes on most requests, few reads | Something before the breakpoint changes per request, such as a timestamp, or the gaps outlast the cache | Move what changes after the breakpoint, or use the 1-hour cache |
| Output dominates | High effort, long answers, or an agent loop that runs too many turns | Lower effort where the eval holds, ask for shorter answers, cap the turns |
| Many requests nobody waits for, such as a nightly eval | Realtime requests for offline work | [Message Batches]({filename}/study-notes/2026-12-07-realtime-vs-batch-requests.md), at half price |
| More tokens for the same text after moving from Claude 4.6 or older | The newer tokenizer, which gives about 30% more tokens | Count again with `count_tokens`, and compare cost per task |
| A cheap request, but an expensive day | Retries after failures or `max_tokens` cut-offs | Divide the cost by completed tasks, not requests |

## What should I watch out for?

- **`input_tokens` isn't all of your input.** With caching, it counts only the tokens after the last cache breakpoint. The total input is the sum of the three input fields.
- **Thinking is output you don't see.** On Claude 5 models, thinking blocks come back with empty text by default, but every thinking token is billed. `usage.output_tokens_details.thinking_tokens` says how many of the output tokens were thinking.
- **The price table has edges.** A Haiku 5.5 request whose prompt passes 100,000 tokens, cache reads and writes included, costs five times as much per token. Batches cost half, US-only inference with `inference_geo` costs 1.1 times, and fast mode costs more. `cost_parts` ignores all of these, so compare its total with the Console's usage page or the [Usage and Cost Analytics API](https://platform.claude.com/docs/en/manage-claude/usage-cost-analytics-api) before you trust it.
- **Token counts are estimates.** The docs say the count "is an estimate" that can differ from the request's actual input by a small amount, and that it ignores caching.
- **A cheaper request isn't a cheaper task.** A request that fails and is retried, or ends with a person fixing the result, costs more than its tokens. The cost guide says to compare "on cost per completed task, not per token".

## When is it worth it?

Before you change any setting to save money. Log usage from the first request, price it by part, and fix the largest part first: repeated input with caching, offline work with batches, output with effort and shorter answers, and the tier last, and only with an eval. Then price the log again, because the largest part moves.

For the desk, the largest part is the policy manual, sent 4,000 times a day, so the next step is [Prompt Caching]({filename}/study-notes/2026-12-07-prompt-caching.md).
