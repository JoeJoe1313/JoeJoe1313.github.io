---
paths:
  - "content/math-notes/**/*.md"
---

# Math note rules

> Only what is specific to math notes. Front matter, math delimiters, writing, figure markup, and
> checks are in `.claude/rules/posts.md`. Paths are from the repository root. Reference notes:
>
> - `content/math-notes/2026-12-20-pushforward-measure.md` (definition)
> - `content/math-notes/2026-12-20-cross-sectional-regression.md` (method)
>
> **Two sections of `.claude/rules/articles.md` also apply: "Mathematics", and "Figures drawn by
> code".** Read them first, because that file doesn't load for math notes.

## What a math note is

One definition, model, or method from mathematics, statistics, or econometrics: its exact statement,
and one example worked out in numbers. It takes five to ten minutes to read. The reader knows calculus,
linear algebra, and basic probability, but not this concept. A full derivation, a long proof, or an
empirical study belongs in `content/articles/`.

`Tags` must include `math-notes`, which puts the note on its own tab. Never add `tech-notes` or
`study-notes` too, or it is listed twice. `Category` is the field that the concept belongs to, not the
one that the example comes from:

| Category | For |
| --- | --- |
| `Mathematics` | Analysis, measure theory, linear algebra, geometry |
| `Statistics` | Random variables, distributions, sampling, estimation, and tests in general |
| `Econometrics` | Models and estimators for economic and financial data |

## Structure

1. **Open with a bold one-sentence definition in words, without formulas.** It is the summary in the
   listing and in search results. Then say how the concept relates to a note that exists, with a link.
2. Use `##` sections, phrased as the reader's question. No `[TOC]`.

| | Definition | Model or method |
| --- | --- | --- |
| First | How is it defined? | What is the model? / How is it different from ...? |
| Then | A small example, then the main property or theorem | How do I estimate it? What does the result mean? How precise is it? |
| Near the end | **What should I watch out for?** | **What should I watch out for?** |
| Last | Where does it appear? | When should I use it? |

3. Pitfalls are bullets: a bold sentence with the fact or the mistake, then why, with a counterexample
   or what to do about it.
4. End with a recommendation, not a summary.

The voice is the one in `.claude/rules/tech-notes.md`: "you" for instructions, plain words, short
sentences, no em dashes. "We" is fine in a derivation.

## Statements

- **Say what every symbol is before or right after the formula**, with its space or dimensions
  ("the $N \times K$ matrix $\mathbf{B}$").
- **State every assumption that a result needs**, where the result is stated. Number the assumptions
  of a model, and say which one does the work.
- Keep a definition, a result, and an interpretation apart. A reader must be able to tell what is true
  by definition and what needs a proof.
- Give the idea of a proof when it fits in a paragraph. Otherwise cite a source that has it, with the
  theorem number, after opening the source to check the number and the assumptions.
- Mention other common notations and names once, so the reader recognizes them elsewhere.

## Notation

The same in every math note, so that linked notes read as one text:

| Quantity | Notation |
| --- | --- |
| Vectors, matrices | Bold lowercase `\mathbf{f}`, `\boldsymbol{\beta}`. Bold uppercase `\mathbf{B}`, `\boldsymbol{\Sigma}` |
| Transpose | `\mathbf{B}^\top` |
| Probability, expectation, covariance | `\mathbb{P}`, `\mathbb{E}`, `\operatorname{Cov}` |
| Distribution of $X$, its density, its distribution function | `P_X`, `f_X`, `F_X` |
| Pushforward | `T_\#\mu` |
| $\sigma$-algebra of $X$ | `\Sigma_X`, not a script letter, which doesn't render on macOS (see `.claude/rules/posts.md`) |
| Units and periods | $i = 1, \ldots, N$ and $t = 1, \ldots, T$ |
| Estimate of $\gamma$ | `\hat{\gamma}` |

Name the units of an example with words (Ash, Birch, Cedar), not letters, which clash with matrices
and sets.

## The worked example

- **One example per note, small enough to check by hand**, and reused in the notes that it links to. The
  factor model and regression notes share the stocks Ash, Birch, and Cedar.
- Give the units (percent per month, squared percent).
- Say that invented data is invented and that simulated data is simulated. Fix the seed, and state the
  true value that the estimate should recover.
- Check each number twice, in two different ways: by hand or with exact fractions, and in code.

## Statistics and econometrics

- **Keep the parameter and its estimate apart**, in the notation and in the words.
- **Give a standard error with an estimate**, and say what it assumes about the errors (independent,
  equal variance, correlated within a month). Say what varies from sample to sample.
- Say which assumption each property needs: unbiased, consistent, valid standard errors. Say what goes
  wrong when it fails, and check that claim with a short simulation.
- Describe a slope as a difference between units or periods. Don't use "effect" or "causes" without an
  argument for it.
- For returns, say if they are raw or in excess of the risk-free rate when it matters. An average return
  from the past or from a simulation isn't a forecast, and a note never gives investment advice.

## Code

- Optional. Add it when the reader would want to change the numbers.
- NumPy only, unless the note is about a library. Write the estimator out, rather than calling a package
  that hides it. At most about 30 lines per block, followed by its real output.

## Figures

The rules in `.claude/rules/posts.md` apply in full. One figure per note is usually enough.

- Draw structure by hand as an SVG: what maps to what, which part of a matrix or a table is used. The
  same goes for a plot with a few points, with positions computed from the numbers in the text.
- A plot of more data than that is drawn by a script in `content/code/<date-slug>/`.
- Use the symbols and the numbers of the text in the figure.
- Captions are full sentences. If one has math, use the markup with the two `markdown` attributes.

## Before you finish

Besides the checks in `.claude/rules/posts.md`, look at the rendered formulas at phone (500px) and
desktop width. The build and `check_pages.py` don't see a symbol that comes out as a box, or an equation
that runs out of the column.
