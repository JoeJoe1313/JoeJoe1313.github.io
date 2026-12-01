---
paths:
  - "content/articles/**/*.md"
---

# Article rules

> Only what is specific to articles. Front matter, math delimiters, figure markup, and checks are in
> `.claude/rules/posts.md`. Paths are from the repository root.
>
> **Follow the style of the published articles up to 2025.** Reference articles:
>
> - `content/articles/2025-08-04-trigonometric-identities.md` (derivation)
> - `content/articles/2025-08-03-nanonets-ocr.md` (walkthrough)
> - `content/articles/2025-08-26-osenviron.md` (explainer)
>
> Don't take style from drafts or from the 2026-10 articles, which are structured differently.

## What an article is

A long-form post that works through one subject from start to finish. A single concept that fits in
five minutes is a tech note.

| Kind | Goal |
| --- | --- |
| Derivation | Build results step by step from a definition or formula |
| Walkthrough | Run a model, tool, or project, and look honestly at the results |
| Explainer | Explain a paper, or compare two approaches and say when to use which |
| Redirect | Announce a post that lives on Medium |

## Structure

1. **`[TOC]` first**, right after the front matter. The theme moves it to the sidebar, so the summary
   is still the first paragraph.
2. **An introduction without a heading**, one to three paragraphs: what the subject is, why it is
   interesting (a personal reason is welcome), and what the post does. "In this post we are going
   to ..." and "Let's explore ..." are typical.
3. If there is a Medium version, say so in the introduction:
   `Medium post can be found [here](<url>).`
4. **Sections are `#`, subsections `##`, then `###`**, in Title Case. Don't skip a level.
5. **`# Conclusion` last**: one short paragraph, or a single sentence, with the main point and why it
   matters. It may end on a personal note. Early math articles end without one; new articles have it.
6. No `# References` section by default. Link each source where it is first mentioned. Add the section
   only when there are several sources to collect.

Separate an aside, such as a reminder of a definition, with `---` before and after. `---` can also
separate an overview from the start of the work.

## Voice

- "We" and "let's", working through it with the reader: "First, ...", "Next, ...", "Now, ...".
- "I" for personal experience, motivation, and opinion ("and I find this beautiful"). Keep it: it is
  part of the style.
- Explain the reasoning, not only the result. Prefer understanding to memorizing.
- **Bold** for a term when it is introduced, and for the name of a result ("the **cosine addition
  formula**"). Bullets that explain items start with a bold label: `- **Real part**: ...`.
- Short asides go in a blockquote: `> **Note:** ...`.

## Mathematics

Delimiters are in `.claude/rules/posts.md`: `$...$` and `$$...$$` only.

- Introduce each formula with a sentence, and say what its symbols mean right after it
  ("where $i$ is the imaginary unit").
- Punctuate a displayed equation as part of its sentence.
- Number an equation only if the text refers to it, in order from 1. The label is on the opening line
  and the tag at the end:

```text
$$\label{eq:1}
e^{i \theta} = \cos\theta + i \sin\theta, \tag{1}
$$
```

- Refer to it as `$\eqref{eq:1}$`: "If we add $\eqref{eq:1}$ and $\eqref{eq:2}$, we can derive ...".
- Split a long chain of equalities into consecutive `$$` blocks, with `=` at the end of one and at the
  start of the next, or use `align*`. Systems use `\left\{\begin{aligned} ... \end{aligned}\right.`.
- Show the intermediate steps. Say which fact each one uses ("$\cos(x)$ is an even function").
- **Check every derivation and number**, symbolically or numerically.

## Code and Results

- Build code up in small blocks. One sentence before each block says what it does. Explain anything
  that isn't obvious after it.
- Show the output after the code ("would result in:"), in a plain fenced block or as a screenshot.
- Say which package versions are needed when it matters, in a `> **Note:**`.
- Link the full notebook or repository.
- **Report results honestly**: what came out right, what is wrong or missing, and the limits of the
  test. Compare outputs side by side, under the same conditions.
- Files for a post go in `content/code/<date-slug>/`. Show a whole file folded with
  `{% include_code_collapsible <date-slug>/<file>.py lang:python :hideall: %}`.
- Explainers that compare two things end with a summary table and a "When to Use Which?" section:
  `Use **X** when:` followed by bullets.

## Figures

The markup, sizes, centering, and numbering in `.claude/rules/posts.md` apply in full. In articles:

- **Refer to every figure in the text** as **Figure N**, usually before it appears ("see **Figure 1**
  below"), and discuss there what it shows.
- Captions are short labels, without a final period: "Euler's formula in the complex plane". The
  explanation belongs in the text.
- For images side by side: `Left: ... | Right: ...`.
- Older articles have plain labels, percent widths, and `<center>`. Leave those alone unless asked,
  and use the current markup for new figures, with the numbering continuous.

## Redirect posts

`Redirect: <url>` sends readers to Medium immediately. The body is one short paragraph that says what
the post covers and can stand as the summary. Links in it still have to work.

## Editing an existing article

- Keep the author's voice, opinions, and personal passages. Fix errors, unclear steps, and broken
  links or code, rather than restyling what works.
- Don't change the mathematics or a claim without checking it, and list every correction you make.
- Set `Modified` after a substantial edit.
