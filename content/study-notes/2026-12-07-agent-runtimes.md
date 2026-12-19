---
Title: Agent Runtimes
Date: 2026-12-07 08:00
Category: Computer Science
Tags: cs, ai, llm, agents, study-notes
Slug: agent-runtimes
Status: published
Series: CCDV-F Domain 1: Agents and Workflows
---

**An agent runtime is what runs an agent's loop and executes its tools: for Claude, that is either your own loop on the Messages API, Claude Code's loop through the Claude Agent SDK, or Anthropic's hosted loop in Claude Managed Agents.** See the [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview) and the [Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview).

This note describes `claude-agent-sdk` 0.2.190, which includes Claude Code 2.1.337, and Managed Agents as of December 2026, when it is in beta.

## What problem does the choice solve?

In [Workflows vs. Agents]({filename}/study-notes/2026-12-07-workflows-vs-agents.md), the agent that investigates a mismatched invoice is a short loop on the Messages API with two read-only tools. At that size, writing the loop yourself is easy.

At month end, the finance team wants more: check every invoice in `invoices/2026-11/` against `orders.csv`, add up the line items with Python, and write `report.md`. Now the agent has to read files, run commands, and write a file, and the run can take an hour with nobody watching. The loop barely changes. What grows is everything around it: file and shell tools, rules for what the agent may touch, limits, and a place to run. The three runtimes differ in how much of that they give you, and in where it runs.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-agent-runtimes/where_the_loop_runs.svg" width="760" height="440" class="zoomable" style="display: block; margin: 0 auto" alt="Three rows, split into your infrastructure on the left and Anthropic on the right. Messages API: your loop and your tools run on your side, and the loop calls Claude. Agent SDK: Claude Code's loop and hooks and its built-in tools for files, shell, and web run on your side, and the loop calls Claude. Managed Agents: your app only sends and reads events; the loop and Claude run at Anthropic, and the tools run in a cloud sandbox there or, optionally, in a self-hosted sandbox on your side.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Green marks where the loop runs, and amber where the tools run. Only Managed Agents moves the loop off your machines, and a self-hosted sandbox brings the tools back.</figcaption>
</figure>

## What does each runtime give you?

### Messages API: your own loop

You call Claude, run the tools it asks for, and send the results back, as in the previous note. Nothing runs on your side unless you write it. In exchange, you control every request. The Python SDK's [tool runner](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-runner) (in beta) can drive the loop for you.

### Agent SDK: Claude Code as a library

The Agent SDK runs Claude Code's loop, tools, and context management inside your process. Install it with `pip install claude-agent-sdk`. The package includes the Claude Code binary, and it authenticates with an API key. The month-end job:

```python
import asyncio

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

options = ClaudeAgentOptions(
    model="claude-opus-5-5",
    cwd="invoices/2026-11",
    allowed_tools=["Read", "Glob", "Grep", "Write", "Bash(python3 *)"],
    disallowed_tools=["WebFetch", "WebSearch"],
    permission_mode="dontAsk",
    setting_sources=[],
    max_turns=50,
    max_budget_usd=5.0,
)
prompt = "Check each invoice here against orders.csv and write report.md."


async def main() -> None:
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, ResultMessage):
            print(message.subtype, message.num_turns, message.total_cost_usd)


asyncio.run(main())
```

- `allowed_tools` approves calls without asking. `Bash(python3 *)` approves any command that starts with `python3 `.
- `disallowed_tools` removes the web tools, so Claude never sees them.
- `permission_mode="dontAsk"` turns every call that would need approval into a denial, so the run never waits for a person. [Agent SDK permissions](https://code.claude.com/docs/en/agent-sdk/permissions) explains the order in which these settings are checked.
- `setting_sources=[]` keeps the run from loading settings files, `CLAUDE.md`, and hooks from the machine it runs on.
- `max_turns` and `max_budget_usd` stop the run. The final `ResultMessage` says how it ended (`success`, `error_max_turns`, `error_max_budget_usd`, and others), how many turns it took, and its estimated cost.

The same job runs from a script or CI with the `claude` command:

```bash
claude -p "Check each invoice here against orders.csv and write report.md." \
  --model claude-opus-5-5 \
  --allowedTools "Read,Glob,Grep,Write,Bash(python3 *)" \
  --disallowedTools "WebFetch,WebSearch" \
  --permission-mode dontAsk \
  --max-budget-usd 5 \
  --output-format json
```

With `--output-format json`, it prints the final text, the session ID, and the estimated cost. See [Run Claude Code programmatically](https://code.claude.com/docs/en/headless).

### Managed Agents: Anthropic runs the loop

You create an *agent* once, with its model, system prompt, and tools, and an *environment*, which is either a cloud sandbox that Anthropic runs or a [self-hosted sandbox](https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes) on your infrastructure. Each run is a *session*. You send it a message as an *event*, and Claude's messages, tool calls, and status changes stream back as events. The sandbox has bash, file tools, and web search and fetch, and you can add MCP servers.

For the month-end job, you upload the invoices and `orders.csv`, which the agent reads under `/mnt/session/uploads/`. The agent writes `report.md` to `/mnt/session/outputs/`, where you download it with the Files API ([files](https://platform.claude.com/docs/en/managed-agents/files)). The session keeps its files and history on Anthropic's side, and [scheduled deployments](https://platform.claude.com/docs/en/managed-agents/scheduled-deployments) can start it on a cron schedule. The [quickstart](https://platform.claude.com/docs/en/managed-agents/quickstart) walks through the calls.

## How do they compare?

| | Messages API | Agent SDK | Managed Agents |
| --- | --- | --- | --- |
| <span style="word-break: normal">Who runs the loop</span> | Your code | Claude Code, in your process | Anthropic |
| <span style="word-break: normal">Where your tools run</span> | Where your code runs them | On your machine | In Anthropic's sandbox, or a self-hosted one |
| <span style="word-break: normal">Tools included</span> | Only server tools, such as web search | Files, shell, search, web | Bash, files, web search and fetch |
| <span style="word-break: normal">Controls</span> | Whatever you write | Allow and deny rules, permission modes, hooks, turn and cost limits | [Permission policies](https://platform.claude.com/docs/en/managed-agents/permission-policies) per tool, session budgets |
| <span style="word-break: normal">State between runs</span> | Whatever you store | Sessions saved on the machine, which you can resume | Stored by Anthropic until you delete it |
| <span style="word-break: normal">What you run</span> | All of it | The machine and the process | Only the app that sends events |
| <span style="word-break: normal">Price</span> | Tokens | Tokens | Tokens, plus $0.08 per session-hour while running |

The runtime price is from [Claude Managed Agents pricing](https://platform.claude.com/docs/en/about-claude/pricing) as of December 2026. Time a session spends idle, waiting for you, isn't billed.

## What should I watch out for?

- **`allowed_tools` approves but doesn't restrict.** Tools you don't list are still offered, and calls that need no approval, such as reading a file inside the working folder, run anyway. Remove a tool with `disallowed_tools`, and use `dontAsk` so that anything else needing approval is denied.
- **A narrow-looking rule can be broad.** `Bash(python3 *)` lets Claude run any Python, and Python can delete files or open network connections. When a call is denied, Claude is told it may try other tools. Run such an agent in a container, or as a user that can only touch the invoice folder.
- **The cost limits are estimates.** `max_budget_usd` and `total_cost_usd` are estimated on your side and can differ from the bill. Managed Agents enforces its budget between model requests, so a session can end slightly over it.
- **Managed Agents runs its built-in tools without asking.** The agent toolset defaults to the `always_allow` permission policy, while MCP toolsets default to `always_ask`. Turn off the built-in tools a job doesn't need, such as web search for the month-end check, and keep `always_ask` on anything that reaches your own systems.
- **Managed Agents keeps your data.** Sessions store transcripts until you delete them, and the service isn't eligible for Zero Data Retention or HIPAA coverage (see the [overview](https://platform.claude.com/docs/en/managed-agents/overview)). Check this before you upload invoices.

## Which should I use?

- **Messages API**, when the agent has a few tools of your own and you want every request under your control, like the invoice investigator.
- **Agent SDK**, when the agent needs files and a shell on machines you run, like the month-end check on the finance team's server.
- **Managed Agents**, when nobody wants to run a host for it, the run is long or scheduled, and the data may be stored with Anthropic.

For the month-end job, start with the Agent SDK in a container next to the invoices. Move to Managed Agents if the team would rather not run that container and can upload the files.
