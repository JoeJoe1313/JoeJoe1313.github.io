---
Title: Claude Code in CI
Date: 2026-12-07 16:00
Category: Computer Science
Tags: cs, ai, agents, claude-code, study-notes
Slug: claude-code-in-ci
Status: published
Series: CCDV-F Domain 3: Claude Code
---

**`claude -p` runs Claude Code without its interactive interface: it takes a prompt, works until the task is done or a limit stops it, prints the result, and exits, so a CI job can run it like any other command.** See [Run Claude Code programmatically](https://code.claude.com/docs/en/headless) and the [CLI reference](https://code.claude.com/docs/en/cli-reference). This note describes Claude Code 2.1.337.

## What problem does it solve?

The `billing/` repository from [Claude Code Permissions]({filename}/study-notes/2026-12-07-claude-code-permissions.md) has a nightly test run. When a test fails, the team wants Claude Code to try a fix before anyone is at work, so that a person only has to review it in the morning. [Agent Runtimes]({filename}/study-notes/2026-12-07-agent-runtimes.md) showed `claude -p` in a few lines. On a CI runner, four things matter that don't at your terminal:

- **Nobody answers prompts.** A call that needs approval must be decided in advance.
- **The job needs few powers.** Editing `billing/` and running `pytest` is enough.
- **The job reads the outcome as data.** A script decides whether the job passes, so the result can't be prose.
- **The repository is input.** A pull request can change `.claude/settings.json` and `.mcp.json`, and a plain `claude -p` runs the hooks and MCP servers it finds there, without asking.

## What does the job run?

One command, run from the root of the checkout:

```bash
PROMPT="Run the tests with pytest. If a test fails, fix the code in
billing/ so that it passes. Don't change the tests."

claude --bare -p "$PROMPT" \
  --model claude-opus-5-5 \
  --permission-mode dontAsk \
  --allowedTools "Edit(./billing/**)" "Bash(pytest *)" \
  --max-turns 20 \
  --max-budget-usd 2 \
  --output-format json \
  --json-schema "$(cat ci/report-schema.json)" \
  > result.json
```

Each flag closes one gap:

- **`--bare`** skips everything Claude Code would otherwise discover on its own: hooks, skills, subagents, MCP servers from `.mcp.json`, auto memory, and `CLAUDE.md`. Settings files and their permission rules still apply. It also never reads an OAuth login, so set `ANTHROPIC_API_KEY` as a CI secret. In an offline test, a `SessionStart` hook in the repository's `.claude/settings.json` ran in a plain `claude -p` run and didn't run with `--bare`.
- **`--permission-mode dontAsk`** turns every call that would need approval into a denial, so the run never waits.
- **`--allowedTools`** lists what the job may do beyond reading files in the checkout and running read-only commands, which need no approval: edit files under `billing/`, and run commands that start with `pytest`. The allow rules in the repository's `.claude/settings.json` don't count here, because a fresh checkout has never been trusted.
- **`--max-turns`** and **`--max-budget-usd`** stop a run that gets nowhere. The budget is Claude Code's own estimate, not your bill.
- **`--output-format json`** prints one JSON object when the run ends, and **`--json-schema`** adds a `structured_output` field that matches your schema.

`ci/report-schema.json` asks for three fields:

```json
{
  "type": "object",
  "properties": {
    "tests_pass": {"type": "boolean"},
    "files_changed": {"type": "array", "items": {"type": "string"}},
    "summary": {"type": "string"}
  },
  "required": ["tests_pass", "files_changed", "summary"]
}
```

Claude Code turns the schema into a tool, `StructuredOutput`, that takes your schema as its input. Claude calls it to finish, and what Claude passes becomes `structured_output`. **Figure 1** shows what reaches the run, and what comes out of it.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-claude-code-in-ci/what_reaches_the_run.svg" width="760" height="420" class="zoomable" style="display: block; margin: 0 auto" alt="Left, what the repository supplies: deny and ask rules are loaded, and so is the env block; allow rules are ignored because the folder isn't trusted; hooks, .mcp.json servers, and CLAUDE.md, skills, and subagents are skipped by --bare. Right, the command line supplies the prompt, --permission-mode dontAsk, --allowedTools for Edit(./billing/**) and Bash(pytest *), the turn and budget limits, and --json-schema. Both feed the claude --bare -p run in the middle, which writes result.json. check_run.py reads result.json and passes or fails the job.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The powers the run gets come from the command line, which the job controls. From the repository, only restricting rules and the <code>env</code> block get through.</figcaption>
</figure>

## How do I read the result?

A second step reads `result.json` and fails the job when the run did:

```python
import json
import os
import sys

with open("result.json") as f:
    result = json.load(f)

print(result["subtype"], "after", result["num_turns"], "turns")
for denial in result["permission_denials"]:
    args = denial["tool_input"]
    target = args.get("command") or os.path.relpath(args["file_path"])
    print("denied:", denial["tool_name"], target)

report = result.get("structured_output")
if result["is_error"] or report is None or not report["tests_pass"]:
    sys.exit(1)
print(report["summary"])
```

I ran both steps offline against Claude Code 2.1.337, with a local stand-in for the API. Claude's replies are scripted, so the run is repeatable, but the tools ran for real: `pytest` failed, then passed after the edit. The check printed:

```text
success after 7 turns
denied: Edit tests/test_match.py
match_invoice now allows a difference under 0.01, so INV-1042 matches PO-77.
```

In the scripted run, Claude first tried to change the failing test instead of the code. The prompt said not to, but what stopped it was the allow list: an edit outside `billing/` needs approval, and `dontAsk` denied it. Claude then fixed `billing/match.py`. The fields worth knowing:

| Field | What it tells you |
| --- | --- |
| <code style="white-space: nowrap">subtype</code> | `success`, or why the run stopped, such as `error_max_turns` |
| <code style="white-space: nowrap">is_error</code> | Whether the run failed |
| <code style="white-space: nowrap">permission_denials</code> | Every denied call, with its tool and input |
| <code style="white-space: nowrap">structured_output</code> | The answer in your schema, missing when Claude gave none |
| <code style="white-space: nowrap">result</code> | Claude's final text |
| <code style="white-space: nowrap">total_cost_usd</code> | The estimated cost of the run |

With `--max-turns 2`, the same run stopped with `error_max_turns` and `is_error` set to `true`, `claude` exited with status 1, and the check failed. To watch a run as it happens, use `--output-format stream-json --verbose`, which prints every message as a JSON line, as in [Agent Traces]({filename}/study-notes/2026-12-07-agent-traces.md).

## What should I watch out for?

- **Without `--bare`, the repository runs code on your runner.** Hooks in `.claude/settings.json` run, and servers in `.mcp.json` connect, in `claude -p` without a trust dialog. A pull request from a fork can add both. Use `--bare` for any job that runs on code you didn't write.
- **`--bare` still applies the repository's `env` block.** In the offline test, a variable set in `.claude/settings.json` reached the commands Claude ran, with `--bare`. For a pull request from a fork, add `--setting-sources user`, so that Claude Code reads no settings from the checkout at all, and pass any deny rules the job needs with `--disallowedTools`.
- **`--bare` also leaves out `CLAUDE.md`.** The job doesn't see the team's instructions, such as how to run the tests. Put what the job needs in the prompt, or pass it with `--append-system-prompt`.
- **A broad Bash rule lets Claude run anything.** A bare `Bash` allow approves every command. Even `Bash(pytest *)` runs the repository's own Python code, so on a pull request from a fork, `pytest` runs whatever the fork wrote. Run such jobs without secrets they don't need.
- **`bypassPermissions` doesn't belong on a shared runner.** It approves everything except a few protected actions. Use it only in a throwaway container or VM.
- **A missing `structured_output` isn't an error.** When a scripted run ended without a call to the schema tool, Claude Code asked Claude once more, then reported `success` with no `structured_output` field. Check that the field exists before you use it, as the script does.
- **Bare mode has fewer tools.** The offline run offered only Bash, Read, Edit, and the schema tool, and naming Write in `--allowedTools` or `--tools` didn't add it. Edit still created a new file when the scripted Claude asked it to, and an `Edit(...)` rule covers that, so write your rules for Edit, not Write.

## When is it worth it?

When the task ends in something a script can check: the tests pass, the linter is clean, or a report matches a schema. Start every job with `--bare`, `dontAsk`, a short `--allowedTools` list, turn and budget limits, and JSON output, and fail the job on `is_error`, a missing report, or a denial you didn't expect. Let the job open a branch or pull request for a person to review instead of pushing. On GitHub, the [Claude Code GitHub Action](https://code.claude.com/docs/en/github-actions) takes the same flags in its `claude_args` input.
