---
Title: Bloat and Drift in Long Agent Sessions
Date: 2026-12-08 00:45
Category: Computer Science
Tags: cs, ai, llm, agents, study-notes
Slug: bloat-and-drift
Status: published
Series: CCDV-F Domain 6: Prompt and Context Engineering
---

**In a long agent session, *bloat* is a context window filling up with material the agent no longer needs, mostly old tool results, and *drift* is the agent losing hold of a rule or decision from early in the session; both make the agent worse as the session goes on, and they need different fixes.** See [Context editing](https://platform.claude.com/docs/en/build-with-claude/context-editing) and [Compaction](https://platform.claude.com/docs/en/build-with-claude/compaction) in the Claude docs.

The examples continue the expense assistant from [Structured Outputs]({filename}/study-notes/2026-12-08-structured-outputs.md), with Claude Opus 5.5 and the Python SDK `anthropic` 2.18.0. Context editing and compaction are in beta as of December 2026.

## Why tell them apart?

At month end, an audit agent reviews November's 600 expense claims in one session. For each claim it calls `get_claim` and `get_receipt` and reads the results. Its rules say: flag every claim over EUR 500 that has no manager approval. By claim 400, two things have gone wrong. Each turn takes longer and costs more than the one before. And claim `EXP-3391`, EUR 780 with no approval, went through without a flag.

From outside, both look like "the agent got worse over time". The first is bloat: hundreds of receipts that the agent finished with long ago are still in the history, and every request sends them again. The second is drift: the rule stopped being applied. A larger context window fixes neither. Anthropic's [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) expects "context windows of all sizes" to suffer from context pollution, and the [context windows](https://platform.claude.com/docs/en/build-with-claude/context-windows) page notes that accuracy and recall degrade as the token count grows.

## How do I tell which one it is?

Read the session's trace, as in [Agent Traces]({filename}/study-notes/2026-12-07-agent-traces.md). Two numbers settle most cases: the input size of each turn, which is `input_tokens` plus the two cache fields in `usage`, and the first turn where a rule should have applied and didn't.

| What you see | Likely cause | First fix |
| --- | --- | --- |
| Input grows every turn, mostly old tool results, and turns get slower and costlier | Bloat | Smaller tool results, then clear old ones |
| A reply stops because the context window is full | Bloat that reached the limit | Less input; a higher `max_tokens` doesn't help |
| An early rule or decision stops being applied, or work is repeated | Drift | Rules in the system prompt, decisions carried through compaction |
| The task changed, or the history is mostly dead ends | A polluted history | A fresh session with a short handoff note |

A reply cut off by a full window has `stop_reason` set to `model_context_window_exceeded`.

## How do I remove old tool results?

Start at the source: `get_receipt` can return the fields that [Structured Outputs]({filename}/study-notes/2026-12-08-structured-outputs.md) extracts, instead of the receipt's full text. Then let the API clear what's left. With *context editing*, the API replaces the oldest tool results with a placeholder once the input passes a threshold. It edits on the server, before Claude sees the request, and your code keeps the full history.

```python
import anthropic

client = anthropic.Anthropic()
BETAS = ["context-management-2025-06-27", "compact-2026-09-04"]

AUDIT_RULES = (
    "You audit last month's expense claims. Flag every claim over EUR 500 "
    "that has no manager approval. Never approve or reject a claim "
    "yourself: report a verdict for each one, for a person to confirm."
)

CLEAR_OLD_RESULTS = {
    "type": "clear_tool_uses_20250919",
    "trigger": {"type": "input_tokens", "value": 100000},
    "keep": {"type": "tool_uses", "value": 5},
    "clear_at_least": {"type": "input_tokens", "value": 20000},
}


def next_turn(messages: list) -> anthropic.types.beta.BetaMessage:
    response = client.beta.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        betas=BETAS,
        system=AUDIT_RULES,
        tools=TOOLS,
        messages=messages,
        context_management={"edits": [CLEAR_OLD_RESULTS]},
    )
    if response.context_management:
        for edit in response.context_management.applied_edits:
            print(
                f"Cleared {edit.cleared_tool_uses} tool results, "
                f"{edit.cleared_input_tokens} tokens"
            )
    return response
```

`TOOLS` stands for the agent's tool definitions, and `BETAS` also names the compaction beta used in the next section. By default, clearing starts at 100,000 input tokens and keeps the 3 most recent tool uses. Here it keeps 5. Each clearing changes the start of the prompt and so invalidates the prompt cache from that point, which is why `clear_at_least` skips any clearing that would free fewer than 20,000 tokens. `exclude_tools` protects tools whose results must stay, and `clear_tool_inputs` clears Claude's tool calls too. The response's `applied_edits` says what was cleared: in the offline run, with a scripted response, the function printed `Cleared 41 tool results, 61230 tokens`.

## How do I stop rules from drifting?

Put standing rules where nothing removes them. Clearing replaces tool results and compaction replaces messages with a summary, but neither changes the top-level `system` prompt, which goes with every request. That's why `AUDIT_RULES` is the system prompt, not the first user message. A rule given in a tool result can be cleared. A rule in a `role: "system"` message inside the conversation can be summarized: the docs say such messages "are summarized too, so their text instructions stop applying".

Decisions made during the session, such as which claims are done and which are flagged, live only in the conversation. *Compaction* replaces the older turns with a summary that Claude writes on the server. With *on-demand* compaction, your code decides when:

```python
KEEP = (
    "Summarize this expense audit so that it can continue. Keep every "
    "claim ID reviewed so far with its verdict, every flagged claim and "
    "why, and the next claim to review. Do not call tools; respond with "
    "the summary text only."
)


def compact(messages: list) -> list:
    response = client.beta.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        betas=BETAS,
        system=AUDIT_RULES,
        tools=TOOLS,
        messages=messages,
        compaction={"type": "summarize", "instructions": KEEP},
    )
    if response.stop_reason != "compaction":
        return messages  # no summary this time: carry on, retry later
    return [
        {"role": "assistant", "content": response.content},
        {"role": "user", "content": "Continue the audit."},
    ]
```

`instructions` replaces the default summary prompt entirely, so it must name everything the summary has to keep, and the docs recommend telling Claude not to call tools. A successful request returns `stop_reason` `"compaction"` and a single compaction block. The block goes first in the history, in place of every message it summarizes, and must be sent back exactly as returned, with the beta header on every later request. Any other stop reason means there is no summary, so the function keeps the history for another try after the next turn. A compaction request can't carry `context_management`, which is why `compact` leaves it out.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-08-bloat-and-drift/what_fills_the_window.svg" width="760" height="360" class="zoomable" style="display: block; margin: 0 auto" alt="Three bars show what one request contains late in the audit. Without edits: the system prompt with the audit rules, the task, about 800 old tool calls with their full results, the 5 latest tool results, and the next turn; the old calls and results take most of the bar. With clearing: the same system prompt and task, the old tool calls with their results cleared, the 5 latest results, and the next turn. After compaction: the same system prompt, one compaction block with the summary, and the next turn. The system prompt is unchanged in all three.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Clearing removes old tool results but keeps the calls, so Claude still sees what it did. Compaction also condenses the decisions into a summary. Neither changes the system prompt.</figcaption>
</figure>

## What about subagents and fresh sessions?

A reading-heavy side task fits a subagent: it reads 40 receipts in its own context window and returns a short summary, so the main agent's context stays small. The context engineering post puts such summaries at 1,000 to 2,000 tokens, and [Skills vs. Subagents]({filename}/study-notes/2026-12-07-skills-vs-subagents.md) shows the pattern in Claude Code.

When the task has changed, or the history is mostly failed attempts, a summary keeps the noise. Start a fresh session with a short handoff note: the goal, the decisions so far, the current state, and the next step. Anthropic's [prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) suggest considering a fresh context window over compaction, because current models are good at recovering state from files.

## What should I watch out for?

- **`instructions` replaces the default prompt, it doesn't add to it.** A summary prompt that forgets the flagged claims loses them. Write the list of what to keep from a real trace, and test it.
- **Compaction drops attachments.** Images, documents, and fetched URLs in the summarized messages are gone afterwards. Restate or re-upload anything a later turn still needs.
- **The summary costs a request.** The compaction call is billed like any other. Its usage is in `usage.iterations`, while the top-level `input_tokens` and `output_tokens` are 0, so sum the iterations when you track spend.
- **A pending tool call blocks compaction.** If the last assistant turn ends in a tool call with no result yet, the compaction request returns a 400 error. Compact after the tool results are in the history, as the audit loop does.
- **Threshold compaction is a different feature with different rules.** It's the `compact_20260112` edit in `context_management.edits`, and it compacts by itself inside an ordinary request once the input reaches a trigger, 150,000 tokens by default. Don't mix code from its page with on-demand code. The compaction overview recommends on-demand compaction wherever it's available.
- **Drift needs a test that runs long.** A test with five claims can't catch a rule forgotten at claim 400. Add a case that places a claim like `EXP-3391` late in a long session.

## What should I try first?

Fix bloat at the source first: return smaller tool results. Then clear old results with context editing. For drift, move standing rules into the system prompt and compact with instructions that list the decisions to keep. Hand reading-heavy side tasks to a subagent, and start fresh when the history is mostly dead ends.

For the audit agent, that means receipts reduced to their fields, clearing with `keep` set to 5, the EUR 500 rule in `AUDIT_RULES`, and a compaction prompt that carries every verdict and flag forward.
