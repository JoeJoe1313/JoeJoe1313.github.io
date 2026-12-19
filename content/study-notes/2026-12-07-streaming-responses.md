---
Title: Streaming Responses
Date: 2026-12-07 11:00
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: streaming-responses
Status: published
Series: CCDV-F Domain 2: Applications and Integration
---

**Streaming sends a Claude API response as a series of server-sent events while Claude writes it, so your app can show the first words long before the last one exists.** See [Streaming messages](https://platform.claude.com/docs/en/build-with-claude/streaming) in the Claude docs.

The examples continue the support desk from [Realtime vs. Batch Requests]({filename}/study-notes/2026-12-07-realtime-vs-batch-requests.md), with Claude Opus 5.5 and the Python SDK `anthropic` 2.17.0.

## What problem does streaming solve?

The customer behind ticket `TKT-2048` asks in the chat what happens next with order 7731. Claude's reply can take many seconds to write, thinking included. Without streaming, the chat window stays empty until the last word is done, and then the whole reply appears at once.

Long outputs have a second problem. Some networks drop a connection that stays idle, so a long request that waits silently for its response can fail with no response at all ([Long requests](https://platform.claude.com/docs/en/api/errors#long-requests)). The SDK refuses to try: in `anthropic` 2.17.0, a call without streaming whose `max_tokens` is above 21,333 raises `ValueError: Streaming is required for operations that may take longer than 10 minutes`.

## How do I stream a reply?

The SDK's stream helper gives you the text as it arrives, and the complete message at the end. `show` stands for your code that sends text to the chat window, and `SUPPORT_RULES` for the system prompt:

```python
import anthropic

client = anthropic.Anthropic()


def reply(history: list[dict], show) -> str:
    with client.messages.stream(
        model="claude-opus-5-5",
        max_tokens=16000,
        system=SUPPORT_RULES,
        messages=history,
    ) as stream:
        for text in stream.text_stream:
            show(text)
        message = stream.get_final_message()

    if message.stop_reason != "end_turn":
        show(f"\n[This reply is incomplete: {message.stop_reason}]")
    return "".join(b.text for b in message.content if b.type == "text")
```

`text_stream` yields only text, so Claude's thinking never reaches the customer. `get_final_message()` returns the same `Message` that a call without streaming returns, so the [stop reason](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons) is there to check. If the reply ended for any reason other than `end_turn`, such as `max_tokens`, the customer is told it's incomplete instead of reading a reply that just stops.

## What arrives in the stream?

Each event has a type, and the types always come in this order:

1. `message_start`: a message with empty `content` and `stop_reason` set to `null`.
2. For each content block, a `content_block_start`, any number of `content_block_delta` events, and a `content_block_stop`. Each block has an `index`, its position in the final `content` list.
3. One or more `message_delta` events, with the `stop_reason` and the token usage. The usage counts are cumulative.
4. `message_stop`, the end of the message.

`ping` events can arrive anywhere, and new event types may be added later, so ignore any type you don't recognize. Figure 1 shows a reply that starts with a thinking block. On Claude Opus 5.5, thinking can't be turned off, and a thinking block's text is empty by default ([thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)), so its deltas carry nothing to show.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-streaming-responses/stream_event_order.svg" width="760" height="480" class="zoomable" style="display: block; margin: 0 auto" alt="The events of one streamed reply, from top to bottom: message_start with stop_reason null; block 0, a thinking block, with content_block_start, two content_block_delta events that carry an empty thinking_delta and a signature_delta, and content_block_stop, marked as the point where a handler that stops shows the customer nothing; block 1, a text block, with content_block_start, n content_block_delta events of text to show, and content_block_stop; then message_delta with stop_reason end_turn and the usage; and message_stop, the end. Ping events can arrive anywhere.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The first <code>content_block_stop</code> ends only the thinking block. The reply's text comes later, and its stop reason comes after all the blocks.</figcaption>
</figure>

Without the helper, pass `stream=True` and read the events yourself. This function does the same job as `reply`:

```python
def reply_from_events(history: list[dict], show) -> str:
    events = client.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        system=SUPPORT_RULES,
        messages=history,
        stream=True,
    )
    parts, stop_reason = [], None
    for event in events:
        if event.type == "content_block_delta":
            if event.delta.type == "text_delta":
                parts.append(event.delta.text)
                show(event.delta.text)
        elif event.type == "message_delta":
            stop_reason = event.delta.stop_reason
        # content_block_stop ends one block, not the message.
        # ping and event types you don't know need nothing.

    if stop_reason != "end_turn":
        show(f"\n[This reply is incomplete: {stop_reason}]")
    return "".join(parts)
```

Only `text_delta` events carry reply text. The other delta types belong to other blocks: `thinking_delta` and `signature_delta` to thinking blocks, and `input_json_delta` to tool calls. If the stream ends without a `message_delta`, `stop_reason` stays `None`, and the reply is flagged as incomplete.

## Why does my streamed reply come out empty or cut short?

A common bug is a handler that treats the first `content_block_stop` as the end of the response. That event ends one block, not the message. When the response starts with a thinking block, as in Figure 1, the handler stops before the text block begins, and the customer sees nothing. When a response has several text blocks, it stops after the first one. Either way, nothing reports an error, because the handler never reads the stop reason.

In this example the API's events are scripted, so the run is repeatable. Given the stream in Figure 1, a handler that stopped at the first `content_block_stop` showed an empty reply, and `reply_from_events` showed all three pieces of the text. The fix is to keep reading until the stream ends, and to take the stop reason from `message_delta`.

## How can a stream fail?

In three ways, and only the first is retried for you ([Handle an error in a stream](https://platform.claude.com/docs/en/api/handle-errors#handle-an-error-in-a-stream)):

- **Before it starts.** The request gets an error status, such as 529 when the API is overloaded, and the SDK retries it as it would any other request.
- **With an error event.** Once the stream has started, the API has already answered with status 200, so it sends a failure as an `error` event, such as `overloaded_error`. The SDK raises `APIStatusError` and doesn't retry.
- **With a dropped connection.** No event arrives. In `anthropic` 2.17.0, the SDK raises `APIConnectionError`, and doesn't retry either.

The offline runs showed all three. In the last two cases, the customer has already seen part of the reply. [API Errors and Retries]({filename}/study-notes/2026-12-07-api-errors-and-retries.md) shows how to keep that text and ask Claude to continue from it.

## What should I watch out for?

- **`message_start` has no stop reason yet.** Its `stop_reason` is always `null`. Read it from `message_delta`, or from `get_final_message()`.
- **Tool input arrives in pieces.** Each `input_json_delta` carries a fragment of JSON. Join the fragments and parse them at `content_block_stop`, or let the SDK helper do it. By default, the API sends a value only once it's complete, so a long tool input can pause the stream. Don't run a tool whose input was cut off by `max_tokens`.
- **Usage in `message_delta` is cumulative.** Each event has the total so far, so take the last one instead of adding them up.
- **Thinking comes before the text.** Claude can think for a while before the first `text_delta`. Show that a reply is on its way as soon as `message_start` arrives.

## When is it worth it?

Stream whenever a person watches the reply arrive, and whenever `max_tokens` is large, even if nobody watches: then call `get_final_message()` and treat the result like any other response. Skip streaming for short calls whose result your code reads all at once, such as the ticket label, and for batches, which can't stream.

Use the SDK helper unless you need the raw events. If you handle the events yourself, read until the stream ends after `message_stop`, take the stop reason from `message_delta`, and ignore event types you don't know.
