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
> Don't take style from drafts.

## What an article is

A long-form post that works through one subject from start to finish. A single concept that fits in
a few minutes is a note: a math note for mathematics, statistics, or econometrics, and a tech note
otherwise.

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
   only when there are several sources to collect, and put it after `# Conclusion`. Cite a paper by
   section ("Section 2.3 of the paper") when a claim comes from one part of it.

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
- **Check every derivation and number**, symbolically or numerically. A numerical check measures the
  quantity on its own terms (a polygon's area with the shoelace formula, a slope with a finite
  difference), and never evaluates the formula it is checking.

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
- A snippet in the text runs as shown: give it a small concrete input, preferably one from a figure,
  and show its real output.
- When code supports numbers in the text, define each example's parameters once in that code. The
  figure script and the `claim` tests import them, so the text, figures, and tests can't drift apart.
  CI's test job has only NumPy and pytest, so keep that code free of Matplotlib and Plotly: compute
  in one module, and draw in the figure script, which imports it.
- A failure is a result. When the article's own code shows a limit of the method (a cut corner, a
  merged component), show it in a figure and explain why it happens, instead of picking an example
  that hides it.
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
- **What to show** for a method or an algorithm: each stage on one small worked example, a side-by-side
  comparison with the simpler alternative on the same input, and a case where it fails. Enlarge a
  detail that a number in the text describes (a vertex just off a curve) with an inset, not a separate
  figure.
- **Give each color one meaning in every figure of the article** (for example, blue for the input,
  orange for the method's output, purple for the alternative), and use the same name for a thing in
  legends, captions, and text. Legends and captions name the thing ("Tangent sweep"), not its color
  ("Blue: ...").
- **When a figure maps one thing onto another** (a region and its image, before and after a
  transformation), draw the two panels at the same scale, so sizes and areas compare by eye, and
  mark one matching element in both, with the same letter primed ($P$ and $P'$). Check the scale in
  the script after layout rather than trusting `width_ratios`.

**Figures drawn by code** (Matplotlib, Plotly). The rules for drawing SVGs by hand in
`.claude/rules/posts.md` don't apply to them; these do:

- The script lives in `content/code/<date-slug>/` and regenerates every static figure of the post.
  Never edit its output by hand.
- Draw each figure at the width it is shown: 760 px is `figsize=(760 / 96, H / 96)` with
  `layout="constrained"`, without `bbox_inches="tight"`, which changes the size. Then text set in
  10–11 pt shows at 13 px or more, and the `<img>` `width` and `height` are the SVG's size in px
  (pt × 4/3).
- Make the output deterministic, so an unchanged figure gives no diff: `svg.hashsalt` in `rcParams`
  and `metadata={"Date": None}` in `savefig`.
- Put a legend in the image instead of labels that can collide, and no title that only repeats the
  caption. For a 3D mesh, shade the faces by their normals; flat color hides the shape.
- Draw curves with a few hundred points, so an SVG stays near 100 KB. Code that measures areas or
  lengths can use more points than the figure that draws them.

**Interactive figures** load nothing from other sites: no CDN, and no fonts or scripts from
elsewhere.

- For 3D meshes, a Plotly page with `include_plotlyjs=True`. Combine related meshes in one page with
  buttons rather than embedding several copies of plotly.js.
- For a few sliders over 2D geometry, one hand-written HTML file with plain JavaScript drawing SVG.
  It is a few KB instead of megabytes, and it is its own source.
- The page is only the figure: no heading or introduction that repeats the article. It uses the
  article's colors and names, labels its controls, and starts in a state that already shows the
  point. Values it displays are measured from what it draws.
- Set the iframe's height to fit the page at desktop width, and check it at phone width too.

## Redirect posts

`Redirect: <url>` sends readers to Medium immediately. The body is one short paragraph that says what
the post covers and can stand as the summary. Links in it still have to work.

## Editing an existing article

- Keep the author's voice, opinions, and personal passages. Fix errors, unclear steps, and broken
  links or code, rather than restyling what works.
- Don't change the mathematics or a claim without checking it, and list every correction you make.
- Set `Modified` after a substantial edit.
- After adding or moving a figure, renumber every figure and every **Figure N** in the text.
- List the files in `content/images/<date-slug>/` and `content/code/<date-slug>/` that the article no
  longer references. They are still published, so ask before deleting them.
