---
Title: Agent Traces
Date: 2026-12-07 09:00
Category: Computer Science
Tags: cs, ai, llm, agents, study-notes
Slug: agent-traces
Status: published
Series: CCDV-F Domain 1: Agents and Workflows
---

**An agent trace is the record of one run, turn by turn: which tools Claude called with which inputs, what came back, and why each response stopped.** An agent picks its own path, so when a run fails, the trace is where you see why. Anthropic describes the same problem in [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system): users reported agents "not finding obvious information", and adding full production tracing is what let the team see why.

A *turn* here is one request to Claude and its response. The examples use the invoice agent from [Workflows vs. Agents]({filename}/study-notes/2026-12-07-workflows-vs-agents.md), with Claude Opus 5.5 and the Python SDK `anthropic` 2.17.0.

## What problem does a trace solve?

The agent investigates why invoice `INV-1042` doesn't match purchase order `PO-77`. One night the warehouse system is down, and the run ends with:

```text
Needs review: turn limit reached
```

The person reviewing the invoice learns nothing, and the run used all ten turns. The final message says where the run stopped, but not what went wrong.

## How do I get a trace?

In your own loop, log every turn. These two functions print one:

```python
def log_turn(turn: int, response) -> None:
    print(f"turn {turn}: {response.stop_reason}")
    for b in response.content:
        if b.type == "tool_use":
            print(f"  call {b.name} {json.dumps(b.input)}")


def log_result(result: dict) -> None:
    status = "error" if result.get("is_error") else "ok"
    print(f"  {status}: {result['content'][:60]}")
```

In `investigate`, number the turns with `for turn in range(1, MAX_TURNS + 1)` and call `log_turn(turn, response)` after each request. In `run_tool`, call `log_result(result)` just before it returns. In production, write the same fields to your logs as JSON lines instead of printing them. The failed run then shows this, shortened here. In this example Claude's replies are scripted, so the run is repeatable:

```text
turn 1: tool_use
  call get_invoices {"po_number": "PO-77"}
  call get_deliveries {"po_number": "PO-77"}
  ok: [{"number": "INV-1042", "total": 1320.0}]
  error: ConnectionError: warehouse system timed out; try again
turn 2: tool_use
  call get_deliveries {"po_number": "PO-77"}
  error: ConnectionError: warehouse system timed out; try again
turn 3: tool_use
  call get_deliveries {"po_number": "PO-77"}
  error: ConnectionError: warehouse system timed out; try again
...
turn 10: tool_use
  call get_deliveries {"po_number": "PO-77"}
  error: ConnectionError: warehouse system timed out; try again
Needs review: turn limit reached
```

Other runtimes record the trace for you:

| Runtime | Where the trace is |
| --- | --- |
| Your own loop on the Messages API | Only what you log |
| Agent SDK | The messages that `query()` yields: each tool call, each result, and a final `ResultMessage` |
| `claude -p` | Every message, with `--output-format stream-json --verbose` |
| Claude Code | One transcript per session under `~/.claude/projects/`, deleted after 30 days by default |
| Managed Agents | The session's event history, which you can fetch in full |

See [Run Claude Code programmatically](https://code.claude.com/docs/en/headless) and [the .claude directory](https://code.claude.com/docs/en/claude-directory).

## How do I read one?

Read from the top, not from the end:

1. **Find the first turn that goes wrong.** Everything after it is fallout.
2. **Ask what your code should have done at that turn**: stop, retry, check, or ask a person.
3. **Name what's missing**, using the table in the next section.
4. **Fix it in code** before you add words to the prompt.

In the example, turn 1 is fine. Claude makes two calls at once, one fails, and the failure comes back with `is_error`, as it should. Turn 2 is the first wrong turn: Claude repeats the call that just failed, with the same input, as the error message invited it to. Turns 3 to 10 add nothing new.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-agent-traces/first_wrong_turn.svg" width="760" height="300" class="zoomable" style="display: block; margin: 0 auto" alt="Two runs of the invoice agent. Before the fix: turn 1 makes two calls and one fails; turn 2, marked as the first wrong turn, repeats the failed call; turns 3 to 10 repeat it 8 more times and are marked as fallout; the run stops at the turn limit. With a repeat check: turn 1 is the same; at turn 2 your code sees the repeated call and stops the run for review.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The last turn shows only where the run stopped. The cause is at turn 2, and that is also where the fix acts.</figcaption>
</figure>

At turn 2, your code should have noticed the repeat. The surest fix is to stop on a repeated call. For this agent, calling the same tool with the same input twice is never useful, so the loop can end the run for review. Add `tried = set()` before the loop, and this after the `stop_reason` checks:

```python
        for b in blocks:
            if b.type == "tool_use":
                call = (b.name, json.dumps(b.input, sort_keys=True))
                if call in tried:
                    return f"Needs review: {b.name} repeated at turn {turn}"
                tried.add(call)
```

With the repeat check, the same run stops at turn 2 with `Needs review: get_deliveries repeated at turn 2`. Two more changes make the failure less likely in the first place:

- **Retry inside the tool.** A timeout is often temporary, so `get_deliveries` can retry a few times itself before it reports a failure.
- **Say what to do in the error.** "Try again" invited the repeat. "The warehouse system is unavailable. Don't call get_deliveries again; say that deliveries couldn't be checked." makes a useful answer likely, but not certain.

## What do common symptoms point to?

| Symptom in the trace | What's missing | Fix in code |
| --- | --- | --- |
| The loop never ends, or ends when the reply happens to say "done" | <span style="word-break: normal">A stop condition</span> | Loop on `stop_reason`, and cap turns and cost |
| The same call with the same input, again and again | <span style="word-break: normal">Progress tracking</span> | Retry inside the tool, write errors that say what to do, stop on repeats |
| Raw file contents fill the context, and early instructions are ignored | <span style="word-break: normal">Isolation</span> | Read in a separate call or subagent that returns a short summary |
| Quality drops after many turns, and rules from the first turn are forgotten | <span style="word-break: normal">Context management</span> | [Clear old tool results](https://platform.claude.com/docs/en/build-with-claude/context-editing) or [compact](https://platform.claude.com/docs/en/build-with-claude/compaction), and keep standing rules in the system prompt |
| The next run redoes what the last one finished | <span style="word-break: normal">Memory</span> | A progress file or the [memory tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool), read at the start |
| A required step is skipped in some runs | <span style="word-break: normal">Enforcement</span> | A gate in code, or a hook |
| A risky action happens without review | <span style="word-break: normal">An approval step</span> | Approval enforced in code, and fewer tools |
| The API returns a 400 error about tool results | <span style="word-break: normal">Loop bookkeeping</span> | One `tool_result` for each `tool_use`, first in the next message |
| `max_tokens` in the middle of a tool call | <span style="word-break: normal">Room to answer</span> | Raise `max_tokens` and retry the turn, and never run the half-written call |

## What should I watch out for?

- **The last turn is rarely the cause.** "Turn limit reached" says where the run stopped. Start reading at turn 1.
- **Empty thinking blocks hide the reasoning.** On Claude Opus 5.5, thinking blocks come back with an empty `thinking` field by default. Add `thinking={"type": "adaptive", "display": "summarized"}` to the request to log a readable summary. It costs the same, because you pay for the thinking either way ([thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)).
- **A trace holds real data.** This one contains invoice numbers and amounts. Store traces like the data in them, limit who can read them, and delete them on a schedule.
- **A prompt fix can hide the symptom.** Adding "don't retry failed tools" to the prompt might stop this trace, but nothing guarantees it. Fix the code at the first wrong turn, then rerun.
- **One trace is one run.** The same prompt can take a different path next time. Rerun a fix several times before you trust it.

## When should I add tracing?

From the first version of an agent, not after the first failure: log every turn. When a run fails, read from the top, find the first wrong turn, and fix your code at that turn. Then keep the failing trace as a test: replay its tool results with scripted replies, as in the example above, and check that the run now stops where it should.
