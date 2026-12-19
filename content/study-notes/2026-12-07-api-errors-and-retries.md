---
Title: API Errors and Retries
Date: 2026-12-07 12:00
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: api-errors-and-retries
Status: published
Series: CCDV-F Domain 2: Applications and Integration
---

**A failed Claude API call needs one of three responses, fixing the request, retrying it after a wait, or falling back to something else, and the error's type tells you which.** See [Claude API errors](https://platform.claude.com/docs/en/api/errors) and [Handle errors](https://platform.claude.com/docs/en/api/handle-errors) in the Claude docs.

The examples continue the support desk from [Realtime vs. Batch Requests]({filename}/study-notes/2026-12-07-realtime-vs-batch-requests.md) and [Streaming Responses]({filename}/study-notes/2026-12-07-streaming-responses.md), with Claude Opus 5.5 and the Python SDK `anthropic` 2.17.0. `label_params` and `text_of` come from the first note, and `reply` from the second.

## Why not retry every error?

The first version of the desk wrapped each call in a loop that tried it up to five times on any exception. One Monday, a deploy left a typo in the model ID. Every request returned 404 `not_found_error`, and the loop sent each one five times before giving up. Later that day, the API returned 529 `overloaded_error` during a spike in traffic. The SDK already retries those, twice by default, so each of the loop's five tries made three requests: 15 for every ticket, each one adding to the load. These counts come from an offline run with scripted responses.

A 404 fails every time until someone fixes the code. A 529 often clears after a short wait. And some failures raise nothing at all, because they arrive with HTTP status 200.

## What does each error mean?

| Status and type | What it means | What to do |
| --- | --- | --- |
| <span style="word-break: normal">400 <code style="overflow-wrap: normal; word-break: normal">invalid_request_error</code></span> | The request is malformed, or it reached a spend limit you set | Fix the request, or raise the limit |
| <span style="word-break: normal">401, 403</span> | The credential is invalid, or lacks access to this resource | Fix the credential or its permissions |
| <span style="word-break: normal">404 <code style="overflow-wrap: normal; word-break: normal">not_found_error</code></span> | Wrong path, or a wrong ID, such as a model ID | Fix the reference |
| <span style="word-break: normal">413 <code style="overflow-wrap: normal; word-break: normal">request_too_large</code></span> | Over the size limit, 128 MB for the Messages API | Send less |
| <span style="word-break: normal">429 <code style="overflow-wrap: normal; word-break: normal">rate_limit_error</code></span> | A rate limit, a ramp limit, or the monthly spend cap | Wait as long as `retry-after` says; waiting doesn't clear the spend cap |
| <span style="word-break: normal">500 <code style="overflow-wrap: normal; word-break: normal">api_error</code></span> | An internal error | Retry with backoff, unless `x-should-retry` is `false` |
| <span style="word-break: normal">504 <code style="overflow-wrap: normal; word-break: normal">timeout_error</code></span> | The request timed out while processing | Retry, and stream long requests |
| <span style="word-break: normal">529 <code style="overflow-wrap: normal; word-break: normal">overloaded_error</code></span> | The API is overloaded for all users | Retry with backoff, then fall back |
| <span style="word-break: normal">200, then an <code style="overflow-wrap: normal; word-break: normal">error</code> event</span> | A stream failed partway | Keep the partial text, and resume |
| <span style="word-break: normal">200, <code style="overflow-wrap: normal; word-break: normal">stop_reason</code> not <code style="overflow-wrap: normal; word-break: normal">end_turn</code></span> | A refusal, or a reply that was cut off | Don't use it as an answer |

Every error body has a `request_id`, and every response has a `request-id` header. Log it, since support asks for it.

## What does the SDK already do?

Before an error reaches your code, the SDK has already retried it if it could ([Retries](https://platform.claude.com/docs/en/api/errors#retries)):

- **Which errors:** connection errors, timeouts, and the statuses 408, 409, 429, and 500 and above. If the response has an `x-should-retry` header, the SDK follows it instead.
- **How often:** up to two retries, so three attempts in all. Set `max_retries` on the client to change it, or to 0 to turn retries off.
- **How long it waits:** as long as the `retry-after` header says. Without one, it backs off exponentially, from 0.5 up to 8 seconds.
- **What it never retries:** an error that arrives inside a stream.

So you don't need a retry loop of your own. An error that reaches your code is one that the SDK gave up on, or one that waiting can't fix.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-api-errors-and-retries/who_handles_errors.svg" width="760" height="420" class="zoomable" style="display: block; margin: 0 auto" alt="An API call, to label a ticket or write a reply, can end in five ways. 400, 401, 403, 404, or 413: the request is wrong, it isn't retried, and your code fixes it. 429, 5xx, or no connection: waiting might help, so the SDK retries twice, and then your code falls back. 200 followed by an error event: the stream failed partway, it isn't retried, and your code keeps the partial text and resumes. 200 with another stop reason, such as refusal or max_tokens: not an answer, so your code falls back. 200 with end_turn: a complete answer to use.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The SDK retries only the errors that waiting might fix. Every other path needs your code, including two that arrive with status 200.</figcaption>
</figure>

## How do I handle what reaches my code?

Catch each error by its class, narrowest first. The label decides which team sees a ticket, so a ticket that can't be labeled goes to a queue where a person sorts it. `alert` stands for your own code that notifies a person:

```python
UNSORTED = "unsorted"  # a person sorts these tickets by hand


def label_now(ticket: dict) -> str:
    try:
        response = client.messages.create(**label_params(ticket))
    except anthropic.EnforcedSpendLimitReachedError:
        alert("Monthly spend cap reached: requests fail until it resets")
        return UNSORTED
    except (
        anthropic.RateLimitError,
        anthropic.InternalServerError,
        anthropic.APIConnectionError,
    ):
        return UNSORTED  # the SDK has already retried with backoff
    # Any other error, such as a 400 or 404, is a bug: let it raise

    if response.stop_reason != "end_turn":
        return UNSORTED
    return text_of(response)
```

`EnforcedSpendLimitReachedError` is a subclass of `RateLimitError`, so its branch must come first. `InternalServerError` covers every 5xx status, 529 included, and `APIConnectionError` covers network failures and client timeouts. A 400 or 404 raises, because sending the request again would only hide the bug.

In the offline run, three 529 responses in a row made the SDK wait twice, for less than a second each time, before `label_now` returned `UNSORTED`. A 429 with `retry-after: 7` made it wait 7 seconds, and the second attempt returned the label.

## What about an error in the middle of a stream?

Once a stream has started, the API has already answered with status 200, so a later failure arrives as an `error` event. The SDK raises `APIStatusError` with a `status_code` of 200 and doesn't retry. By then, the customer has seen part of the chat reply. For Claude 4.6 and later models, the [streaming docs](https://platform.claude.com/docs/en/build-with-claude/streaming#error-recovery) recommend a new request with a user message that contains the partial response and asks Claude to continue:

```python
import time


def reply_with_resume(history: list[dict], show) -> str:
    shown = []

    def keep(text: str) -> None:
        shown.append(text)
        show(text)

    try:
        return reply(history, keep)
    except anthropic.APIStatusError as error:
        # An error event inside the stream: its status is 200, or None
        if error.type != "overloaded_error" or not shown:
            raise

    partial = "".join(shown)
    resume = {
        "role": "user",
        "content": (
            "Your previous response was interrupted and ended with "
            f"{partial!r}. Continue from where you left off."
        ),
    }
    time.sleep(5)
    return partial + reply(history + [resume], show)
```

The partial text goes in a user message because current models reject a request that ends with an assistant turn. Thinking and tool-call blocks can't be continued partway, so resume only from text. In the offline run, the first stream sent two pieces of text and then an `overloaded_error` event. The SDK sent no second request on its own, and `reply_with_resume` waited, asked Claude to continue, and joined the two parts.

## What should I watch out for?

- **A 200 isn't always an answer.** A refusal comes back as a normal response with `stop_reason` set to `refusal`, and a cut-off reply with `max_tokens`. Check the stop reason before you use the content. A refused request usually succeeds on another model, and Opus 5.5 can do that retry for you with [server-side fallback](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback#server-side-fallback), in beta. Batches reject that parameter, so `label_params` leaves it out.
- **The spend cap looks like a rate limit.** Both are 429 `rate_limit_error`. The cap has the error code `enforced_spend_limit_reached` and no `retry-after` header, and requests keep failing until the next month or a higher limit. The SDK still retries it: in the offline run, it sent each request three times.
- **Your own spend limit returns 400, not 429.** When usage reaches a limit you set in the Console, requests fail with `invalid_request_error`, so `label_now` raises as it would for a bug. The message starts with "You have reached your specified API usage limits".
- **A 429 can arrive below your rate limits.** A sharp rise in usage hits a [ramp limit](https://platform.claude.com/docs/en/api/rate-limits#ramp-limits), with the error code `ramp_limit_exceeded`. Start bulk jobs slowly and spread them out, or send them as a batch, which has no ramp limits.
- **A retry can repeat side effects.** The SDK retries only the API call. If your own code retries a larger step, such as writing a reply and emailing it, make sure a second run can't send the email twice.

## What should my code do?

Let the SDK retry, and keep its default unless you measure a reason to change it. Catch what reaches your code by class, narrowest first: let 4xx errors raise so you fix them, fall back on 429, 5xx, and connection errors, and alert a person about the spend cap. Then check every 200 as well: the stop reason of every response, and error events in every stream.

For the support desk, a ticket that can't be labeled goes to a person instead of waiting, and a chat reply that breaks partway continues from where it stopped.
