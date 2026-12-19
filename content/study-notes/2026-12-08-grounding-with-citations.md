---
Title: Grounding with Citations
Date: 2026-12-08 00:15
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: grounding-with-citations
Status: published
Series: CCDV-F Domain 6: Prompt and Context Engineering
---

**Grounding makes Claude answer only from documents that you supply, and the Claude API's citations feature returns, with each claim, the exact passage of those documents that supports it.** See [Citations](https://platform.claude.com/docs/en/build-with-claude/citations) and [Reduce hallucinations](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations) in the Claude docs.

The examples continue the expense assistant from [Full Context vs. Retrieval]({filename}/study-notes/2026-12-08-full-context-vs-retrieval.md), with Claude Opus 5.5 and the Python SDK `anthropic` 2.18.0.

## What problem does it solve?

An employee asks: "Can I expense the minibar and laundry from my 3-night stay in Lisbon?" Without the travel and expense policy, Claude can only answer from what companies usually allow, which may sound right and be wrong for yours. With the policy in the request, the answer is probably right, but nobody can see which sentence it rests on. And a question that the policy doesn't cover, such as an e-scooter ride, invites a confident guess.

Grounding fixes all three. The answer comes from the policy, every claim points to its passage, and "the policy doesn't cover this" is an allowed answer.

## How do I ground an answer?

Start with the prompt. Anthropic's guide to reducing hallucinations lists the basics:

- Tell Claude to answer only from the documents.
- Allow it to say that it doesn't know. The guide says this "can drastically reduce false information".
- For long documents, put them first and the question last, and ask for the relevant quotes before the answer.

Then turn on citations, so that the API, not the prompt, attaches the passages. Compared with asking for quotes in the prompt, the API guarantees that every citation points to a real place in your documents.

## How do I turn on citations?

Add `"citations": {"enabled": True}` to the document block. The policy here is plain text, and PDFs work the same way.

```python
import anthropic

client = anthropic.Anthropic()

with open("expense-policy.txt") as f:
    POLICY = f.read()

SYSTEM = (
    "You answer employees' questions about the travel and expense policy. "
    "Answer only from the policy document. If it doesn't answer the "
    "question, say so, and suggest asking the finance team."
)


def ask_policy(question: str) -> anthropic.types.Message:
    document = {
        "type": "document",
        "source": {
            "type": "text",
            "media_type": "text/plain",
            "data": POLICY,
        },
        "title": "Travel and Expense Policy",
        "context": "Version 2026-Q4, in force from 1 October 2026",
        "citations": {"enabled": True},
        "cache_control": {"type": "ephemeral"},
    }
    return client.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        system=SYSTEM,
        messages=[
            {
                "role": "user",
                "content": [document, {"type": "text", "text": question}],
            }
        ],
    )
```

The `title` and `context` fields reach Claude but can't be cited, so `context` is a good place for metadata such as the version. With citations on, the reply arrives as several text blocks. A block that states something from the policy has a `citations` list, and each citation carries `cited_text`, the passage word for word. This function joins the blocks and numbers the passages:

```python
def with_sources(response: anthropic.types.Message) -> str:
    answer, sources = "", []
    for block in response.content:
        if block.type != "text":
            continue
        answer += block.text
        for citation in block.citations or []:
            sources.append(citation.cited_text.strip())
            answer += f" [{len(sources)}]"
    notes = [f"[{n}] {text}" for n, text in enumerate(sources, start=1)]
    return "\n".join([answer, *notes])
```

For the minibar question, it printed the following. In this example Claude's replies are scripted, so the run is repeatable, and the policy is a shortened version:

```text
No to both.
Minibar charges aren't reimbursable [1].
Laundry is covered only for stays of five nights or more [2].
[1] Minibar charges, in-room films, and room upgrades are not reimbursable.
[2] Laundry is reimbursable for stays of five nights or more.
```

For the e-scooter question, the scripted answer was "The policy doesn't cover e-scooter rides. Please ask the finance team." It had no citations, because there was nothing to cite.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-08-grounding-with-citations/answer_blocks_and_policy.svg" width="760" height="340" class="zoomable" style="display: block; margin: 0 auto" alt="Left, the response content: a thinking block, then five text blocks. The text No to both has no citations. Minibar charges aren't reimbursable has one char_location citation, characters 497 to 569 of document 0. A full stop and line break has none. Laundry is covered only for stays of five nights or more has one citation, characters 569 to 627. A final full stop has none. Right, the policy document's section 4, Hotels, with its three sentences. Arrows join each cited block to the sentence it cites: the minibar sentence and the laundry sentence.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The API splits the answer at the citations. Plain text is cited by whole sentences, so a citation's character range always starts and ends at a sentence boundary.</figcaption>
</figure>

## What does a citation point to?

The API splits each document into *chunks*, the smallest units that Claude can cite, and the citation's type depends on the document:

| <span style="word-break: normal">Document</span> | Chunks | Citation type and location |
| --- | --- | --- |
| <span style="word-break: normal">Plain text</span> | Sentences | `char_location`: characters, from 0, end excluded |
| <span style="word-break: normal">PDF</span> | Sentences | `page_location`: pages, from 1, end excluded |
| <span style="word-break: normal">Custom content</span> | Your own blocks, unchanged | `content_block_location`: blocks, from 0, end excluded |
| <span style="word-break: normal">Search result</span> | Each text block | `search_result_location`: blocks of that result |

A document citation also has `document_index`, which counts the documents in the request from 0, and `document_title`. Use custom content when sentences are the wrong unit, such as for bullet lists or transcripts. Retrieved passages can go in as [search result blocks](https://platform.claude.com/docs/en/build-with-claude/search-results), which are cited the same way.

`cited_text` doesn't count toward output tokens, and it doesn't count as input when you send the reply back in a later turn. Enabling citations adds a few input tokens for the instructions and the chunking.

## Can I get JSON with citations?

Not in one request. If a request enables citations and also sets `output_config.format` for [structured outputs]({filename}/study-notes/2026-12-08-structured-outputs.md), the API returns a 400 error, because citations need to interleave with the text. The citations docs suggest asking for one line per field, in the form `field: value`, and parsing the lines in code. Then check that each field has a value and at least one citation, because the API guarantees neither. The other way is two requests: a cited answer first, then a structured extraction from it.

## What should I watch out for?

- **A citation shows where a passage is, not that it supports the claim.** Claude can cite a real sentence that says something else. In your evals, check each cited claim against its `cited_text`, with a string match or a model grader, as in [Code Graders vs. Model Graders]({filename}/study-notes/2026-12-07-code-graders-vs-model-graders.md).
- **An eval with only answerable questions can't catch guessing.** Add questions whose answers are deliberately missing from the documents, like the e-scooter ride, and measure how often Claude says so.
- **A prompt that asks for JSON only suppresses citations.** The request succeeds, but the docs warn that the reply may contain few or no citations. Ask for prose or `field: value` lines instead.
- **One request, one setting.** A request can't mix documents with citations on and off, and all its search results must use the same setting too.
- **Only text in the document body is cited.** Claude can't cite images, including images in PDFs, or the `title` and `context` fields.
- **Streamed citations arrive as separate events.** In a [stream]({filename}/study-notes/2026-12-07-streaming-responses.md), each `citations_delta` event adds one citation to the current text block. Collect them before you show the sources.

## When is it worth it?

Whenever someone acts on an answer drawn from documents, such as a policy, a contract, or a manual, and needs to check it. Citations cost a few input tokens and save the output tokens of quoting in the prompt.

For the expense assistant, ground every policy answer: the instruction to answer only from the policy, citations on the document, and the cited passages shown under each answer. An answer without citations should be the "not covered" kind. If an eval finds uncited answers of any other kind, tighten the instructions before you widen the documents.
