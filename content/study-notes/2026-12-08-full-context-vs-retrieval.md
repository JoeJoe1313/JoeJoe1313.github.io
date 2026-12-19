---
Title: Full Context vs. Retrieval
Date: 2026-12-08 00:00
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: full-context-vs-retrieval
Status: published
Series: CCDV-F Domain 6: Prompt and Context Engineering
---

**Full context sends every document a task might need with each request, while retrieval keeps the documents in a search index and sends only the few passages that a search returns for each question.** Anthropic's [Introducing Contextual Retrieval](https://www.anthropic.com/research/contextual-retrieval) (September 2024) says when the first is enough, and [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) (September 2025) explains why less context is often better.

The examples use Claude Opus 5.5 and the Python SDK `anthropic` 2.18.0. Prices are as of December 2026.

## Why does the choice matter?

Your company runs an expense assistant. Employees ask it about the travel and expense policy, a 48-page document of about 30,000 tokens that finance revises once a quarter. Finance asks it about past claims: the archive holds 180,000 of them and grows by about 2,000 a day. Claim `EXP-3318` attaches invoice 88213 from Hotel Aster in Lisbon, and someone has to know whether that invoice was claimed before.

The two sources call for opposite designs. The policy is small, changes rarely, and almost every question needs it. A question such as "what can I claim on a three-day trip?" draws on several sections at once. The archive is far too large to send, changes every hour, and a question about one invoice needs only a handful of claims. Sending the archive with every request is impossible, and putting the policy behind a search adds a step that can miss the one paragraph that answers the question.

## What does full context look like?

You put the whole document in the request, before the question, and mark it for [prompt caching]({filename}/study-notes/2026-12-07-prompt-caching.md). Later requests that start with the same tools and document then read it from the cache instead of paying the full input price again.

```python
import anthropic

client = anthropic.Anthropic()

with open("expense-policy.txt") as f:
    POLICY = {
        "type": "document",
        "source": {
            "type": "text",
            "media_type": "text/plain",
            "data": f.read(),
        },
        "title": "Travel and Expense Policy, version 2026-Q4",
        "cache_control": {"type": "ephemeral"},
    }


def ask(question: str) -> anthropic.types.Message:
    return client.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        tools=[SEARCH_CLAIMS],
        messages=[
            {
                "role": "user",
                "content": [POLICY, {"type": "text", "text": question}],
            }
        ],
    )
```

`SEARCH_CLAIMS` is the search tool from the next section. The document comes first and the question last. Anthropic's [long context tips](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#long-context-prompting) say that queries at the end "can improve response quality by up to 30 percent in tests, especially with complex, multidocument inputs". To measure a document before you decide, the [token counting endpoint](https://platform.claude.com/docs/en/build-with-claude/token-counting) returns the input tokens of a request without running it.

On Opus 5.5, the 30,000-token policy costs $0.12 per question as plain input, at $4 per million tokens. Read from the cache, it costs $0.006, because cache reads on this model cost 0.05 times the input price ([Pricing](https://platform.claude.com/docs/en/about-claude/pricing)). Most other models charge 0.1 times.

## What does retrieval look like?

You give Claude a search tool. Your code runs the search and returns the best matches as [search result blocks](https://platform.claude.com/docs/en/build-with-claude/search-results), which carry a source and a title with each passage, so Claude can tell where each one came from. `claims_index` stands for your own search.

```python
SEARCH_CLAIMS = {
    "name": "search_claims",
    "description": (
        "Search past expense claims by merchant, invoice number, employee, "
        "or description. Returns at most 5 claims, best match first."
    ),
    "input_schema": {
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
    },
}


def search_claims(query: str) -> list[dict]:
    hits = claims_index.search(query, limit=5)
    return [
        {
            "type": "search_result",
            "source": f"claims://{hit.claim_id}",
            "title": f"{hit.claim_id}, {hit.employee}, {hit.date}",
            "content": [{"type": "text", "text": hit.summary}],
        }
        for hit in hits
    ]
```

When Claude calls `search_claims`, the tool loop from [Workflows vs. Agents]({filename}/study-notes/2026-12-07-workflows-vs-agents.md) runs it and returns the list as the `content` of the `tool_result`. A tool result that contains a search result must contain only search results. I checked the shape of both requests offline, with Claude's replies scripted, so the live API wasn't called.

How good the answers are now depends on the search. In the Contextual Retrieval post, two changes cut the share of searches that missed the right chunk in the top 20 from 5.7% to 2.9%: adding a short description of where each chunk sits in its document before indexing it, and combining embeddings with BM25, a keyword ranking. Reranking the matches brought it to 1.9%. Keyword search matters here because embeddings find similar meaning and can miss an exact identifier such as 88213.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-08-full-context-vs-retrieval/policy_and_search.svg" width="760" height="330" class="zoomable" style="display: block; margin: 0 auto" alt="Two requests for one question about claim EXP-3318. Request 1 holds the search_claims tool definition, the whole policy of 30,000 tokens marked as cached, and the question. Claude replies with a call to search_claims for invoice 88213. Your code searches the claims index of 180,000 claims, growing by 2,000 a day, and returns the 5 best matches. Request 2 holds the same tools, policy and question, Claude's call, and the 5 search results, and Claude answers.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The policy goes into every request and is read from the cache after the first. From the archive, only the five claims that the search returns reach Claude.</figcaption>
</figure>

## How do they compare?

| | Full context | Retrieval |
| --- | --- | --- |
| Size | Fits in the context window with room to spare | Larger than the window, or would crowd out the task |
| Changes | Rarely, so one cached copy stays valid | Often, and each search sees the latest data |
| What a question needs | Many parts of the documents at once | A few passages |
| Cost per question | Low once cached, high without the cache | Few tokens, plus the index you build and run |
| Typical failure | A detail is lost among everything else | The right passage isn't retrieved |
| Access control | Everyone who asks sees the whole document | The search can filter by who is asking |
| Setup | One request | Chunking, an index, and a search tool |

Retrieval doesn't have to mean a vector index. An agent can search *just in time* with ordinary tools: Claude Code finds files with glob and grep instead of an index, so there is no index to go stale.

## What should I watch out for?

- **Fitting in the window isn't the same as being used well.** As the context grows, accuracy and recall degrade, which the [context windows](https://platform.claude.com/docs/en/build-with-claude/context-windows) page calls *context rot*. Send what the task needs, not everything that fits, and remove boilerplate, duplicate pages, and old versions first.
- **Cached tokens still fill the context window.** Caching changes what the document costs and how fast it's read, not its size. `cache_read_input_tokens` count toward the window like `input_tokens`.
- **An old copy gives old answers.** When finance revises the policy, the new text no longer matches the cached prefix, so the first request writes a new cache entry. That works only if every server loads the same file. Put the version in the document's title, as above, so an answer can be traced to the version it came from.
- **Retrieval fails silently.** If the search misses the passage, Claude answers without it, and no prompt change helps. Test the search on its own: for questions with known answers, check that the right passage is in the results before you judge the answers.
- **A chunk must make sense alone.** "The rate is EUR 60" is useless without the section it came from. Split documents along sections, and send the source, title, and date with each chunk, as `search_claims` does.

## Which should I use?

Start with full context when the documents fit with room to spare, change rarely, and are reused across questions. The Contextual Retrieval post put the limit at about 200,000 tokens, roughly 500 pages. Opus 5.5 has a 1-million-token window, but context rot is a reason to stay well below the limit. Use retrieval when the documents are far larger than that, change faster than a cache stays useful, or must respect who can see what.

For the expense assistant, use both: the policy in full, cached, in every request, and a search tool for the archive. In one run, Claude reads the duplicate rule in the policy and looks up invoice 88213 in the archive.
