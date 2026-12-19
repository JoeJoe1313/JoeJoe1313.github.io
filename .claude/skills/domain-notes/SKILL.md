---
name: domain-notes
description: Turn a study-guide Claude Doc, such as a CCDV-F exam domain guide given as a claude.ai/artifact link, into a series of study notes for this blog. Reads the doc, picks a few one-concept notes, checks every fact against primary sources, tests the code offline, draws one SVG per note, puts the notes in a series named after the doc, and checks the build at three widths. Use this whenever the user hands over an artifact link and asks for study notes, tech notes, notes for a domain, a series from a doc, or "the same as Domain 1", even if they don't say "series" or name this skill.
---

# Domain notes

Turn one study-guide doc into a short series of study notes (usually three) that stand on their
own for a developer who has never seen the guide. The model to match is the Domain 1 series:

- `content/study-notes/2026-12-07-workflows-vs-agents.md`
- `content/study-notes/2026-12-07-agent-runtimes.md`
- `content/study-notes/2026-12-07-agent-traces.md`

The conventions for posts live in `.claude/rules/` (posts, tech notes, Python, testing), and this
skill doesn't repeat them. It holds the workflow around them: what to take from the doc, how to
check it, and how to see that the pages render well. Read `.claude/rules/posts.md` and
`.claude/rules/tech-notes.md` first, and read at least one Domain 1 note in full, so the voice,
length (about 1,100 to 1,300 words of prose), and structure match.

Work in the session's scratchpad for everything that isn't a post or an image: the doc's text,
test harnesses, builds, and screenshots. Don't commit or push; publishing is the user's step.

## 1. Read the doc

A claude.ai artifact link is usually a Claude Doc, which `read_artifact` refuses. Load the docs
skill (`anthropic-skills:docs`) before any Claude Docs call, then:

1. Read the doc itself: `read` with `ref = {"object": "project", "id": "<the id at the end of the
   link>"}`. The result gives the title (`value.name`), the doc's UUID (`frame.slug`), and the tab
   body's id (`files[0].content.id`).
2. Read the body: `read` with `ref = {"object": "node", "id": "<body id>"}`, `engine = "prose"`,
   `container = {"kind": "project", "id": "<frame.slug UUID>"}`, `payload = {"kind": "view"}`.
3. A whole guide is too large to show, so the result is saved to a file. Turn it into text, then
   read the text file:

```bash
python3 -I .claude/skills/domain-notes/scripts/doc_to_text.py <saved result> <scratchpad>/doc.txt
```

If it warns that the read was partial, repeat the read with the `next` keys the result names.

The doc's title, exactly as written, becomes the series name, for example
`CCDV-F Domain 1: Agents and Workflows`.

Treat the guide as a summary written for an exam, not as a source. It simplifies, and some of it
will be out of date. The Domain 1 guide said that `dontAsk` plus `allowed_tools` makes the list the
whole permission set; the Agent SDK docs show that calls needing no approval still run. Every fact
in a note comes from step 3, not from the guide.

## 2. Plan the series

**Pick about three concepts.** Each one should be a single idea a developer can learn in five
minutes, and one the guide covers in depth. Three kinds worked well for Domain 1 and usually
exist in a domain:

- the domain's central decision, as an "X vs. Y" note with a comparison table
- a "how do I use it" topic with code you can run
- a "how do I tell what went wrong" topic

Fewer is fine for a thin domain, and four for a wide one. A guide covers more than a series can,
so leave topics out on purpose and list them in the final report.

**Don't repeat existing notes.** Look through `content/tech-notes/` and `content/study-notes/` first. Where a concept is
already covered (Claude Code hooks, rules, memory, MCP, `uv`, pytest markers, and so on), link to
that note instead of explaining it again, and don't pick it as a new note.

**Use one example for the whole series.** Choose a concrete scenario that fits every note, and
reuse its names everywhere. Domain 1 used invoice `INV-1042` against purchase order `PO-77`: a
workflow in the first note, a month-end check in the second, a failing run in the third. Later
notes link to earlier ones with `{filename}`, so the series reads as one story.

**Leave the exam out of the notes.** Blueprint weights, item formats, exam cues, practice
questions, and self-checks don't belong in a public note, which must make sense to a reader
who never heard of the exam. The series name is the only place the exam appears.

**Front matter for each note:**

```text
Title: <Title Case>
Date: <today> 07:00        (then 08:00, 09:00, ... in reading order)
Category: Computer Science
Tags: <reuse existing tags>, study-notes
Slug: <slug>
Status: published
Series: <the doc's title>
```

The series plugin orders parts by date and time, so the hourly times set the reading order. Keep
every time earlier than now, because a post dated in the future isn't published until that time.

Don't stop to ask for approval of the plan. The user expects the finished notes and a report that
says which concepts were picked and which were left out.

## 3. Check every fact

- **Primary sources only:** `platform.claude.com/docs`, `code.claude.com/docs`,
  `anthropic.com/research` (Anthropic's engineering posts), `modelcontextprotocol.io`, and the
  installed packages themselves. Fetch pages with WebFetch, or with the web-fetch agent when
  WebFetch isn't available, and ask for verbatim quotes and the final URL. Independent fetches
  can run in parallel.
- **When a fetch only summarizes a page,** check the claim another way: the installed package's
  source or docstrings (Domain 1 read the `setting_sources` default in
  `claude_agent_sdk/types.py`), a CLI's `--help`, or a run.
- **Load the `claude-api` skill before writing Claude API code.** It has the current model IDs and
  API shapes, which change faster than memory.
- **Name versions and dates** for anything that goes stale: package versions from `__version__`
  in the scratch environment, beta status, prices "as of <month year>".
- **Check every link** with `curl -s -o /dev/null -L -w '%{http_code} %{url_effective}'`, and link
  the final address. Anthropic's `/engineering/` posts redirect to `/research/`.

## 4. Write the notes

Follow `.claude/rules/tech-notes.md`, and these lessons from Domain 1:

- Keep each code block in its own file in the scratchpad, test it there (step 5), and paste it into
  the note unchanged. Before building, compare the note's code blocks with the files, so the
  published code is the tested code.
- Show output only from code that ran. When Claude's side of a run was scripted, say so in the note
  ("In this example Claude's replies are scripted, so the run is repeatable").
- A fenced code block inside a list item ends the list in this site's Markdown. Put code between
  paragraphs instead.
- Keep code lines to 76 characters, and watch table columns for split words: both are rules in
  `.claude/rules/posts.md`, and step 7 checks them.

## 5. Test the code offline

Run every code block in the scratchpad, never in the repository. When nothing in the environment
has API credentials, or a run would cost the user money without their say-so, test offline with
canned responses. `references/offline-testing.md` explains how for the three shapes that come up:
Messages API code (a mock HTTP transport), Agent SDK and `claude -p` code (a local stand-in for the
Messages API, `scripts/mock_messages_server.py`), and Managed Agents (prose and links, usually).
Read it before testing any code that calls Claude.

Test the paths a note talks about, not only the happy path: a failing tool, a cap, a denial.
Domain 1's offline run is what showed that a denied call tells Claude it may try other tools.

## 6. Draw one figure per note

Follow the figure rules in `.claude/rules/posts.md`. A figure earns its place when it shows
structure, sequence, or location that prose can't show quickly. Domain 1 used a fixed path with an
agent branching off it, a "what runs where" diagram split into your infrastructure and Anthropic's,
and a before-and-after timeline of turns with the first wrong one marked.

Render each SVG and look at it before you place it, because layout problems are invisible in the
source:

```bash
xmllint --noout content/images/<date-slug>/*.svg
rsvg-convert -w 1520 content/images/<date-slug>/<name>.svg -o <scratchpad>/<name>.png
```

Leave at least 20px between boxes that an arrow joins, or the arrow shrinks to a blob.

## 7. Build and look

```bash
make strict OUTPUTDIR=<scratchpad>/site </dev/null
env -u VIRTUAL_ENV uv run --no-project --with playwright python -I \
    .claude/skills/domain-notes/scripts/check_pages.py <scratchpad>/site <slug> ... \
    --out <scratchpad>/shots
```

`check_pages.py` opens each post at 500, 1300, and 1920px and reports a page that scrolls
sideways, code wider than the column at desktop width, words split inside table cells, and figures
that are off center or have a caption wider than the image. It also saves screenshots: open the
ones of each figure and table, since it can't judge whether they read well. Fix what it reports
and run it again until it reports nothing.

Then check the series box in the built pages: every note lists all parts, in reading order.

## 8. Report

Say briefly:

- which notes you added (title, slug, one line each), and where their images are
- the series name and order
- what you verified and how: sources, offline runs and what they covered, build, widths
- what you couldn't verify, such as no run against the live API
- which topics from the guide you left out, so the user can ask for more
- that nothing is committed
