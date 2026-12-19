---
Title: Realtime vs. Batch Requests
Date: 2026-12-07 10:00
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: realtime-vs-batch-requests
Status: published
Series: CCDV-F Domain 2: Applications and Integration
---

**A realtime request to the Claude API returns its answer while your code waits, while the Message Batches API takes up to 100,000 requests in one call, processes them asynchronously within 24 hours, and charges half the standard price.** See [Batch processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing) in the Claude docs.

The examples use Claude Opus 5.5 with the Python SDK `anthropic` 2.17.0. Prices and limits are as of December 2026.

## Why not send every request the same way?

A support desk uses Claude to label each ticket as billing, delivery, damaged, or other, and the label decides which team sees it. When a customer opens ticket `TKT-2048` in the chat, "Order 7731 arrived with a cracked screen", the customer is waiting for that team to answer. The label is needed within seconds, so it's a realtime request.

Tickets that arrive by email overnight are different. Nobody reads them before the team starts at 9:00, so labeling each one the moment it arrives gains nothing. Sending them one by one would still work, but at full price, and against the same rate limits that the chat depends on. Batches have their own limits and don't count against the realtime ones. Sending the night's tickets as one batch costs half as much: for Claude Opus 5.5, $2 instead of $4 per million input tokens, and $10 instead of $20 per million output tokens.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-realtime-vs-batch-requests/realtime_and_batch.svg" width="760" height="340" class="zoomable" style="display: block; margin: 0 auto" alt="Two paths. Top, realtime, while the customer waits: chat ticket TKT-2048 goes as one request, gets the label damaged in seconds, and is routed to the damage team at once. Bottom, batch, when nobody waits until 9:00: the night's tickets TKT-2046, TKT-2047, and TKT-2048 go in one batch, which runs asynchronously within 24 hours at half price. The results file lists them in a different order: TKT-2048 damaged, TKT-2046 billing, TKT-2047 expired. They are joined on custom_id, the labels are ready by 9:00, and the expired ticket goes in the next batch.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Both paths send the same request. The batch returns results in its own order, so the ticket number in <code>custom_id</code> is what connects each label to its ticket.</figcaption>
</figure>

## How do I send one request at a time?

Both paths use the same request. `label_params` builds it from a ticket, and `text_of` reads the label from Claude's reply:

```python
import time

import anthropic

client = anthropic.Anthropic()


def label_params(ticket: dict) -> dict:
    prompt = (
        "Label this support ticket as billing, delivery, damaged, or "
        f"other. Reply with the label only.\n\n{ticket['text']}"
    )
    return {
        "model": "claude-opus-5-5",
        "max_tokens": 1024,
        "output_config": {"effort": "low"},
        "messages": [{"role": "user", "content": prompt}],
    }


def text_of(message) -> str:
    return "".join(b.text for b in message.content if b.type == "text")
```

Labeling is a simple task, so `effort` is low. In realtime, you send the request and wait for the answer. `route` stands for your own code that assigns the ticket to a team:

```python
response = client.messages.create(**label_params(ticket))
if response.stop_reason == "end_turn":
    route(ticket["id"], text_of(response))
```

The label is used only when `stop_reason` is `end_turn`. Any other [stop reason](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons), such as `max_tokens` or `refusal`, means the reply isn't a complete answer.

## How do I send a batch?

Each request in a batch is a `custom_id` plus the same `params` that a realtime call takes. You create the batch, check it until its `processing_status` is `ended`, and then read one result for each request:

```python
def submit(tickets: list[dict]) -> str:
    requests = [
        {"custom_id": t["id"], "params": label_params(t)} for t in tickets
    ]
    return client.messages.batches.create(requests=requests).id


def collect(batch_id: str) -> tuple[dict, dict]:
    while True:
        batch = client.messages.batches.retrieve(batch_id)
        if batch.processing_status == "ended":
            break
        time.sleep(60)

    labels, failed = {}, {}
    for item in client.messages.batches.results(batch_id):
        result = item.result
        if result.type != "succeeded":
            failed[item.custom_id] = result.type  # errored, expired, ...
        elif result.message.stop_reason != "end_turn":
            failed[item.custom_id] = result.message.stop_reason
        else:
            labels[item.custom_id] = text_of(result.message)
    return labels, failed
```

Most batches finish in less than an hour. Results come back in any order, so `collect` keys everything by `custom_id`, which here is the ticket number. Each result has one of four types:

- **`succeeded`**: the message was created. It still has a stop reason to check, and it's the only type you pay for.
- **`errored`**: the request was invalid, or a server error stopped it.
- **`canceled`**: you canceled the batch before this request ran.
- **`expired`**: the batch reached its 24-hour limit before this request ran.

In this example the API's responses are scripted, so the run is repeatable. Five tickets went in, and their results came back in a different order. `collect` returned these labels and failures:

```text
{'TKT-2048': 'damaged', 'TKT-2046': 'billing'}
{'TKT-2047': 'expired', 'TKT-2049': 'errored', 'TKT-2050': 'refusal'}
```

Each failure needs its own fix. `TKT-2047` never ran, so it goes in the next batch unchanged. For `TKT-2049`, read `item.result.error.error.type`: an `invalid_request_error` fails again until you fix the request, while a server error can be sent again. `TKT-2050` was refused, so it needs a different prompt or model, or a person.

## How do they compare?

| | Realtime requests | Message Batches |
| --- | --- | --- |
| Who is waiting | A person or a system, for this answer | Nobody, until the whole batch ends |
| Price | Standard | 50% of standard, for input and output |
| When results arrive | In seconds, or piece by piece when streaming | Most within an hour; requests still waiting after 24 hours expire |
| Size | One request, up to 128 MB | Up to 100,000 requests or 256 MB per batch |
| Order of results | One answer per call | Any order; match them on `custom_id` |
| A malformed request | Fails at once with a 400 error | Shows up as `errored` only after the whole batch ends |
| Streaming, fast mode, server-side fallback | Available | Rejected with a validation error |
| Rate limits | Per model, including ramp limits after a sharp increase | Separate limits on batch calls and queued requests; no ramp limits |
| Prompt caching | As usual | Best effort; use the 1-hour cache for shared context |

The limits come from [Rate limits](https://platform.claude.com/docs/en/api/rate-limits#message-batches-api) and [Claude API errors](https://platform.claude.com/docs/en/api/errors#request-size-limits).

## What should I watch out for?

- **Results don't come back in the order you sent them.** Joining them by position puts labels on the wrong tickets. Key every result by `custom_id`.
- **`custom_id` has a strict format.** It must be unique in the batch and 1 to 64 characters long, using only letters, digits, hyphens, and underscores. `TKT-2048` works, but `#2048` or an email address doesn't, so map such IDs to safe ones.
- **A malformed request fails late.** The API checks each request asynchronously and reports validation errors only after the whole batch has ended. Send one request of the same shape through the realtime API before you submit thousands.
- **Requests can expire.** Processing slows down when demand is high, and requests still waiting after 24 hours expire. You don't pay for them. Send them again in a new batch with the same `custom_id`.
- **Caching across a batch is best effort.** Requests run concurrently and in any order. For a shared system prompt, use the [1-hour cache duration](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#1-hour-cache-duration), because a batch can take longer than the default 5 minutes.
- **A batch can't be changed.** To fix one, cancel it and submit a new one. Cancellation might not take effect at once, and only requests that hadn't run yet come back as `canceled`.

## Which should I use?

Ask who is waiting for the answer. If a person or a synchronous system needs it now, send a realtime request, and [stream it]({filename}/study-notes/2026-12-07-streaming-responses.md) when the answer is long. If nobody needs it for hours, put it in a batch: you pay half, and the work stays off the rate limits that your realtime traffic needs.

For the support desk, that means chat tickets are labeled in realtime, and the night's email tickets go out as one batch at the end of the day. When the batch ends, the expired and server-error tickets go in the next batch, and the rest go to a person.
