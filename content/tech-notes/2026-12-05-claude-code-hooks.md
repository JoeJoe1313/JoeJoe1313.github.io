---
Title: Claude Code Hooks
Date: 2026-12-05 00:20
Category: Computer Science
Tags: cs, ai, agents, claude-code, tech-notes
Slug: claude-code-hooks
Status: published
---

**A Claude Code hook is a command that Claude Code runs at a fixed point in a session, such as just before or just after Claude uses a tool, so a step happens every time instead of only when Claude remembers it.** Hooks can format a file after each edit, block an action before it happens, or send you a notification. See [Automate actions with hooks](https://code.claude.com/docs/en/hooks-guide) and the [hooks reference](https://code.claude.com/docs/en/hooks). This note describes Claude Code 2.1.337.

## What problem do they solve?

You use Claude Code on `my-app/`, a [uv]({filename}/tech-notes/2026-11-16-uv.md) project formatted with Black. Its `CLAUDE.md` says to run Black on every Python file Claude changes, and never to edit `.env`, which holds the database password. Claude usually does both. But instructions in `CLAUDE.md` and in [Claude Code rules]({filename}/tech-notes/2026-12-05-claude-code-rules.md) only guide Claude, and nothing checks that they were followed. When Claude forgets to run Black, CI fails on formatting.

A hook takes the step out of Claude's hands. Claude Code runs the command itself, whatever Claude decides. Git has hooks too, such as the one [pre-commit]({filename}/tech-notes/2026-12-02-pre-commit-hooks.md) installs, but Git runs them around commits. Claude Code runs its hooks around Claude's actions, such as each file edit.

## How do I add one?

Hooks go in a settings file under the `hooks` key. Use `.claude/settings.json` to share hooks with everyone on the project, `.claude/settings.local.json` for your own hooks in this project, or `~/.claude/settings.json` for all your projects. This `.claude/settings.json` adds two hooks to `my-app/`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/protect-env.sh"
          }
        ]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/format.sh"
          }
        ]
      }
    ]
  }
}
```

The configuration has three levels:

- The *event* says when the hook runs. `PreToolUse` runs before Claude uses a tool, and `PostToolUse` after the tool succeeds.
- The *matcher* filters the event. For tool events it matches the tool's name, so `Edit|Write` means the Edit or the Write tool, and not Bash or Read.
- The *handler* is what runs. A `command` handler runs a shell command. `$CLAUDE_PROJECT_DIR` is the folder where the session started, here `my-app/`, so the path works whichever folder the hook runs in.

Claude Code sends each hook the details of the event as JSON on its standard input. For a tool event they include `tool_name` and `tool_input`, the arguments Claude passed to the tool. Edit and Write both put the file in `tool_input.file_path`. The first script, `.claude/hooks/protect-env.sh`, reads it with [jq](https://jqlang.org/):

```bash
#!/bin/bash
# PreToolUse: stop Claude from editing .env.
file=$(jq -r '.tool_input.file_path')
if [[ "$(basename "$file")" == ".env" ]]; then
  echo "Blocked: .env holds secrets. Ask the user to change it." >&2
  exit 2
fi
```

The second, `.claude/hooks/format.sh`, runs Black on each Python file Claude edits or writes:

```bash
#!/bin/bash
# PostToolUse: format the Python file Claude just edited or wrote.
file=$(jq -r '.tool_input.file_path')
if [[ "$file" == *.py ]]; then
  uv run --quiet black --quiet "$file"
fi
```

Make both scripts executable with `chmod +x .claude/hooks/*.sh`. You can test a hook without Claude by piping it JSON with the fields it reads:

```bash
echo '{"tool_input":{"file_path":".env"}}' | .claude/hooks/protect-env.sh
echo $?
```

```text
Blocked: .env holds secrets. Ask the user to change it.
2
```

To check what a session has loaded, type `/hooks` in Claude Code. It lists each hook and the file it comes from.

## What happens when a hook runs?

The exit code tells Claude Code what to do next:

- **0** means success, and the action goes ahead.
- **2** is a *blocking error*. On events that can block, such as `PreToolUse`, Claude Code stops the action and gives the hook's standard error to Claude as the reason.
- **Any other code** is a *non-blocking error*. The action goes ahead, and you see a notice in the transcript.

**Figure 1** shows where the two hooks run when Claude calls Edit.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-05-claude-code-hooks/edit_call_with_hooks.svg" width="760" height="562" class="zoomable" style="display: block; margin: 0 auto" alt="Claude calls Edit. PreToolUse hooks run first: protect-env.sh reads the call as JSON on stdin. If it exits 2, the edit is blocked and its stderr is the reason Claude sees. If it exits 0, the permission check runs, then the edit runs and orders.py changes on disk. PostToolUse hooks run next: format.sh runs Black on orders.py. They can't undo the edit, and exit 2 only shows stderr to Claude. Finally Claude gets the tool result.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> <code>PreToolUse</code> hooks run before the permission check, so a hook that exits 2 blocks the call in every permission mode, even one that skips permission prompts.</figcaption>
</figure>

Ask Claude to add a `cancel_order` function to `orders.py`, written with single quotes, and a `DEBUG=1` line to `.env`. Claude's Edit on `.env` comes back as an error, and this is the tool result Claude reads:

```text
PreToolUse:Edit hook error: ["$CLAUDE_PROJECT_DIR"/.claude/hooks/protect-env.sh]: Blocked: .env holds secrets. Ask the user to change it.
```

The Edit on `orders.py` went through with single quotes, as asked. Then `format.sh` ran Black, so the file on disk reads:

```python
def get_order(order_id: int) -> dict:
    return {"id": order_id, "status": "paid"}


def cancel_order(order_id):
    return {"id": order_id, "status": "cancelled"}
```

For finer control, a hook can exit 0 and print a JSON object instead. A `PreToolUse` hook can then allow a call without a permission prompt, deny it, or ask you to confirm. See [JSON output](https://code.claude.com/docs/en/hooks#json-output). Besides `command`, a handler can also send the event to a URL, call an MCP tool, or ask a Claude model to decide.

## Which events can I use?

The documentation lists 34 events as of December 2026. These are the ones you're most likely to need:

- **`SessionStart`** runs when a session starts or resumes. Plain text that the hook prints is added for Claude, such as a list of open issues.
- **`UserPromptSubmit`** runs when you send a prompt, before Claude sees it. It can reject a prompt that contains a password.
- **`PreToolUse`** runs before each tool call. It can protect `.env` or refuse `rm -rf`.
- **`PostToolUse`** runs after a tool call succeeds, for example to format or lint the edited file.
- **`Notification`** runs when Claude Code needs your attention, such as for a permission prompt. It can send a desktop notification.
- **`Stop`** runs when Claude finishes its reply. It can run the tests and send Claude back to work if they fail.

Exit code 2 means something different on each event. It rejects the prompt on `UserPromptSubmit`, blocks the call on `PreToolUse`, and keeps Claude working on `Stop`. On `PostToolUse` it shows the hook's standard error to Claude, and on `SessionStart` and `Notification` it blocks nothing.

The full list, with each event's input and output, is in the [hooks reference](https://code.claude.com/docs/en/hooks#hook-events).

## What should I watch out for?

- **A hook on `Edit|Write` doesn't see shell commands.** With the Bash tool allowed, Claude added `DEBUG=1` to `.env` with `echo "DEBUG=1" >> .env`, and `protect-env.sh` never ran. A hook matches tool names, not files. For a file that must not change, also add [permission deny rules](https://code.claude.com/docs/en/permissions), and limit what commands can write with [sandboxing](https://code.claude.com/docs/en/sandboxing).
- **Only exit code 2 blocks.** If the script exits 1 or crashes, Claude Code counts it as a non-blocking error and the edit goes ahead. A missing `jq` is quieter still: `protect-env.sh` prints `jq: command not found`, gets no file name, and exits 0, so it allows every edit. Start each script with `set -euo pipefail`, so a failed command ends it with an error, and set `"onFailure": "block"` on the handler, so that error blocks the call. Test each script by piping JSON into it, as above.
- **Claude doesn't see what a hook says when it exits 0.** If Black can't parse `orders.py`, it exits 123, which is a non-blocking error: you see a notice, but Claude doesn't. To pass the error on to Claude, end the Black line in `format.sh` with `|| exit 2`. From a `PostToolUse` hook, exit 2 shows the standard error to Claude, although the edit has already happened.
- **Matchers are case-sensitive.** `edit|write` matches no tool, so the hook never runs, and you get no error. A matcher that contains characters other than letters, digits, `_`, `-`, spaces, `,`, and `|` is a regular expression that can match anywhere in the name: `Edit.*` matches `NotebookEdit` too. Run `/hooks` to check what's configured.
- **Hooks run with your permissions, and `claude -p` runs a repository's hooks without asking.** In an interactive session, Claude Code holds hooks back until you trust the folder. A non-interactive `claude -p` run treats the folder as trusted, so the hooks in a cloned repository's `.claude/settings.json` run. Read those settings first, or add `--settings '{"disableAllHooks": true}'` to the run. See [security considerations](https://code.claude.com/docs/en/hooks#security-considerations).

## When are hooks worth it?

- **Steps that must follow every change.** Formatting and linting after each edit, so the code is clean before you or CI look at it.
- **Hard limits that a script can check.** Protected files and forbidden commands, together with permission rules.
- **Things outside the conversation.** Desktop notifications, logs, or context added when a session starts.

Hooks are for what a command can decide on its own. Guidance that needs judgment, such as how to name tests, belongs in `CLAUDE.md` or a rule. Start with a `PostToolUse` formatter: if it fails, the worst outcome is an unformatted file. Then add `PreToolUse` blocks for the few actions that must never happen, and test each script by piping JSON into it before you rely on it.
