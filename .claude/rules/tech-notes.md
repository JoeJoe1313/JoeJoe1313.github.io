---
paths:
  - "content/tech-notes/**/*.md"
---

# Tech note rules

> Rules for `content/tech-notes/`. They add to `CLAUDE.md`, which covers builds, front matter, the
> `tech-notes` tag, and figure markup. They don't apply to `content/articles/`.
> `2026-12-01-git-worktrees.md` is the reference note for structure and figures.

## What a tech note is

One concept, explained in about five minutes to a developer who hasn't used it. Long derivations,
tutorials, and opinion pieces belong in `content/articles/`.

## Front matter

- Use `Title`, `Date`, `Category: Computer Science`, `Tags`, `Slug`, `Status`. `Tags` must include
  `tech-notes`.
- Title Case for `Title`. The filename is `YYYY-MM-DD-<slug>.md`, though the slug may be shorter.
- **Never change `Slug` or `Date` on a published note.** The slug is the public URL.
- After a substantial edit to a published note, set `Modified: YYYY-MM-DD HH:MM`.

## Structure

1. **Open with a bold one-sentence definition**, then a link to the official documentation.
   No introduction before it. The summary plugin uses this first paragraph.
2. **Explain with one concrete example** and reuse it all the way through (order `123`, `my-app/`,
   `power(base, exponent)`). Show the problem before the mechanism.
3. Use `##` sections, usually phrased as the reader's question. Typical order: what problem it
   solves or how it differs → how to use it → what's inside or how they compare → **What should I
   watch out for?** → **When is it worth it?** / **Which should I use?**
4. Pitfalls are bullets: a bold sentence stating the problem, then what to do about it.
5. End with a recommendation, not a summary.

For "X vs. Y" notes, use a comparison table with one row per difference that affects a decision.

## Writing

- Plain words and short sentences. Second person ("you") for instructions. No em dashes, slogans,
  or "it's important to note".
- Define a term at its first use, in italics or bold. Use one name for a thing and keep it.
- Keep code minimal and runnable. Show the output when the reader needs it, and put commands in
  `bash` blocks without a `$` prompt.
- Link the official source at the claim it supports, with descriptive link text.
- Don't overclaim. If behavior varies by version, say which version you used.

## Verify before publishing

- **Run every command and code block** you show, in the scratchpad or a throwaway repo, never in
  this one. Paste real output, shortened if needed. Never paste personal paths, names, emails, or
  tokens.
- **Check facts against current official docs**, and prefer a test you ran over a summary. If
  something can't be verified, leave it out or say so.
- **Check every link**, following redirects. Link the final address.
- For facts that go stale (versions, digests, spec revisions), name the version or date in the text.

## Figures

Add a figure when it shows something prose can't do quickly: structure, sequence, what changes, or
where things live. Don't add one that only restates a table. One per note is usually enough.

- **Use SVG**, saved as `content/images/<date-slug>/<what_it_shows>.svg` with no date prefix in the
  filename. `<date-slug>` is the note's filename without `.md`. Reference it with
  `{static}/images/...`.
- `viewBox="0 0 760 H"`, matching `width` and `height`, a white background rect, `<title>` and
  `<desc>`, system font stacks, text at least 13px. Nothing external. The text should fit with
  other fonts too, so leave room in boxes.
- Palette (fill / stroke / text), with the same meaning throughout a figure:
  - purple `#eeedfe` / `#534ab7` / `#3c3489`: shared or stored things
  - green `#e1f5ee` / `#0f6e56` / `#085041`: the main or current thing
  - amber `#faeeda` / `#854f0b` / `#633806`: the other, temporary, or changeable thing
  - grey `#f7f6f2` / `#888780` / `#2c2c2a`: containers and neutral boxes
- Color is never the only signal. Label things, or add a legend.
- Embed it like this. **Every part is required**, because no site-wide CSS does any of it. The
  figure's `max-width` keeps the caption no wider than the image, so it must match the image's
  `width`. `margin: 0 auto` centers the image, and `text-align: center` the caption. The smaller grey
  text sets the caption apart from the body. Don't use italics: captions often contain code.

```html
<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/<date-slug>/<name>.svg" width="760" height="H" class="zoomable" style="display: block; margin: 0 auto" alt="...">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> ...</figcaption>
</figure>
```

- Number figures from 1 in each note, with the label in bold: `<strong>Figure 1.</strong>`. If the
  text mentions a figure, write **Figure 1**.
- The alt text describes what the figure shows. The caption adds something the figure doesn't say.
  Shorten real values and give the date.
- When a figure replaces an old image, tell the user which files are no longer referenced. Don't
  delete them without asking.

## Before you finish

1. `xmllint --noout content/images/<date-slug>/*.svg`
2. `PYENV_VERSION=ml make html OUTPUTDIR=<scratchpad>/site </dev/null` with no warnings. Building elsewhere leaves
   `output/` alone. Redirect stdin because `stork` can hang without it.
3. Look at the rendered page at phone (about 500px), desktop, and wide (1920px) width, including each
   figure. At 1300px the figure fills the column, which hides an off-center image or a caption that
   is wider than it.
4. Report what you changed, what you verified and how, and anything you couldn't check. Don't commit
   or push unless asked.
