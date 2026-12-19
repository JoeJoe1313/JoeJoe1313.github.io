---
Title: Choosing a Claude Model
Date: 2026-12-07 21:00
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: choosing-a-claude-model
Status: published
Series: CCDV-F Domain 5: Model Selection and Optimization
---

**Choosing a Claude model means setting two dials for each task, the model tier and the effort level, and keeping the cheapest pair that still passes your eval.** See [Choosing the right model](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model) and the [models overview](https://platform.claude.com/docs/en/models/overview) in the Claude docs.

The examples continue the support desk from [Versioning Prompts and Models]({filename}/study-notes/2026-12-07-versioning-prompts-and-models.md), whose labeler reads its model and effort from `config/labeler.toml`. They use the Python SDK `anthropic` 2.18.0. Prices and defaults are as of December 2026.

## What problem does it solve?

The desk labels about 6,000 tickets a day as billing, delivery, damaged, or other. Since [Realtime vs. Batch Requests]({filename}/study-notes/2026-12-07-realtime-vs-batch-requests.md), it has done this with Claude Opus 5.5 at low effort, the model that also writes the replies. Nobody chose that model for labeling. It was simply the one the team already used.

Labeling and replying are different tasks. A label is one word from a fixed list, needed within seconds, and code can check it. A reply is read by a customer and has to follow the returns policy. A model that suits one task is likely to cost too much for the other, or not be good enough. Anthropic's guide to [optimizing for cost and intelligence](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence) puts it in one line: for "high-volume work with outputs you can check", try Claude Haiku 5.5 first.

## What are the two dials?

The first dial is the *tier*, the model itself. The current lineup:

|  | <span style="word-break: normal">Claude Haiku 5.5</span> | <span style="word-break: normal">Claude Sonnet 5.5</span> | <span style="word-break: normal">Claude Opus 5.5</span> | <span style="word-break: normal">Claude Fable 5.2</span> |
| --- | --- | --- | --- | --- |
| <span style="word-break: normal">Built for</span> | <span style="word-break: normal">Fast, high-volume work such as labels</span> | <span style="word-break: normal">Everyday coding and agents, at speed</span> | <span style="word-break: normal">Long agentic coding and knowledge work</span> | <span style="word-break: normal">Demanding reasoning and long-horizon agents</span> |
| <span style="word-break: normal">Input / output, per million tokens</span> | <span style="word-break: normal">$0.10 / $0.50</span> | <span style="word-break: normal">$2 / $10</span> | <span style="word-break: normal">$4 / $20</span> | <span style="word-break: normal">$8 / $40</span> |
| <span style="word-break: normal">Cache reads, times the input price</span> | <span style="word-break: normal">0.1</span> | <span style="word-break: normal">0.05</span> | <span style="word-break: normal">0.05</span> | <span style="word-break: normal">0.025</span> |
| <span style="word-break: normal">Latency</span> | <span style="word-break: normal">Fastest</span> | <span style="word-break: normal">Fast</span> | <span style="word-break: normal">Moderate</span> | <span style="word-break: normal">Moderate</span> |
| <span style="word-break: normal">Default effort</span> | <span style="word-break: normal"><code style="overflow-wrap: normal; word-break: normal">medium</code></span> | <span style="word-break: normal"><code style="overflow-wrap: normal; word-break: normal">high</code></span> | <span style="word-break: normal"><code style="overflow-wrap: normal; word-break: normal">medium</code></span> | <span style="word-break: normal"><code style="overflow-wrap: normal; word-break: normal">high</code></span> |
| <span style="word-break: normal">Thinking off</span> | <span style="word-break: normal">Yes, up to <code style="overflow-wrap: normal; word-break: normal">high</code> effort</span> | <span style="word-break: normal">Only up front, up to <code style="overflow-wrap: normal; word-break: normal">high</code></span> | <span style="word-break: normal">No</span> | <span style="word-break: normal">No</span> |

On Haiku 5.5 you turn thinking off with `thinking={"type": "disabled"}`. Sonnet 5.5 accepts `thinking={"type": "between_tools"}` instead, which skips thinking before the answer. All four take text and images, use tools, and have a 1M-token context window and up to 128K tokens of output. Haiku 5.5's prices are for prompts up to 100,000 tokens; longer prompts cost five times as much ([pricing](https://platform.claude.com/docs/en/about-claude/pricing#long-context-pricing)).

The second dial is the *effort level*, `output_config.effort`: `low`, `medium`, `high`, `xhigh`, or `max`. It shapes every output token, including thinking, text, and tool calls, and lower effort means fewer and terser tool calls. The [effort docs](https://platform.claude.com/docs/en/build-with-claude/effort) call it "a behavioral signal, not a strict token budget": at low effort Claude still thinks on a hard problem, just less. Thinking is billed as output tokens even when its text isn't returned, and it counts toward `max_tokens` ([thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)). The choosing guide adds that "tuning effort is often a better lever than switching models."

## How do I choose?

With your eval. The labeler already has one from Versioning Prompts and Models: tickets with the label a person gave them in `evals/labels.jsonl`, and each label's accepted accuracy in `evals/baseline.json`. Run it once for each candidate pair, and add up the cost from the same responses:

```python
import json
from collections import Counter

import anthropic

from labeler import label_params, text_of

client = anthropic.Anthropic()

# USD per million input and output tokens, as of December 2026.
# Claude Haiku 5.5's prices are for prompts up to 100,000 tokens.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
}


def measure(cases: list[dict], model: str, effort: str):
    right, total, dollars = Counter(), Counter(), 0.0
    price_in, price_out = PRICES[model]
    for case in cases:
        params = label_params(case) | {
            "model": model,
            "output_config": {"effort": effort},
        }
        response = client.messages.create(**params)
        answer = text_of(response).strip().lower()
        total[case["label"]] += 1
        right[case["label"]] += answer == case["label"]
        usage = response.usage
        dollars += usage.input_tokens * price_in / 1e6
        dollars += usage.output_tokens * price_out / 1e6
    accuracy = {label: right[label] / total[label] for label in total}
    return accuracy, dollars / len(cases) * 1000
```

The cost comes from each response's `usage`, not from the price list alone, because a pair that thinks more writes more output tokens. `measure` returns each label's accuracy and the cost per 1,000 tickets. Then try three tiers at two effort levels each, and compare every label with its baseline:

```python
cases = [json.loads(line) for line in open("evals/labels.jsonl")]
baseline = json.load(open("evals/baseline.json"))
for model in PRICES:
    for effort in ["low", "medium"]:
        accuracy, per_1000 = measure(cases, model, effort)
        holds = all(accuracy[k] >= baseline[k] for k in baseline)
        worst = min(accuracy, key=accuracy.get)
        verdict = "pass" if holds else f"FAIL on {worst}"
        print(f"{model:17} {effort:6} ${per_1000:.3f}  {verdict}")
```

In this example Claude's labels and token counts are scripted, so the run is repeatable. The numbers show how the choice is made, not how these models would label your tickets:

```text
claude-haiku-5-5  low    $0.012  FAIL on damaged
claude-haiku-5-5  medium $0.031  pass
claude-sonnet-5-5 low    $0.230  pass
claude-sonnet-5-5 medium $0.630  pass
claude-opus-5-5   low    $0.460  pass
claude-opus-5-5   medium $1.260  pass
```

The cheapest pair that passes is Haiku 5.5 at medium effort, for about a fifteenth of what the current pair costs per ticket, on the fastest tier. At low effort, Haiku 5.5 missed damaged tickets, so the effort level mattered as much as the tier. The change is the one-line pull request from Versioning Prompts and Models, `model = "claude-haiku-5-5"` and `effort = "medium"`, and the eval gate runs again before it merges.

## What about the tickets the cheaper model gets wrong?

Send them up a tier. A label is easy to check in code: it must be one of the four words, and the response must have finished. When it isn't, ask the model you trusted before:

```python
LABELS = {"billing", "delivery", "damaged", "other"}


def label(ticket: dict) -> str:
    response = client.messages.create(**label_params(ticket))
    answer = text_of(response).strip().lower()
    if response.stop_reason == "end_turn" and answer in LABELS:
        return answer
    params = label_params(ticket) | {"model": "claude-opus-5-5"}
    response = client.messages.create(**params)
    answer = text_of(response).strip().lower()
    if response.stop_reason == "end_turn" and answer in LABELS:
        return answer
    return "needs review"
```

A reply such as "damaged, and late", or one cut off at `max_tokens`, goes to Opus 5.5, and what Opus 5.5 can't label goes to a person. The cost guide recommends the same idea with effort: where you can check outputs, [re-run failures](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence#re-run-failures-at-higher-effort) at a higher setting. Count how often the fallback runs. If it runs often, the cheaper tier isn't really passing.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-choosing-a-claude-model/one_pair_per_task.svg" width="760" height="380" class="zoomable" style="display: block; margin: 0 auto" alt="Three tasks of the support desk, each with its own model and effort. Labeling each ticket, about 6,000 a day, goes to Claude Haiku 5.5 at medium effort, and a valid label goes to the team's queue. If the reply isn't one of the four labels or was cut off, the same request goes to Claude Opus 5.5, and if that fails too, a person reviews the ticket. Writing each reply goes to Claude Opus 5.5 at medium effort. Judging replies in the eval goes to Claude Sonnet 5.5 at high effort.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> One application, three pairs of tier and effort, each chosen for its own task. The labeler can use the cheapest tier because code checks every label and sends the rare failure up a tier.</figcaption>
</figure>

## What should I watch out for?

- **A new model can bring a new default effort.** Claude Opus 5.5 and Haiku 5.5 default to `medium`, while Claude Opus 5 defaulted to `high`. Set effort explicitly in the config, so a model change doesn't change it silently.
- **Thinking takes room in `max_tokens`.** On Haiku 5.5, thinking is on by default and counts toward the cap, so a small `max_tokens` can end a response before any text. `label` treats that as a failure and escalates. If it happens often, raise the cap or lower the effort.
- **Compare cost per completed task, not per token.** A cheaper tier that fails more often also pays for the retries and the reviews. The cost guide says to [compare models on cost per task](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence#compare-models-on-cost-per-task), and to price the hardest tenth of your tasks, not the typical one.
- **One overall score hides the hard cases.** Compare each label with its own baseline, as the sweep does. Damaged tickets are where Haiku 5.5 failed at low effort.
- **The choice expires.** Run the sweep again when the model, the prompt, or the traffic changes.

## Which should I use?

Start from the task, not the model. For high-volume work whose output code can check, such as labels, start with Claude Haiku 5.5, sweep its effort, and send failures up a tier. For open-ended work, start with Claude Opus 5.5 at its default effort, where Anthropic suggests most workloads start, and step effort or tier down only where your eval holds. Use Claude Fable 5.2 for demanding reasoning and long-horizon agents, or when Opus 5.5 at higher effort still falls short.

For the support desk, the labeler moves to Haiku 5.5 at medium effort, and the replies stay on Opus 5.5 until an eval shows that a cheaper pair holds. [Diagnosing API Costs]({filename}/study-notes/2026-12-07-diagnosing-api-costs.md) shows that the replies are where the money goes.
