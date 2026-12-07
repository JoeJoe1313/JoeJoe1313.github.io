---
paths:
  - "tests/**"
  - "scripts/**/*.py"
  - "plugins/**/*.py"
  - "content/code/**/*.py"
  - "pyproject.toml"
  - "Makefile"
  - ".github/workflows/main.yml"
---

# Testing rules

> When to write a test, what type, and how. Formatting and dependencies are in
> `.claude/rules/python.md`. Paths are from the repository root.

## When is a test needed?

| You change | Type |
| --- | --- |
| `scripts/`, `.claude/hooks/`, scripts in `.claude/skills/` | `unit` |
| A plugin written for this site (`plugins/reading_list/`) | `unit`, and `integration` if it depends on Pelican |
| A third-party plugin, to change its behavior | `unit` for the change |
| Code in `content/code/` that **supports a claim** in a post | `claim` |
| How the site is built (`Makefile`, `pelicanconf.py`) | `local_integration`, if a mistake would go unnoticed |
| Any bug fix in Python code | The type of the code, as a regression test that fails without the fix |
| Content | None: the strict build checks it |
| CSS, templates, figures | None: look at the page at 500, 1300, and 1920px |

**A test is not needed for** prose, scripts that only draw a figure, unmodified third-party plugins,
short snippets shown in a post (run them once, as `.claude/rules/posts.md` says), or trivial code.

If a change needs a test and it isn't practical to write one, say so and why.

## Types

Every test has **exactly one** type, set once per file:

```python
pytestmark = pytest.mark.unit
```

| Marker | What it is | In CI |
| --- | --- | --- |
| `unit` | One function or class. Fakes for the network, the clock, and anything outside it | Yes |
| `integration` | Several real parts together, such as a plugin inside Pelican, with nothing that CI lacks | Yes |
| `claim` | A number or property that a post states: values it quotes, results in closed form, things that must hold | Yes |
| `local_integration` | Needs something CI's test job lacks: Stork, the network, a GPU, a large model, an API key | No |

- The types are in `pyproject.toml`. `tests/conftest.py` stops the run if a test has none, or more than
  one, and a misspelled marker is an error.
- Use `local_integration` only when the requirement can't be faked. It isn't a place for slow or
  flaky tests. Run these before publishing a change that they cover.
- If an article changes a number, its `claim` test changes with it.

## Layout

**`tests/` mirrors the repository**, so a test is found from the path of the code, and the other way
around. Create the folder if it's missing:

| Code | Test |
| --- | --- |
| `scripts/sync_goodreads.py` | `tests/scripts/test_sync_goodreads.py` |
| `.claude/hooks/format_python.py` | `tests/.claude/hooks/test_format_python.py` |
| `.claude/skills/domain-notes/scripts/doc_to_text.py` | `tests/.claude/skills/domain-notes/scripts/test_doc_to_text.py` |
| `plugins/reading_list/__init__.py` | `tests/plugins/test_reading_list.py` |
| `content/code/<date-slug>/<name>.py` | `tests/content/code/<date-slug>/test_<name>.py` |
| The site as a whole | `tests/test_site_build.py` |

- pytest skips folders that start with a dot by default. `norecursedirs` in `pyproject.toml` turns that
  off, so don't remove it: the tests in `tests/.claude/` would stop running without any message.
- A file has one type. If code needs two, add a second file with a suffix, such as
  `test_format_python_tools.py` for `local_integration`.
- No `__init__.py` in `tests/`. Fixtures used by one file stay in it. Shared ones go in the nearest
  `conftest.py`.
- `content/code/2026-10-12-dual-contouring/test_dual_contouring.py` stays where it is and uses
  `unittest`, because the article publishes it and tells readers to run it with Python. A test in
  `tests/` runs it the same way. Don't add more tests to `content/code/`.

## How?

- **pytest**, with plain `assert`. No `unittest` classes. Functions by default, and a class only to
  group tests that share fixtures.
- One behavior per test, named after it: `test_quotes_reject_a_repeated_page`. Separate arrange, act,
  and assert with blank lines.
- `@pytest.mark.parametrize` for the same check on several inputs, with a readable `id` for each.
- Test normal input, edge cases, and **bad input being rejected**. Always give
  `pytest.raises(..., match="...")` a message, or any error of that type passes the test.
- For anything that replaces saved data, test that a failure leaves the old data untouched.
- **No network.** Pass in a fake reader. **No writing to the repository**: use `tmp_path`, and
  `monkeypatch` for global state.
- **Deterministic.** Fix random seeds. Compare floats with `pytest.approx` or
  `np.testing.assert_allclose`. Don't depend on today's date or on the order of a set.
- **Fast.** The CI tests run in seconds. Reduce the problem size rather than skipping a test.
- Don't assert on content that changes by itself, such as the number of posts or the books on a shelf.
- **No silent skips.** A missing dependency should fail, so use a normal import and not
  `pytest.importorskip`.

**See every new test fail once.** Break the code on purpose, check that the test fails, and restore it.
A test that can't fail is worse than none. The tests that came with `plugins/render_math/` pass even
when its Markdown math is broken, so they aren't run.

## Running them

```sh
make test         # unit, integration, and claim: what CI runs
make test-local   # local_integration
make strict       # build the site, treating warnings as errors
make check        # lint, test, and strict
uv run pytest tests/scripts -k quotes   # some of them
uv run pytest -m claim                  # one type
```

The strict build fails on a missing `{static}` image, a broken `{filename}` link, a missing
`include_code` file, or bad metadata. A normal build only logs those, and a post with an invalid date
silently disappears. Neither checks external links, or `../images/` and `/images/` paths.

## In GitHub Actions

`.github/workflows/main.yml` runs `lint` (`make lint`) and `test` (`make test`) at the same time, then
`build` (`make strict`), then `deploy`. **If anything fails, the site isn't deployed** and the previous version stays online.

Don't make CI pass by deleting, skipping, weakening, or re-marking a test, or by leaving the strict
build. Fix the cause, or ask.
