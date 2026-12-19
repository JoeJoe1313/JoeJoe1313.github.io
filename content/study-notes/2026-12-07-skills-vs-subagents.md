---
Title: Skills vs. Subagents
Date: 2026-12-07 17:00
Category: Computer Science
Tags: cs, ai, agents, claude-code, study-notes
Slug: skills-vs-subagents
Status: published
Series: CCDV-F Domain 3: Claude Code
---

**A Claude Code skill is a set of instructions that Claude Code adds to your conversation when it's needed, while a subagent is a separate worker with its own context window, system prompt, and tools, which returns only a final report.** See [Extend Claude with skills](https://code.claude.com/docs/en/skills) and [Create custom subagents](https://code.claude.com/docs/en/sub-agents). This note describes Claude Code 2.1.337.

## Why does the difference matter?

Two tasks come up every week in the `billing/` repository from [Claude Code Permissions]({filename}/study-notes/2026-12-07-claude-code-permissions.md):

- **Preparing a release.** Run the tests, set the version in `pyproject.toml`, add a section to `CHANGELOG.md`, and show the diff. The steps never change, and you want to watch each one and correct it.
- **Answering "who calls `match_invoice()`, and does each caller handle `False`?"** Claude has to search the repository and read every caller. You want the answer, not the files.

Both are worth setting up once, but they pull in different directions. Pasting the release steps into every session gets old, so they should live in a file that Claude Code brings into the conversation. The search should leave the conversation instead: done there, it fills the context with file contents you'll never look at again, and a crowded context makes Claude more likely to lose track of your conventions.

## What does a skill look like?

A skill is a folder with a `SKILL.md` file. The team commits this one as `.claude/skills/release/SKILL.md`:

```markdown
---
description: Prepare a release of the billing package
disable-model-invocation: true
---

Prepare release $ARGUMENTS of the billing package:

1. Run `pytest -q`. If a test fails, stop and report it.
2. Set `version` in `pyproject.toml` to $ARGUMENTS.
3. Add a `## $ARGUMENTS` section at the top of `CHANGELOG.md`, with
   one line per commit since the last tag.
4. Show me the diff. Don't commit, tag, or push.
```

The folder name becomes the command. When you type `/release 1.4.0`, Claude Code fills in `$ARGUMENTS` and adds the text to your conversation as a message, where it stays for the rest of the session. Claude then does the steps in front of you, with your tools and permissions.

By default, only a skill's `description` is in context at the start, and Claude can load a skill on its own when your request matches it. `disable-model-invocation: true` turns that off: the description isn't loaded either, and only you can start the skill. A release has side effects, so the team wants it that way. In an offline test with Claude's replies scripted, Claude asked to run the skill when I wrote "Prepare release 1.4.0", and Claude Code refused with a message that begins:

```text
Skill release cannot be used with Skill tool due to
disable-model-invocation. Ask the user to run /release themselves
```

## What does a subagent look like?

A subagent is a Markdown file with frontmatter. The body becomes its system prompt. The team commits `.claude/agents/call-site-checker.md`:

```markdown
---
name: call-site-checker
description: Checks every caller of a function. Use for "who calls X?"
tools: Read, Grep, Glob
model: haiku
---

You check call sites. For the function named in your task, find every
call in the repository, read enough of each caller to see what it does
with the result, and report one line per call site: path:line, then
"ok" or the problem. End with the number of call sites and problems.
Don't edit files or suggest edits.
```

Claude delegates to it when a request matches the `description`, or when you ask for it by name. Claude writes a task message, and the subagent works in its own context window, with only the tools in `tools`, on Haiku, a smaller and cheaper model. When it finishes, its final message comes back to your conversation as the result of one tool call. **Figure 1** compares the two.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-skills-vs-subagents/where_the_work_happens.svg" width="760" height="400" class="zoomable" style="display: block; margin: 0 auto" alt="Left, the skill: one context window, your conversation, holds the system prompt and CLAUDE.md, your message /release 1.4.0, the SKILL.md body with 1.4.0 filled in, the pytest output, the edits, and the diff. Right, the subagent: your conversation holds the system prompt and CLAUDE.md, your question about match_invoice, an Agent call with a task, and a three-line report. The call opens a separate context window for call-site-checker, running on haiku with Read, Grep, and Glob, which holds the agent's system prompt, the task, and the grep and read results. Only the report returns.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> A skill adds to the context you're working in. A subagent's searches and reads stay in its own window, and only its report comes back.</figcaption>
</figure>

I checked what the subagent gets with the same offline setup. Its requests went to `claude-haiku-5-5` with only Read, Grep, and Glob. They held its system prompt, a snapshot of `git status`, and the task Claude wrote, but nothing from my conversation. The Grep output stayed in the subagent's context. My conversation got back only its three-line report, with a note of which tools it had used.

## How do they compare?

| | Skill | Subagent |
| --- | --- | --- |
| <span style="word-break: normal">Where the work happens</span> | In your conversation | In a separate context window |
| <span style="word-break: normal">What it sees</span> | Everything in your conversation | Its system prompt, the task Claude writes, `CLAUDE.md`, and `git status` |
| <span style="word-break: normal">What comes back</span> | Every step, as it happens | Only the final report |
| <span style="word-break: normal">Context cost</span> | The description on every request, then the body for the rest of the session | The description on every request, and a short report. Its own tokens still count toward your usage |
| <span style="word-break: normal">Tools and model</span> | The session's, plus any it pre-approves in `allowed-tools` | Its own `tools` and `model` |
| <span style="word-break: normal">Who starts it</span> | You with `/name`, or Claude when the description matches | Claude when the description matches, or you by asking for it |
| <span style="word-break: normal">Where it lives</span> | A folder in `.claude/skills/` | A file in `.claude/agents/` |

The two combine. `context: fork` in a skill's frontmatter runs the skill's text as the task of a new subagent, and the `skills` field of a subagent loads skills into it when it starts.

## What should I watch out for?

- **A subagent knows only what its task message says.** It doesn't see your conversation, the files Claude has read, or the skills you've invoked. If a constraint matters, such as "ignore `vendor/`", put it in the subagent's file, or ask Claude to include it when it delegates.
- **Explore and Plan don't read `CLAUDE.md`.** The built-in Explore and Plan subagents start without your `CLAUDE.md` files and without `git status`, to stay cheap. Custom subagents get `CLAUDE.md` unless they set `omitClaudeMd: true`.
- **An invoked skill stays in the context.** Its text is part of every later request in the session. After compaction, Claude Code re-attaches the first 5,000 tokens of each invoked skill, within 25,000 tokens in all. Keep `SKILL.md` under 500 lines, and move reference material to other files in the skill's folder that it points to.
- **A skill with side effects needs `disable-model-invocation: true`.** Without it, Claude can start `/release` because the code looks ready to it. The opposite setting, `user-invocable: false`, hides a skill from the `/` menu, for background knowledge only Claude should load.
- **A subagent runs in the background by default.** In an interactive session, a custom subagent Claude starts reports back in a later turn. Its permission prompts appear in your session, so it waits until you answer them.
- **A personal skill hides a project skill with the same name.** With `release` in both `~/.claude/skills/` and the project's `.claude/skills/`, `/release` runs your personal one. For subagents it's the other way around: `.claude/agents/` wins over `~/.claude/agents/`.

## Which should I use?

Use a skill for a procedure you'd otherwise paste, where you want to see and correct each step, such as `/release`. Use a subagent for work whose output you don't need to read, or that needs other tools or a cheaper model, such as the call-site search. For `billing/`, that means a user-only `/release` skill and a read-only `call-site-checker` on Haiku. Before you write either, check that you need one: a fact every session needs belongs in `CLAUDE.md` or a [rule]({filename}/tech-notes/2026-12-05-claude-code-rules.md), and a step that must happen every time belongs in a [hook]({filename}/tech-notes/2026-12-05-claude-code-hooks.md).
