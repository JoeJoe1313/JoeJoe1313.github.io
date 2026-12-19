---
Title: Structured Outputs
Date: 2026-12-08 00:30
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: structured-outputs
Status: published
Series: CCDV-F Domain 6: Prompt and Context Engineering
---

**Structured outputs constrain Claude's reply to a JSON schema that you supply, so the reply parses and has the fields and types your code expects, and strict tool use does the same for the arguments of a tool call.** See [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) and [Strict tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use) in the Claude docs.

The examples continue the expense assistant from [Grounding with Citations]({filename}/study-notes/2026-12-08-grounding-with-citations.md), with Claude Opus 5.5, the Python SDK `anthropic` 2.18.0, and Pydantic 2.14.4.

## What problem does it solve?

Every expense claim needs its receipt typed into the expense system. Claim `EXP-3318` attaches this one:

```text
HOTEL ASTER LISBOA
Rua das Flores 12, 1200-195 Lisboa
Invoice 88213                Date: 14/11/2026
3 nights, standard room   3 x 135.00   405.00
City tax                  3 x   2.00     6.00
TOTAL EUR                              411.00
Paid by card ending 4417
```

Asking Claude to "reply with JSON" works most of the time. The rest of the time, the code that reads the reply breaks on a sentence before the JSON, a missing field, or a total written as `"411,00"`. Older code forced JSON by starting Claude's reply with `{`, a *prefill*, but from Claude 4.6 models on, a request that ends with a partial assistant turn returns a 400 error.

Structured outputs move the format out of the prompt. The API compiles your schema into a grammar and uses it to constrain the tokens Claude can produce, so a normal reply is always valid JSON that matches the schema.

## How do I use it?

Describe the fields as a Pydantic model, and send its schema in `output_config.format`:

```python
import datetime
from typing import Literal

import anthropic
from pydantic import BaseModel, Field, ValidationError, field_validator

client = anthropic.Anthropic()


class Receipt(BaseModel):
    merchant: str | None
    date: datetime.date | None
    total: float | None = Field(gt=0)
    currency: str | None = Field(description="ISO 4217 code, such as EUR")
    category: Literal["lodging", "meals", "transport", "other"] | None

    @field_validator("category", mode="before")
    @classmethod
    def lowercase(cls, value):
        return value.lower() if isinstance(value, str) else value


FORMAT = {
    "type": "json_schema",
    "schema": anthropic.transform_schema(Receipt),
}
PROMPT = (
    "Extract the fields from this receipt. Use null for any field that "
    "the receipt doesn't show.\n\n<receipt>\n{text}\n</receipt>"
)
```

Every field can be `null`, so Claude can say that a value isn't on the receipt instead of inventing one. The receipt goes between `<receipt>` tags, which Anthropic's [prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) recommend for keeping instructions and input apart. `transform_schema` turns the model into a schema that the API accepts. The API doesn't support numeric limits such as `gt=0`, so `transform_schema` moves the limit into the field's description, where Claude reads it, and leaves the check to your code.

## What can still go wrong?

The grammar guarantees the shape of a normal reply, not of every reply, and not your own rules:

- **A refusal.** `stop_reason` is `"refusal"`. You get status 200 and pay for the tokens, but the text may not match the schema.
- **A cut-off reply.** At `max_tokens` the JSON can stop halfway. A retry needs a higher `max_tokens`.
- **Limits the API doesn't enforce.** Numeric and length limits, and rules that involve two fields, are your code's job.
- **Enum capitalization.** The docs say that capitalization of enum values isn't guaranteed, so `"Lodging"` can come back for `"lodging"`, with no error. The `lowercase` validator above handles it.

So read every reply in the same order: the stop reason first, then the schema and your rules, and then accept the result, retry once, or hand it to a person. `send_to_review` stands for your own review queue:

```python
def extract(receipt_text: str) -> Receipt | None:
    prompt = PROMPT.format(text=receipt_text)
    messages = [{"role": "user", "content": prompt}]
    for _ in range(2):
        response = client.messages.create(
            model="claude-opus-5-5",
            max_tokens=16000,
            messages=messages,
            output_config={"format": FORMAT},
        )
        if response.stop_reason != "end_turn":
            send_to_review(receipt_text, response.stop_reason)
            return None
        text = next(b.text for b in response.content if b.type == "text")
        try:
            return Receipt.model_validate_json(text)
        except ValidationError as error:
            messages += [
                {"role": "assistant", "content": response.content},
                {"role": "user", "content": f"Fix this:\n{error}"},
            ]
    send_to_review(receipt_text, "invalid after one retry")
    return None
```

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-08-structured-outputs/reading_a_reply.svg" width="760" height="300" class="zoomable" style="display: block; margin: 0 auto" alt="A flowchart. Claude's reply goes to a check of stop_reason. If it is end_turn, the reply goes to validation against the schema and your rules. If it is valid, the receipt is accepted. If it is invalid the first time, the reply and the error go back to Claude for one retry, and the new reply goes through the same checks. Any other stop reason, such as refusal or max_tokens, and a second invalid reply both go to the review queue, where a person decides.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Every reply passes the same two checks. Only a validation error gets a retry, because it tells Claude exactly what to fix.</figcaption>
</figure>

I ran each path offline, with Claude's replies scripted. `"Lodging"` came back as `category='lodging'`. A refusal and a cut-off reply each went to review after one request. A total of -411.00, as for a cancelled booking, failed validation, and the retry sent Claude its own reply and the error, which begins `1 validation error for Receipt`. When the second reply failed too, the receipt went to review.

## What about tools?

Set `"strict": true` on a tool definition, and Claude's calls to that tool always have a valid tool name and an input that matches its `input_schema`. Use it on tools where a malformed argument is costly, such as one that submits a claim for payment. You can use strict tools and JSON outputs in the same request.

Both share the schema limits, counted across all strict schemas in a request: at most 20 strict tools, 24 optional parameters, and 16 parameters with union types, which include nullable fields like those in `Receipt`. A schema that is too complex to compile returns a 400 error, "Schema is too complex for compilation". Recursive schemas aren't supported, and an object without listed keys, such as a `dict` field, can only come back empty: use a list of key-value pairs instead.

## What should I watch out for?

- **`parse()` raises before you can read the stop reason.** The SDK's shortcut, `client.messages.parse(output_format=Receipt)`, validates while it parses. In the offline run it raised a Pydantic `ValidationError` for both a refusal and a cut-off reply, so the code never saw `stop_reason`. Use `create` with `output_config`, as above, when you need to tell the cases apart.
- **A required field with no way out invites invention.** If `date` couldn't be `null`, a receipt without a date would still get one. Allow `null`, or add a status field, for every value that can be missing.
- **Citations and structured outputs don't mix.** A request with both returns a 400 error. [Grounding with Citations]({filename}/study-notes/2026-12-08-grounding-with-citations.md) describes the line-per-field alternative.
- **Asking for reasoning in a field can cause a refusal.** The docs warn that a property for the model's step-by-step reasoning can trigger a `reasoning_extraction` refusal. Ask for a short explanation instead.
- **The first request with a new schema is slower.** The API compiles the grammar and caches it for 24 hours from its last use. Changing the schema's structure compiles it again, and changing `output_config.format` also invalidates the [prompt cache]({filename}/study-notes/2026-12-07-prompt-caching.md) for that conversation.
- **Required fields come first.** The reply lists required properties before optional ones, each in schema order. Make every field required if the order matters.

## Which should I use?

Use JSON outputs whenever code reads Claude's final answer: a classification, an extraction, a filled form. Use strict tools where Claude's tool arguments must be valid before your code acts on them. Use neither for text that a person reads, and use citations when an answer must point to its sources.

For the receipts, the schema removes parse errors, and what remains is ordinary input validation: check the stop reason, validate, retry once with the error, and send the rest to a person. A receipt that reaches the expense system half filled in costs more than one that waits for review.
