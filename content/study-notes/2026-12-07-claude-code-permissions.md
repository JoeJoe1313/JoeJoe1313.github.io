---
Title: Claude Code Permissions
Date: 2026-12-07 15:00
Category: Computer Science
Tags: cs, ai, agents, claude-code, study-notes
Slug: claude-code-permissions
Status: published
Series: CCDV-F Domain 3: Claude Code
---

**Claude Code permissions are allow, ask, and deny rules that Claude Code checks before every tool call, so whether a command runs, waits for your approval, or is refused doesn't depend on what Claude decides to do.** See [Configure permissions](https://code.claude.com/docs/en/permissions) and [Choose a permission mode](https://code.claude.com/docs/en/permission-modes) in the Claude Code documentation. This note describes Claude Code 2.1.337.

## What problem do they solve?

The invoice workflow from [Workflows vs. Agents]({filename}/study-notes/2026-12-07-workflows-vs-agents.md) lives in a Python repository, `billing/`. The function `match_invoice()` in `billing/match.py` checks an invoice against its purchase order, the tests in `tests/test_match.py` run with `pytest`, and `.env` holds the key for the accounting system. The team wants the same three things in every Claude Code session there: run the tests without asking, never push, and never read `.env`.

You could write that in `CLAUDE.md`, and Claude would usually follow it. But as [Claude Code Memory]({filename}/tech-notes/2026-12-05-claude-code-memory.md) explains, `CLAUDE.md` is context, not enforcement. Permission rules are different: in the documentation's words, they "are enforced by Claude Code, not by the model". Nothing in a prompt or in `CLAUDE.md` changes them.

## How do I write rules?

Put the team's rules in `.claude/settings.json` and commit the file:

```json
{
  "permissions": {
    "allow": ["Bash(pytest *)"],
    "deny": ["Bash(git push *)", "Read(./.env)"]
  }
}
```

A rule is a tool name, with an optional *specifier* in parentheses that narrows it:

- **`Bash(pytest *)`** matches any command that starts with `pytest`. Claude Code matches the text before the `*` exactly as written, so put the `*` after the subcommand: `Bash(git push *)` covers pushes, while `Bash(git *)` covers every git command.
- **`Read(./.env)`** matches reads of `.env` in the current directory. A `Read` deny also blocks the Edit and Write tools on the same path, and shell commands that Claude Code recognizes as reading it, such as `cat .env`.
- **`Edit(path)`** covers every built-in tool that changes files.
- **A bare tool name**, such as `WebFetch`, matches every use of that tool. As a deny rule, it removes the tool, so Claude never sees it. Other tools have their own specifiers, such as `WebFetch(domain:example.com)` and `mcp__github__create_issue` for one tool of an MCP server.

You can also manage rules with `/permissions` in a session. When you answer a prompt for a shell command with "Yes, and don't ask again", Claude Code saves an allow rule for it.

## How does Claude Code decide?

Every call goes through the same three steps, shown in **Figure 1**:

1. **Collect the rules.** Claude Code reads permission rules from every settings file and from the command line, and merges the lists. For other settings, such as `model`, one file wins, in the order managed settings, command line, `.claude/settings.local.json`, `.claude/settings.json`, `~/.claude/settings.json`. Permission lists add up instead.
2. **Check deny, then ask, then allow.** The first rule that matches, in that order, decides. How specific a rule is doesn't matter, so a deny from any file beats an allow from any other.
3. **If no rule matches, the permission mode decides.**

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-claude-code-permissions/how_a_call_is_decided.svg" width="760" height="450" class="zoomable" style="display: block; margin: 0 auto" alt="On the left, five sources of rules: managed settings from your organization, the command line, .claude/settings.local.json for you in this project, .claude/settings.json for the team, and ~/.claude/settings.json for you in every project. They merge into one list: deny Bash(git push *), deny Read(./.env), allow Bash(pytest *). On the right, each tool call is checked in order. A matching deny rule means denied, for example git push origin main. A matching ask rule means Claude Code asks you, or denies the call in dontAsk mode. A matching allow rule means it runs, for example pytest -q. If no rule matches, the permission mode decides, for example for git -C . push origin main.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Where a rule comes from doesn't change the order it's checked in. A deny in any file stops a call that another file allows.</figcaption>
</figure>

I checked this offline, with Claude's replies scripted and Claude Code pointed at a local stand-in for the API. With the team's file above, an allow rule for `Bash(git push *)` in `.claude/settings.local.json`, and the same rule passed with `--allowedTools`, `git push origin main` was still denied.

The *permission mode* is the baseline for everything no rule decides. You set it with `--permission-mode`, with `permissions.defaultMode` in a settings file, or by pressing Shift+Tab in a session:

| Mode | What runs without asking | Use it for |
| --- | --- | --- |
| <code style="white-space: nowrap">default</code> | Reads in your working directories, and other actions that need no approval | Sensitive or unfamiliar work |
| <code style="white-space: nowrap">acceptEdits</code> | Also file edits, and commands such as `mkdir`, `mv`, and `cp` in your working directories | Iterating on code you review |
| <code style="white-space: nowrap">plan</code> | Reads, without editing your source files | Exploring before you change anything |
| <code style="white-space: nowrap">auto</code> | Most actions, each checked first by a classifier model | Long tasks with few prompts |
| <code style="white-space: nowrap">dontAsk</code> | Only what rules allow, and what needs no approval; everything else is denied | CI jobs and scripts |
| <code style="white-space: nowrap">bypassPermissions</code> | Everything except a few protected actions | Isolated containers and VMs |

Deny rules apply in every mode, `bypassPermissions` included. Unless a flag or settings file says otherwise, a terminal session starts in `auto` when auto mode is available to you (since version 2.1.283), and otherwise in `default`, which the CLI shows as Manual. A `claude -p` run starts in `default`, and because nobody can answer a prompt there, it denies any call that would need one.

## How do I find out why a call was denied?

In a session, `/permissions` lists every rule together with the settings file it comes from, and `/status` lists the settings sources that loaded. The message Claude gets back also tells the cases apart. In the offline run, in `dontAsk` mode, a deny rule produced:

```text
Permission to use Bash with command git push origin main has been denied.
```

`git -C . push origin main` matched no rule, so the mode denied it, with a longer message that begins:

```text
Permission to use Bash has been denied because Claude Code is running in
don't ask mode.
```

The `Read(./.env)` rule blocked the Read tool, `cat .env`, and a Write to `.env`, each with its own message, such as `File is covered by a Read deny rule in your permission settings and cannot be written.`

In a `claude -p` run with `--output-format json`, the result lists every denied call in `permission_denials`, which the [next note in this series]({filename}/study-notes/2026-12-07-claude-code-in-ci.md) uses to check a CI job.

## What should I watch out for?

- **A Bash rule matches the command text, not the program.** `Bash(git push *)` stopped `git push origin main` but not `git -C . push origin main`, which was denied only because the run was in `dontAsk` mode. In `bypassPermissions` it would run, and in `auto` only the classifier would stand in its way. To check commands with your own logic, add a `PreToolUse` [hook]({filename}/tech-notes/2026-12-05-claude-code-hooks.md), and for limits that don't depend on the text, turn on [sandboxing](https://code.claude.com/docs/en/sandboxing).
- **A `Read` deny covers Claude's file tools, not every program.** A test that opens `.env` itself still reads it when `pytest` runs, and so does any script Claude is allowed to run. Keep secrets the tests don't need out of the repository, or use sandboxing to limit what commands can read.
- **Allow rules in a committed file wait for trust.** Claude Code applies `allow` rules from `.claude/settings.json` only after someone accepts the trust dialog for that folder, so a repository you clone can't approve commands for itself. Deny and ask rules apply right away. `claude -p` never shows the dialog, so in a fresh checkout it ignores the allow rules: the offline run printed `Ignoring 1 permissions.allow entry from .claude/settings.json: this workspace has not been trusted` and denied `pytest -q`.
- **A repository can't raise its own mode.** `auto` or `bypassPermissions` as `defaultMode` in `.claude/settings.json` or `.claude/settings.local.json` doesn't take effect. An organization can turn both modes off with `permissions.disableBypassPermissionsMode` and `permissions.disableAutoMode` set to `"disable"` in managed settings.
- **A leading `/` doesn't mean the filesystem root.** `Read(/secrets/**)` means the project's `secrets/` folder when the rule is in project settings, but `~/.claude/secrets/` when it is in user settings. Write `//` for an absolute path and `~/` for your home folder. `Write(path)` rules never match anything: use `Edit(path)`.
- **"Yes, and don't ask again" stays with you.** It saves the rule to `.claude/settings.local.json` at the root of the repository, which isn't committed. If a teammate needs it too, add it to `.claude/settings.json`.

## How should I set them up?

Commit `.claude/settings.json` with allow rules for the routine commands, such as tests and linters, and deny rules for the few actions that must never happen, such as pushing and reading secrets. Keep your own extra approvals in `.claude/settings.local.json`. Treat Bash deny rules as a guard against the commands Claude usually writes, not as a security boundary: when Claude works on code or content you don't trust, turn on sandboxing as well. For unattended runs, use `dontAsk` with a short allow list, so that anything you didn't plan for is denied instead of waiting.
