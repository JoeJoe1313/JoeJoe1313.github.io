---
paths:
  - "content/tech-notes/**/*.md"
  - "content/study-notes/**/*.md"
---

# Tech note rules

> Only what is specific to tech notes and study notes. Front matter, math, figures, writing, and checks are in
> `.claude/rules/posts.md`. The reference note is `content/tech-notes/2026-12-01-git-worktrees.md`.
> Paths are from the repository root.

## What a tech note is

One concept, explained in about five minutes to a developer who hasn't used it. Long derivations,
tutorials, and opinion pieces belong in `content/articles/`. Concepts from mathematics, statistics, or
econometrics belong in `content/math-notes/`, with their own rules.

`Category` is `Computer Science`, and `Tags` must include `tech-notes`. The theme uses that tag to
separate notes from articles.

A **study note** follows the same rules, with three differences: it is in `content/study-notes/`, its
tag is `study-notes` instead of `tech-notes`, and it always has a `Series`, named after the study guide
it comes from. Never use both tags, or the note is listed on both tabs.

## Structure

1. **Open with a bold one-sentence definition**, then a link to the official documentation. No
   introduction before it.
2. **Explain with one concrete example** and reuse it all the way through (order `123`, `my-app/`,
   `power(base, exponent)`). Show the problem before the mechanism.
3. Use `##` sections, usually phrased as the reader's question. Typical order: what problem it
   solves or how it differs → how to use it → what's inside or how they compare → **What should I
   watch out for?** → **When is it worth it?** / **Which should I use?**
4. Pitfalls are bullets: a bold sentence stating the problem, then what to do about it.
5. End with a recommendation, not a summary.

No `[TOC]`. For "X vs. Y" notes, use a comparison table with one row per difference that affects a
decision.

## Voice

- Second person ("you") for instructions. Plain words and short sentences.
- No em dashes, slogans, or filler such as "it's important to note".
- Descriptive link text, rather than "here". Keep code minimal and runnable.

## Figures

The figure rules in `.claude/rules/posts.md` apply in full. One figure per note is usually enough,
drawn as an SVG.
Captions are full sentences that add something the figure doesn't say.
