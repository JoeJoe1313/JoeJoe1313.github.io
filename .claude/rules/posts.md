---
paths:
  - "content/articles/**/*.md"
  - "content/tech-notes/**/*.md"
  - "content/study-notes/**/*.md"
  - "content/math-notes/**/*.md"
---

# Rules for all posts

> Shared by articles, tech notes, study notes, and math notes. What differs is in
> `.claude/rules/articles.md`, `.claude/rules/tech-notes.md`, and `.claude/rules/math-notes.md`. Builds,
> deployment, plugins, and theme are in `CLAUDE.md`. Each rule lives in one file only. Paths are from
> the repository root.

## Front matter

```text
---
Title: Lissajous Curves
Date: 2025-04-22 07:00
Category: Mathematics
Tags: mathematics, python
Slug: lissajous-curves
Status: published
---
```

- The filename is `YYYY-MM-DD-<slug>.md`. The slug may be shorter. `Title` is in Title Case.
- **Never change `Slug` or `Date` on a published post.** The URL is `{slug}.html`, with no date.
- `Category`: `Mathematics`, `Statistics`, `Econometrics`, `Machine Learning`, `Computer Science`, or
  `Python`.
- `Tags`: lowercase. Reuse existing tags before adding one.
- `Status`: `published`, or `draft` to keep it out of listings. Posts dated in the future aren't
  published until that date.
- `Modified: YYYY-MM-DD HH:MM` after a substantial edit to a published post. The page shows it as
  "Last Updated".
- `Series: <name>` links related posts. Use the exact name of an existing series.

## Content

- **The first paragraph is the summary** shown in listings, so it must make sense alone.
- **Links to other posts:** `[text]({filename}/articles/YYYY-MM-DD-name.md)`, with `#section` if
  needed. Pelican warns if the file doesn't exist. Never link to `127.0.0.1` or `localhost`.
- **External links:** put them at the claim they support, without tracking parameters.
- **Math:** only `$...$` inline and `$$...$$` for display, with `$$` on its own lines. The one
  exception is a label, which goes on the opening line: `$$\label{eq:1}`. **Never write `\( \)` or
  `\[ \]`**, including in captions. References to equations are math too: `$\eqref{eq:1}$`.
  Don't use `\mathcal`: MathJax picks the STIX fonts of macOS when they are there, and they show its
  letters as empty boxes.
- **Jinja2 runs only in a post whose front matter sets `Jinja: true`** (`plugins/jinja2content`). Only
  there do literal `{{ }}` and `{% %}` need escaping. Elsewhere, write them as they are.
- **Code blocks** name their language (`python`, `bash`, ...). Output may be in a plain block. No `$`
  prompts. Keep lines to at most 76 characters: the column is 687px wide at 1300px, and a longer
  line makes the block scroll sideways.
- **Notes and warnings:** `!!! note` or `!!! warning`, with the text on the next line, indented by
  four spaces. The page adds the word "Note" or "Warning", so don't write it. Use a blockquote (`>`)
  only for text that is quoted.
- **Tables:** for comparisons, with one row per difference that matters. `custom.css` lets table
  cells break a word anywhere, so a narrow column can split a word mid-way ("Enforceme / nt").
  Reword a long single word, or wrap that column's cells in
  `<span style="word-break: normal">...</span>` so they wrap only between words.

## Writing

- Use one name for each thing. Define a term at first use, in italics or bold.
- Use one symbol for each quantity in the whole post. When a standard letter is taken (`s` for a
  subtangent), give the second meaning another one (`\sigma` for arc length).
- Don't overclaim. State assumptions and limits. If behavior depends on a version, say which one.

## Figures

Add a figure when it shows something prose can't do quickly: structure, sequence, geometry, what
changes. Don't add one that only restates a table.

**Files**

- Save in `content/images/<date-slug>/`, where `<date-slug>` is the post's filename without `.md`.
  Name files for what they show, with no date. Reference them with `{static}/images/...`: Pelican
  warns about a missing file, which it doesn't do for `../images/` or `/images/`.
- SVG for diagrams and plots. PNG or WebP for screenshots and photos.

**Markup.** Every part is required, because no site-wide CSS does any of it:

```html
<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/<date-slug>/<name>.svg" width="760" height="H" class="zoomable" style="display: block; margin: 0 auto" alt="...">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> ...</figcaption>
</figure>
```

- **The figure's `max-width` equals the image's `width`**, so the caption is never wider than the
  image. Use 760 for diagrams, the display width for anything narrower, and at most 900 (the column
  width). Don't size images in percent: a small image then gets a caption wider than itself.
- `margin: 0 auto` centers the image and `text-align: center` the caption. The smaller grey text sets
  the caption apart from the body. No italics.
- Add `zoomable--transparent` for a transparent PNG, and `data-zoom-src` for a larger source.

**Captions**

- Number from 1 in each post, in order, with a bold label: `<strong>Figure 1.</strong>`. In the text,
  write **Figure 1**.
- Shorten long real values, and give their date. For borrowed figures, link the source.
- Captions are HTML, so Markdown and `$...$` don't work in them by default. For math in a caption, add
  the two `markdown` attributes and wrap the image in a `<div>`. Without the `<div>`, the image gets
  extra space under it:

```html
<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/..." width="760" height="H" class="zoomable" style="display: block; margin: 0 auto" alt="..."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 1.** The curve $y = x^2$</figcaption>
</figure>
```

- `alt` describes what the figure shows, for someone who can't see it.

**Side by side:** one figure, with the images in a flex `div` and the caption inside the figure, so the
zoom viewer finds it.

```html
<figure style="margin: 1.5rem auto; max-width: 760px">
<div style="display: flex; justify-content: center; gap: 1rem">
<img src="{static}/..." class="zoomable" style="flex: 1; min-width: 0; object-fit: contain" alt="...">
<img src="{static}/..." class="zoomable" style="flex: 1; min-width: 0; object-fit: contain" alt="...">
</div>
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 2.</strong> Left: ... Right: ...</figcaption>
</figure>
```

**Mermaid** and **interactive embeds** use the same `<figure>` and `<figcaption>`, around
`<pre class="mermaid">` or an `<iframe>`. An iframe needs `title`, `loading="lazy"`, and
`style="display: block; width: 100%; height: Npx; box-sizing: border-box"` (without `box-sizing`, a
border makes it overflow). For an embed, use `max-width: 100%` on the figure.

**Drawing SVGs**

- `viewBox="0 0 760 H"` with matching `width` and `height`, a white background rect, `<title>` and
  `<desc>`, system font stacks, text at least 13px, and nothing external. Leave room in boxes, since
  fonts differ between systems.
- Palette for diagrams (fill / stroke / text), with one meaning per color in a figure:
  - purple `#eeedfe` / `#534ab7` / `#3c3489`: shared or stored things
  - green `#e1f5ee` / `#0f6e56` / `#085041`: the main or current thing
  - amber `#faeeda` / `#854f0b` / `#633806`: the other, temporary, or changeable thing
  - grey `#f7f6f2` / `#888780` / `#2c2c2a`: containers and neutral boxes
- Color is never the only signal. Label things, or add a legend.

**Existing figures:** leave them as they are unless asked. When one replaces an old image, say which
files are no longer referenced, and don't delete them without asking.

## Verify

- **Run every command and code block** in a scratch folder, never in this repo. Paste real output,
  shortened if needed.
- **Check facts against current primary sources**, and prefer a test you ran over a summary. If
  something can't be verified, leave it out or say so. That includes page and section numbers in
  citations.
- A fetched PDF often comes back as raw data. Extract its text locally with `pdftotext -layout`
  before concluding that it can't be read.
- **Check every link**, following redirects, and link the final address.
- For facts that go stale (versions, digests, spec revisions), name the version or date in the text.

## Before you finish

1. `xmllint --noout content/images/<date-slug>/*.svg`, if there are SVGs.
2. `make strict OUTPUTDIR=<scratchpad>/site </dev/null`. It fails on any warning, as CI does. Building elsewhere leaves `output/` alone. Redirect stdin
   because `stork` can hang without it.
3. Look at the rendered page, including each figure, at phone (500px), desktop (1300px), and wide
   (1920px) width. At 1300px a 760px figure fills the column, which hides an off-center image or a
   caption that is too wide. `.claude/skills/domain-notes/scripts/check_pages.py` measures the
   common problems at all three widths and saves screenshots to look at.
4. Report what you changed, what you verified and how, and what you couldn't check.
