---
paths:
  - "tests/**"
  - "scripts/**/*.py"
  - "plugins/**/*.py"
  - "content/code/**/*.py"
  - "requirements*.txt"
  - "Makefile"
  - ".github/workflows/main.yml"
---

# Testing rules

> When to write a test, what kind, and how. Paths are from the repository root.

## When is a test needed?

| You change | Check | Where |
| --- | --- | --- |
| Any content, setting, or template | Strict build | No file to write |
| `scripts/` | Unit test | `tests/test_<name>.py` |
| A plugin written for this site (`plugins/reading_list/`) | Unit test | `tests/test_<plugin>.py` |
| A third-party plugin, to change its behavior | Unit test for the change | `tests/test_<plugin>.py` |
| Code in `content/code/` that **supports a claim** in a post | Claim test | Next to the code, as `test_<name>.py` |
| Any bug fix in Python code | Regression test that fails without the fix | With the tests of that code |
| CSS, templates, figures | Look at the page at 500, 1300, and 1920px | No file to write |

**A test is not needed for** prose, scripts that only draw a figure, unmodified third-party plugins,
short snippets shown in a post (run them once, as `.claude/rules/posts.md` says), or code that needs a
GPU, a large model, an API key, or a network service.

If a change needs a test and it isn't practical to write one, say so and why.

## What kind?

- **Strict build.** `make html PELICANOPTS="--fatal warnings"` fails on a missing `{static}` image, a
  broken `{filename}` link, or bad metadata. A normal build logs a warning and **succeeds**, and a post
  with an invalid date silently disappears. It does not check external links, `../images/` or
  `/images/` paths, or how the page looks.
- **Unit test.** One behavior per test: normal input, the edge cases, and **bad input being
  rejected**. For anything that replaces saved data, test that a failure leaves the old data
  untouched.
- **Claim test.** Checks what the article says: the numbers it quotes, results known in closed form,
  and properties that must hold (a closed mesh, a conserved quantity, orthogonality). If the article
  changes a number, the test changes with it.
- **Regression test.** Reproduces the bug. Run it against the old code to see it fail.

## How?

- Use `unittest` from the standard library. Name files `test_*.py`, and name tests after the behavior:
  `test_rejects_sign_in_page`.
- **No network.** Pass in a fake reader, as `tests/test_reading_list.py` does.
- **No writing to the repository.** Use `tempfile`.
- **Deterministic.** Fix random seeds. Compare floats with a tolerance (`assertAlmostEqual`,
  `np.testing.assert_allclose`). Don't depend on today's date or on the order of a set.
- **Fast.** The whole suite runs in seconds. Reduce the problem size rather than skipping the test.
- Don't assert on content that changes by itself, such as the number of posts or the books on a shelf.
- Put a new test dependency in `requirements-test.txt`, not `requirements.txt`. Ask before adding one.

**See every new test fail once.** Break the code on purpose, check that the test fails, and restore it.
A test that can't fail is worse than none. For example, the tests that came with
`plugins/render_math/` pass even when its Markdown math is broken: one looks for a folder that doesn't
exist, and the other only reads `.rst`. `make test` leaves them out for that reason.

## Running them

```sh
PYENV_VERSION=ml make test
PYENV_VERSION=ml make html PELICANOPTS="--fatal warnings" OUTPUTDIR=<scratchpad>/site </dev/null
```

`make test` runs `tests/` and every `content/code/<date-slug>/` that has a `test_*.py`, so new files
are picked up without changing anything. Each folder runs separately, and one failure doesn't stop the
others. A test elsewhere isn't run.

## In GitHub Actions

`.github/workflows/main.yml` runs `test`, then `build` with the strict build, then `deploy`. **If a test
fails or the build has a warning, the site isn't deployed** and the previous version stays online. CI
uses the newest Python 3, which may be newer than the local `ml` environment.

Don't make CI pass by deleting, skipping, or weakening a test, or by removing `--fatal warnings`. Fix
the cause, or ask.
