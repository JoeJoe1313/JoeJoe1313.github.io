---
Title: Workflows vs. Agents
Date: 2026-12-07 07:00
Category: Computer Science
Tags: cs, ai, llm, agents, study-notes
Slug: workflows-vs-agents
Status: published
Series: CCDV-F Domain 1: Agents and Workflows
---

**A workflow calls a language model at steps that your code fixes in advance, while an agent lets the model choose each next step, calling tools in a loop until it decides the task is done.** Anthropic draws the same line in [Building effective agents](https://www.anthropic.com/research/building-effective-agents): workflows follow "predefined code paths", and agents "dynamically direct their own processes and tool usage".

The examples use Claude Opus 5.5 through the Claude API, with the Python SDK `anthropic` 2.17.0. The distinction is the same for any model.

## Why does the difference matter?

Every invoice your company receives has to be read, checked against its purchase order, and posted to accounting. Invoice `INV-1042` refers to purchase order `PO-77`.

The tempting design is an agent: give Claude a tool for each system, and list the three steps in the system prompt. Claude will usually follow them. But nothing stops a run from posting before it checks, and two runs on the same invoice can take different paths, so an auditor has no fixed sequence to review. The steps are the same for every invoice, so they belong in code.

A mismatch is different. If the total on `INV-1042` differs from `PO-77`, the cause could be an extra delivery, a changed price, or a duplicate invoice, and what to look up next depends on what the last lookup found. You can't write that path down in advance, so that part is a job for an agent.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-workflows-vs-agents/invoice_workflow_and_agent.svg" width="760" height="400" class="zoomable" style="display: block; margin: 0 auto" alt="Top row, the workflow: invoice INV-1042 goes to step 1, where Claude extracts the fields, then to step 2, where your code checks the total. If it matches, step 3, also your code, posts it. If it differs, the invoice goes to an agent: Claude sends tool_use requests to your read-only tools get_deliveries and get_invoices and gets tool_result replies, in a loop. On end_turn, Claude returns an explanation for a person. The loop also stops after 10 turns or on any other stop reason.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> An invoice reaches the agent only when its total differs. Even then the agent can only read, so posting happens in exactly one place: step 3.</figcaption>
</figure>

## What does the workflow look like?

Claude is called once, to turn the invoice text into fields with [structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs). Everything that decides what happens next is code. `get_purchase_order` and `post_to_accounting` stand for your own systems.

```python
import anthropic
from pydantic import BaseModel

client = anthropic.Anthropic()


class Invoice(BaseModel):
    number: str
    po_number: str
    total: float


def process(invoice_text: str) -> str:
    # Step 1: Claude reads the invoice
    prompt = f"Extract the fields from this invoice:\n\n{invoice_text}"
    response = client.messages.parse(
        model="claude-opus-5-5",
        max_tokens=16000,
        messages=[{"role": "user", "content": prompt}],
        output_format=Invoice,
    )
    invoice = response.parsed_output

    # Step 2: your code checks it against the purchase order
    order = get_purchase_order(invoice.po_number)
    if invoice.total != order["total"]:
        return investigate(invoice, order)

    # Step 3: your code posts it
    post_to_accounting(invoice)
    return "posted"
```

The check in step 2 is a *gate*: code between two steps that decides whether the next one runs. It runs on every invoice, and the same input always takes the same path.

## What does the agent look like?

An agent is a loop. When Claude wants a tool, its response has `stop_reason` set to `tool_use`. Your code runs the tool, sends back the result, and calls Claude again. This continues until Claude stops for another reason. See [Handle tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls). `get_deliveries` and `get_invoices` stand for your own read-only functions.

```python
import json

PO_INPUT = {
    "type": "object",
    "properties": {"po_number": {"type": "string"}},
    "required": ["po_number"],
}
TOOLS = [
    {
        "name": "get_deliveries",
        "description": "List the deliveries received for a purchase order.",
        "input_schema": PO_INPUT,
    },
    {
        "name": "get_invoices",
        "description": "List the invoices received for a purchase order.",
        "input_schema": PO_INPUT,
    },
]
HANDLERS = {"get_deliveries": get_deliveries, "get_invoices": get_invoices}
MAX_TURNS = 10


def run_tool(call) -> dict:
    result = {"type": "tool_result", "tool_use_id": call.id}
    try:
        result["content"] = json.dumps(HANDLERS[call.name](**call.input))
    except Exception as error:
        result["content"] = f"{type(error).__name__}: {error}"
        result["is_error"] = True
    return result


def investigate(invoice: Invoice, order: dict) -> str:
    task = (
        f"Invoice {invoice.number} totals {invoice.total}, but purchase "
        f"order {invoice.po_number} totals {order['total']}. Find out why. "
        "End with one sentence for the person who will review it."
    )
    messages = [{"role": "user", "content": task}]
    for _ in range(MAX_TURNS):
        response = client.messages.create(
            model="claude-opus-5-5",
            max_tokens=16000,
            tools=TOOLS,
            messages=messages,
        )
        blocks = response.content
        if response.stop_reason == "end_turn":
            return "".join(b.text for b in blocks if b.type == "text")
        if response.stop_reason != "tool_use":
            return f"Needs review: stopped with {response.stop_reason}"

        # Send Claude's reply back unchanged, then one result per tool call
        messages.append({"role": "assistant", "content": blocks})
        results = [run_tool(b) for b in blocks if b.type == "tool_use"]
        messages.append({"role": "user", "content": results})
    return "Needs review: turn limit reached"
```

Here Claude, not your code, decides which tool to call, how often, and when it knows enough. What your code still controls:

- **When the loop ends.** It continues only on `tool_use`. `end_turn` means Claude is done, and any other [stop reason](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons), such as `max_tokens` or `refusal`, sends the invoice to a person.
- **The history.** Claude's reply goes back unchanged, thinking blocks included. The next message has one `tool_result` for each `tool_use`, matched by `tool_use_id`, even when the tool failed.
- **What Claude can do.** Both tools only read, so the worst a bad run can produce is a wrong explanation.
- **How long it runs.** `MAX_TURNS` caps the *turns*, each one request and its response, so a loop that never finishes still stops.

If you don't need this much control, the SDK's [tool runner](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-runner) (in beta) runs the loop for you.

## Is there anything between the two?

Yes. Building effective agents describes five workflow patterns. In all of them, your code sets the overall structure, although in orchestrator-workers a model chooses the subtasks.

| Pattern | How it works | For the invoices |
| --- | --- | --- |
| <span style="white-space: nowrap">Prompt chaining</span> | Fixed steps, each working on the previous output, with gates between them | Extract, check, post, as in Figure 1 |
| <span style="white-space: nowrap">Routing</span> | A first call classifies the input and sends it to its own prompt or model | Credit notes and utility bills get their own extraction prompts |
| <span style="white-space: nowrap">Parallelization</span> | Independent calls run at once, or the same call runs several times and the results are compared | Extract the total three times, and flag the invoice if the answers disagree |
| <span style="white-space: nowrap">Orchestrator-workers</span> | A lead call splits the task at run time and hands the parts to workers | Month-end reconciliation, where the suppliers to check aren't known in advance |
| <span style="white-space: nowrap">Evaluator-optimizer</span> | One call drafts, another checks the draft against criteria, and the loop repeats until it passes | An email to the supplier about the mismatch, checked for the right figures |

## How do they compare?

One difference has published numbers behind it: cost. In [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system) (June 2025), Anthropic reported that its agents used about 4 times as many tokens as chat, and its multi-agent system about 15 times as many.

| | Workflow | Agent |
| --- | --- | --- |
| Who picks the next step | Your code | Claude |
| The steps | Known before the run | Found during the run |
| Same input, two runs | Same path | Can take different paths |
| Cost and time | A fixed number of calls | Unknown in advance, and usually much higher |
| A required step | Runs every time | Runs only if Claude chooses it, unless code enforces it |
| A wrong result | Caught at the next gate | Can carry into later turns |
| Testing | Each step on its own | The outcome, and the trace of what happened |

## What should I watch out for?

- **A step in the prompt is a request, not a guarantee.** If a step must happen every time, such as the check against `PO-77` or an audit log entry, put it in code: a gate in a workflow, or a check around the agent's tools. [Claude Code hooks]({filename}/tech-notes/2026-12-05-claude-code-hooks.md) do this for Claude Code.
- **Deciding "done" from the text breaks.** A loop that stops when the reply contains "DONE" fails when Claude words it differently, or says it in a reply that still has tool calls waiting. Loop on `stop_reason`.
- **An agent without limits can run forever.** Cap the turns, and the cost or time for long tasks. Decide what happens when a cap fires: here, the invoice goes to a person.
- **Every tool the agent has is something it might use.** Give it only what the task needs. The investigating agent can read deliveries and invoices, but it can't post or pay.
- **A dropped tool result breaks the conversation.** The API rejects a request in which a `tool_use` has no `tool_result`. Return failures with `is_error: true` and a message that says what to try next.
- **More agents don't fix a weak design.** Splitting the work across agents multiplies the tokens. It pays off when the parts are independent, as in broad research, and rarely when each step depends on the last, as on the invoice path.

## Which should I use?

Start with the simplest design that works, and add complexity only when tests show it helps. One call is often enough, for example to classify or summarize. Use a workflow when you can write the steps down. Use an agent only when all of these hold:

1. You can't write the steps down in advance.
2. The result is worth the extra tokens and time.
3. Claude can do each step well with the tools you can give it.
4. A mistake is cheap, or something catches it before it does harm.

For the invoices, that means a workflow with one agentic step. Code runs the path that never changes, and the agent investigates only the mismatches and reports to a person.
