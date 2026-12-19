---
Title: LLM Failure Modes
Date: 2026-12-07 20:00
Category: Computer Science
Tags: cs, ai, llm, testing, study-notes
Slug: llm-failure-modes
Status: published
Series: CCDV-F Domain 4: Eval, Testing, and Debugging
---

**A failure mode is a recognizable way an LLM's output goes wrong, such as hallucination, refusal, or under-acting, and naming the mode tells you which fix to try first.** See Anthropic's guides to [reducing hallucinations](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations), [increasing output consistency](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/increase-consistency), and [stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons).

The examples continue the support desk from [Code Graders vs. Model Graders]({filename}/study-notes/2026-12-07-code-graders-vs-model-graders.md), where Claude Opus 5.5 writes replies to tickets and streams them into the chat. API behavior is as of December 2026.

## Why not start with the prompt?

Complaints about the reply bot arrive: a reply that stops mid-sentence, a reply that says order 7744 was delivered when it wasn't, a reply that promises a 60-day return window. The reflex is to edit the prompt. But a reply cut off by `max_tokens` was never finished, and no instruction finishes it. A reply written without the returns policy can't follow the policy. A prompt edit for those changes every other reply and fixes nothing.

So first find the layer that failed, and only then name the failure mode. Two questions settle the layer:

1. **Did the API return the whole output?** The status is 200 and `stop_reason` is `end_turn`. If not, the fault is in the integration.
2. **Did Claude have what it needed?** The instructions, the policy, and the right documents were in the request. If not, the fault is in the context.

Only if both answers are yes did the output itself go wrong.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-llm-failure-modes/which_layer_failed.svg" width="760" height="400" class="zoomable" style="display: block; margin: 0 auto" alt="A logged reply goes to question 1: did the API return the whole output, with status 200 and stop_reason end_turn? If not, it's integration: an error status is handled by its type, max_tokens means the budget, refusal means reading stop_details, and no stop reason means the stream broke before it finished. If yes, question 2: did Claude have what it needed, such as the instructions, the returns policy, and the right documents? If not, it's context: fix retrieval or what goes into the request, not the prompt's wording. If yes, it's the output itself: name the failure mode, such as hallucination, under-acting, context loss, format drift, or inconsistency, then fix the prompt, then add examples, then change the model, and rerun the eval after each step.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The questions run in order because each layer feeds the next: a reply cut off by its budget, or written without the policy, looks like a model failure but can't be fixed by a prompt.</figcaption>
</figure>

## How do I find the layer that failed?

Ask the two questions of the logs. For each reply, the desk logs what [Agent Traces]({filename}/study-notes/2026-12-07-agent-traces.md) describes, including the status, `stop_reason`, `stop_details`, the IDs of the documents put in the request (`context`), and the names of the tools Claude called (`tool_calls`). `triage` checks them in order:

```python
POLICY_ID = "returns-policy-v3"


def triage(record: dict) -> str:
    # Did the API return the whole output?
    if record["status"] != 200:
        return f"request: HTTP {record['status']}"
    stop = record["stop_reason"]
    if stop == "max_tokens":
        return "budget: raise max_tokens or lower effort"
    if stop == "refusal":
        return f"refusal: {record['stop_details']['category']}"
    if stop != "end_turn":
        return f"integration: stop_reason {stop}"
    # Did Claude have what it needed?
    if POLICY_ID not in record["context"]:
        return "context: the policy wasn't in the request"
    # Then the output itself went wrong
    if "lookup_order" not in record["tool_calls"]:
        return "model: under-acting, no order lookup"
    return "model: read the reply"


for record in records:
    print(f"{record['ticket']}  {triage(record)}")
```

On six complaints, with records made up for this note:

```text
TKT-2049  integration: stop_reason None
TKT-2051  budget: raise max_tokens or lower effort
TKT-2056  refusal: reasoning_extraction
TKT-2063  context: the policy wasn't in the request
TKT-2072  model: under-acting, no order lookup
TKT-2075  model: read the reply
```

Only the last two are about the model's output:

- **`TKT-2049`**: the stream broke before the event that carries the stop reason. [Streaming Responses]({filename}/study-notes/2026-12-07-streaming-responses.md) shows how to detect and resume it.
- **`TKT-2051`**: the reply hit `max_tokens`. On Claude Opus 5.5, `max_tokens` is "a hard limit on total output (thinking plus response text)", per the [effort docs](https://platform.claude.com/docs/en/build-with-claude/effort). Raise it, or lower the effort.
- **`TKT-2056`**: a prompt change had asked for a `<thinking>` section in the reply. The [refusals docs](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback#keep-reasoning-in-thinking-blocks) list that as a cause of `reasoning_extraction` refusals, and say to "change the prompt rather than retry the request".
- **`TKT-2063`**: retrieval returned the shipping FAQ instead of the returns policy. The fix is in retrieval.
- **`TKT-2072`**: Claude said order 7744 was delivered without calling `lookup_order`.
- **`TKT-2075`**: everything around the model worked. The reply promised a 60-day window, which the `policy_days_only` check from Code Graders vs. Model Graders catches.

## Which failure mode is it?

Once the API call and the context check out, match the output to a mode. Six are worth knowing:

| Mode | What the log shows | First fix |
| --- | --- | --- |
| <span style="word-break: normal">Hallucination</span> | A fact, date, or promise that is in neither the request nor a tool result | Let Claude say it doesn't know, tell it to use only the policy, and ask for quotes |
| <span style="word-break: normal">Refusal</span> | `stop_reason` is `refusal`, with status 200, and `stop_details` names a category | If the category says the prompt asked for reasoning, change the prompt; otherwise, retry on another model |
| <span style="word-break: normal">Under-acting</span> | No tool call where one was needed, or a suggestion where an action was asked for | Say when to use the tool, raise the effort, or enforce the step in code |
| <span style="word-break: normal">Context loss</span> | A rule from early in a long conversation is ignored later | Keep standing rules in the system prompt, and clear old tool results or compact |
| <span style="word-break: normal">Format drift</span> | Output that doesn't parse, or prose around the JSON | Use structured outputs, and check `stop_reason` before parsing |
| <span style="word-break: normal">Inconsistency</span> | The same input gets different answers on different runs | Clearer rules and examples for the borderline cases, measured over several runs |

The fixes come from Anthropic's docs:

- **Hallucination.** The guide's first technique is to "explicitly give Claude permission to admit uncertainty". It also suggests restricting Claude to the provided documents and having it support each claim with a quote.
- **Refusal.** A refused request "usually" succeeds on another Claude model, and "re-sending a refused request to the same model usually earns another refusal" ([refusals and fallback](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback)).
- **Under-acting.** The [prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) says current models "benefit from explicit direction to use specific tools", and the effort docs say "lower effort also means fewer and terser tool calls". Claude Opus 5.5 defaults to `medium` effort. When a step must always happen, [Workflows vs. Agents]({filename}/study-notes/2026-12-07-workflows-vs-agents.md) shows how to put it in code.
- **Context loss.** Anthropic's [context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) post calls it *context rot*: "as the number of tokens in the context window increases, the model's ability to accurately recall information from that context decreases". Agent Traces covers clearing old tool results and compaction.
- **Format drift.** [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) "guarantee schema compliance in most cases". The exceptions are a refusal, a reply cut off by `max_tokens`, and the capitalization of enum values.
- **Inconsistency.** The consistency guide's techniques include precise output formats and examples, which it calls "more effective than abstract instructions".

## How do I know a fix worked?

Change one thing, then rerun the failing ticket several times, because one good run proves little when outputs vary. Then rerun the whole eval, since a prompt change can move a failure to other tickets, and add the ticket as a case, so the [eval gate]({filename}/study-notes/2026-12-07-versioning-prompts-and-models.md) catches it if it comes back.

For a behavior that must hold every time, count runs that all pass. If each run passes with probability $p$, independently, then over $k$ runs:

$$
\text{pass@}k = 1 - (1 - p)^k, \qquad \text{pass}^k = p^k
$$

$\text{pass@}k$ is the chance that at least one run passes, and $\text{pass}^k$ the chance that all of them do. [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) gives the example of a 75% per-run rate: all three of three runs pass with probability $(0.75)^3 \approx 42\%$, while at least one passes with probability $1 - 0.25^3 \approx 98\%$. A customer sees every run, so for the reply bot, $\text{pass}^k$ is the one that counts.

## What should I watch out for?

- **One failure can hide another.** `TKT-2072` looks like a hallucination, because the delivery date was wrong. The first wrong step was skipping `lookup_order`. Fix the earliest wrong step, as Agent Traces describes.
- **A refusal doesn't show up as an error.** It's a normal response with status 200, so "monitoring built on error rates or 5xx responses never sees it", as the refusals docs put it. Count stop reasons, not only errors.
- **A louder prompt can overshoot.** The prompting guide warns that prompts written to stop older models from undertriggering might make Claude Opus 4.5 and 4.6 overtrigger, and suggests "Use this tool when..." instead of "CRITICAL: You MUST use this tool when...".
- **You can't turn the randomness off.** API version `2026-10-21`, which `anthropic` 2.18.0 sends, removes `temperature`, `top_p`, and `top_k`: "a request that sends any of them returns a 400 error on every model" ([API versions](https://platform.claude.com/docs/en/api/versioning)). Measure variation over several runs instead of trying to pin it.
- **Changing the model first hides the cause.** A new model can make a symptom disappear without showing why, and it changes every other reply too. Fix the prompt, then add examples, and change the model last.

## What should I check first?

The layers, in order: the API call, then the context, then the output. A stop reason or a missing document needs a code fix, and a prompt edit would only hide it. When both layers check out, name the failure mode, apply its first fix, and judge the fix over several runs and the whole eval, not over the one ticket that failed.
