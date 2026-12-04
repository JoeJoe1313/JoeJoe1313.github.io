---
Title: Claude Code Memory
Date: 2026-12-05 01:00
Category: Computer Science
Tags: cs, ai, agents, claude-code, tech-notes
Slug: claude-code-memory
Status: published
---

**Claude Code memory is a set of Markdown files that Claude Code loads into every new session, so that what Claude knows about a project carries over from one session to the next: `CLAUDE.md` files that you write, and auto memory notes that Claude writes for itself.** See [How Claude remembers your project](https://code.claude.com/docs/en/memory) in the Claude Code documentation. This note describes Claude Code 2.1.337.

## What problem does it solve?

You use Claude Code on `my-app/`, a small web API for orders, managed with [uv]({filename}/tech-notes/2026-11-16-uv.md). Every session starts with an empty *context*, the conversation that Claude can see. On Monday you tell Claude that the order tests need the database, so it has to run `docker compose up -d db` before `uv run pytest`. On Tuesday you start a new session. Claude runs the tests without the database, they fail, and you explain it again.

Memory saves you from repeating yourself. Claude Code keeps two kinds of memory, and loads both when a session starts, before your first message:

- **`CLAUDE.md` files** hold instructions that you write, such as build commands and conventions.
- **Auto memory** holds notes that Claude writes while it works, such as the corrections you give it.

## How do I give Claude instructions?

Create `CLAUDE.md` in `my-app/` and commit it, so everyone who uses Claude Code on the project gets it:

```markdown
# my-app

A small web API for orders, managed with uv.

- Run the tests with `uv run pytest`.
```

You can also type `/init` in a session, and Claude writes a first version from what it finds in the code. Claude Code looks for instruction files in several places, and loads every one it finds instead of choosing one:

- **`~/.claude/CLAUDE.md`** in your home folder, for your own preferences in all projects.
- **`CLAUDE.md` or `.claude/CLAUDE.md`** in the project, for the team. Claude Code loads the one in the folder where you start it, and the ones in every folder above it.
- **`CLAUDE.local.md`** in the project, for your own notes about this project. Add it to `.gitignore`.
- **`CLAUDE.md` in a subfolder**, such as `src/CLAUDE.md`. It loads only once Claude reads or edits a file in that subfolder.

An organization can also install a managed `CLAUDE.md` for every user of a machine. See [Choose where to put CLAUDE.md files](https://code.claude.com/docs/en/memory#choose-where-to-put-claude-md-files).

A `CLAUDE.md` can include another file with an *import*, a line such as `@docs/testing.md`. The imported file loads with the `CLAUDE.md`, so an import organizes a long file but doesn't make it cost less context. The documentation suggests keeping each `CLAUDE.md` under 200 lines. Instructions that matter only for some files can move to [Claude Code rules]({filename}/tech-notes/2026-12-05-claude-code-rules.md), which load only when Claude works on those files.

## How does auto memory work?

Auto memory is on by default. When you correct Claude, or ask it to remember something, Claude may save a note. A session in `my-app/` got this request:

```text
Remember this for future sessions: the order tests need the database running, so start it with docker compose up -d db before you run the tests.
```

Claude wrote two files to the project's auto memory folder, `~/.claude/projects/<project>/memory/`. Claude Code derives `<project>` from the path of the Git repository, so all worktrees and subfolders of `my-app/` share one folder. The first file is a *topic file*, which holds one note:

```text
---
name: order-tests-need-db
description: "my-app order tests require the database container; run `docker compose up -d db` before `uv run pytest`"
metadata:
  node_type: memory
  type: project
  originSessionId: 5d214b6b-28aa-48e0-994d-b84f1daa0553
  modified: 2026-12-04T23:04:46.135Z
---

In my-app, the order tests (`tests/test_orders.py`) need the database running. Start it with `docker compose up -d db` before running the tests (`uv run pytest`).

**Why:** The order tests hit a real database, so they fail when the `db` service isn't up. CLAUDE.md only says `uv run pytest` and leaves this step out.

**How to apply:** Before running the test suite in my-app, especially the order tests, run `docker compose up -d db` first.
```

The second is `MEMORY.md`, the *index* of the folder, with one line for each note:

```markdown
- [Order tests need the DB](order-tests-need-db.md) — run `docker compose up -d db` before `uv run pytest` in my-app
```

Claude wrote `name`, `description`, and `type`. Claude Code added the other fields, including `modified`, the time of the write in UTC, so that you and Claude can tell how old a note is. The `type` is one of four kinds:

- `user`: your role, expertise, and preferences.
- `feedback`: corrections you give, and approaches you confirm.
- `project`: ongoing work and decisions that the code and Git history don't show.
- `reference`: where to find information outside the project, such as a dashboard.

Claude decides what is worth keeping. It skips what it can find in the code or in a `CLAUDE.md`, and not every session saves something.

When the next session starts, Claude Code loads `MEMORY.md`, but not the topic files, as **Figure 1** shows. Asked, without using tools, what to do before the order tests and where it learned that, a new session answered:

```text
Start the database before running the tests. In `my-app`, run:

docker compose up -d db
uv run pytest

From your auto-memory index file, `MEMORY.md`, which was loaded at the start of this
session. [...] I only saw the one-line entry in that index; I didn't open the full note
it points to (`order-tests-need-db.md`).
```

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-05-claude-code-memory/memory_across_sessions.svg" width="760" height="440" class="zoomable" style="display: block; margin: 0 auto" alt="In session 1 you ask Claude to remember that the order tests need the database, started with docker compose up -d db. Claude saves the note in a topic file, order-tests-need-db.md, and adds one line about it to MEMORY.md. Both files are in the auto memory folder, ~/.claude/projects/&lt;project&gt;/memory/, while CLAUDE.md is in the my-app repository. When session 2 starts, Claude Code loads CLAUDE.md in full and the first 200 lines or 25 KB of MEMORY.md. The topic file is loaded only if Claude decides to read it.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Claude Code loads the index, not the notes behind it. Claude opens a topic file with its usual file tools only when it needs the details, so each line of the index has to say what its note is about.</figcaption>
</figure>

## How do I see what Claude remembers?

- **Type `/memory` in a session.** It lists your `CLAUDE.md` files and opens any of them in your editor. It also opens the auto memory folder, and turns auto memory on or off.
- **Run `/context all`** and look under **Memory files** for the files that loaded when the session started.
- **Edit the files directly.** Memory files are plain Markdown, so you can change or delete them like any other file.

To turn auto memory off for one project, add `"autoMemoryEnabled": false` to its `.claude/settings.json`. See [Enable or disable auto memory](https://code.claude.com/docs/en/memory#enable-or-disable-auto-memory).

## How do the two kinds of memory compare?

| | `CLAUDE.md` | Auto memory |
| --- | --- | --- |
| Who writes it | You, or Claude when you ask it to | Claude |
| Where it lives | In the project, usually committed to Git | In your home folder |
| Who gets it | Everyone who uses Claude Code on the project | Only you, on this machine |
| What loads at the start | The whole file | The first 200 lines or 25 KB of `MEMORY.md` |
| Use it for | Commands, conventions, and layout that every task needs | Your preferences, and corrections that the code doesn't show |

## What should I watch out for?

- **Auto memory stays on your machine.** Your teammates, your other computers, and cloud sessions don't get it. The session that saved the database note pointed this out itself, and offered to add the step to `CLAUDE.md`. Put anything the whole team needs in `CLAUDE.md`, either by asking Claude to "add this to CLAUDE.md" or by editing the file yourself.
- **Only the start of `MEMORY.md` loads.** Claude Code loads the first 200 lines or 25 KB, whichever comes first, and drops the rest. In a test with a 250-line index, Claude knew an entry on line 150 but not one on line 230, and Claude Code told it that `50 of 250 lines were cut off`. Claude Code also reminds Claude to shorten the index when it nears the limit. If you edit `MEMORY.md` yourself, keep one short line per note.
- **Memories go stale.** A note records what was true when Claude saved it. If you move the database to a different service, the note still says `docker compose up -d db`, and Claude may still follow it. Open the folder with `/memory` from time to time, and fix or delete notes that are out of date. The `modified` field shows when each one was written.
- **Nothing here is enforced.** Claude Code gives `CLAUDE.md` to Claude as a user message after the system prompt, not as part of it, and auto memory is context in the same way. Claude usually follows both, but less reliably when instructions are vague or contradict each other. For a step that must happen every time, use a [hook]({filename}/tech-notes/2026-12-05-claude-code-hooks.md).
- **`CLAUDE.local.md` exists in one worktree only.** Git ignores it, so a new [Git worktree]({filename}/tech-notes/2026-12-01-git-worktrees.md) of `my-app/` starts without it. Keep personal instructions in `~/.claude/CLAUDE.md` if they apply to all your projects, or let auto memory keep them, since every worktree of a repository shares one memory folder.
- **A `CLAUDE.md` hides `AGENTS.md`.** Many repositories keep instructions for other coding agents in `AGENTS.md`. Since version 2.1.277, Claude Code reads it, but only when there is no `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` in the folder where you start it or above. Adding a `CLAUDE.local.md` for yourself is enough to turn `AGENTS.md` off. Put the line `@AGENTS.md` at the top of your `CLAUDE.md` to import it, or set **Project instructions** to `claude-md-and-agents-md` in `/config`. See [AGENTS.md](https://code.claude.com/docs/en/memory#agents-md).

## Which should I use?

Use both, for different things. Write `CLAUDE.md` yourself, and keep it to what a new teammate would need in every session: the build and test commands, the conventions, and where things live. Leave auto memory on for what is personal or still changing, and look through it with `/memory` every few weeks. When a note turns out to matter for everyone, like the database step for `my-app/`, move it to `CLAUDE.md` and delete the note.
