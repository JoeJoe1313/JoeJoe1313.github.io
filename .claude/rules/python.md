---
paths:
  - "**/*.py"
  - "pyproject.toml"
  - "uv.lock"
  - "Makefile"
  - ".pre-commit-config.yaml"
  - ".claude/hooks/**"
---

# Python rules

> Environment, dependencies, and formatting. Tests are in `.claude/rules/testing.md`. Paths are from
> the repository root.

## Environment

- **uv** manages the environment, in `.venv/` (git-ignored). `uv run <command>` creates and updates
  it, so nothing needs to be activated. The `make` targets use it.
- `pyproject.toml` holds the dependencies and the settings of every tool. `uv.lock` holds the exact
  versions. Commit both, and never edit `uv.lock` by hand.
- **Never run `uv sync --active` or `uv pip install` while another environment is active** (such as
  the pyenv environment `ml`). `uv sync --active` removes every package the project doesn't list.
- Don't add a `.python-version` file: pyenv reads it too, and fails if it doesn't have that version.
- Supported Python: `requires-python` in `pyproject.toml`. CI uses 3.13.

## Dependencies

- Needed to build the site: `uv add <package>`. These are the only ones installed in CI's build job.
- Needed by tests or formatting: `uv add --group test <package>` or `--group lint`.
- Ask before adding a dependency. Prefer the standard library.
- Upgrading: `uv lock --upgrade-package <package>`, then `make check`. `pelican` and `markdown` are
  pinned, because an upgrade can change every page. Compare the built site before and after.
- What article code needs (Matplotlib, Plotly, MLX, ...) isn't listed here. The article says it.
  Run such code in a throwaway environment, not by adding its packages to the project:
  `env -u VIRTUAL_ENV uv run --no-project --with matplotlib --with plotly python <file>`. Without
  `env -u VIRTUAL_ENV`, an active pyenv environment makes uv print a warning on every call.

## Formatting and style

`make format` applies **isort** and **black**. `make lint` checks them and runs **flake8**, as CI does.
All settings are in `pyproject.toml`: 88 columns, isort's black profile.

| Code | black and isort | flake8 |
| --- | --- | --- |
| `scripts/`, `tests/`, `.claude/hooks/`, `.claude/skills/`, `plugins/reading_list/`, `pelicanconf.py`, `tasks.py` | Yes | Yes |
| Third-party plugins | Yes | No |
| `content/code/` | No | No |

- **`content/code/` is published word for word**, so it isn't reformatted. Format a *new* file there
  before it is published: `uv run black <file>`. Naming the file overrides the exclusion.
- Don't turn off a rule for a whole file. Use `# noqa: <code>` on the line, only when the code can't
  reasonably be changed.
- A new plugin from elsewhere goes in flake8's `extend-exclude`, as `plugins/<name>/*`. Without the
  `/*`, files passed by name are still checked.
- Keep formatting changes out of commits that change behavior.

## Where it runs

The same tools, versions, and settings run in four places. The versions come from `uv.lock`, and the
settings from `pyproject.toml`, so change them there and not in the files below.

| Where | When | What it does |
| --- | --- | --- |
| `.claude/hooks/format_python.py` | After Claude edits a Python file with Edit or Write | Formats it, and reports what flake8 finds |
| `.pre-commit-config.yaml` | On `git commit`, for the files in it | Fixes or refuses the commit, and runs the checks below |
| `make lint` | By hand | Checks everything, changes nothing |
| `lint` job in `.github/workflows/main.yml` | On push | `make lint`. Blocks the deployment |

- The Claude hook doesn't see files changed with shell commands. **Edit Python files with Edit or
  Write**, or run `make format` after changing them another way.
- The Claude hook is started by `python3`, outside the project environment, so it uses only the
  standard library and works on Python 3.9. black and isort format any file that is passed by name, so
  the folders it must not touch are listed in the hook.
- pre-commit is in the `lint` group. Each clone turns it on once with `uv run pre-commit install`.
- If pre-commit changes a file, the commit stops: review the change, stage it, and commit again. Don't
  use `--no-verify`.

pre-commit also checks every kind of file: trailing whitespace, the end of the file, YAML, TOML, merge
conflict markers, new files over 1000 KB, and that `uv.lock` matches `pyproject.toml`.

- Hooks are `repo: local` with `language: system`, and start with `uv run --frozen`. A tool that a hook
  needs goes in the `lint` group. Don't add remote hook repositories or versions to the config.
- The two whitespace fixers skip what is published word for word, generated, or third-party
  (`exclude: &not-ours`). Add a new folder of that kind there.
- For a large new file that is meant to be there, such as an interactive figure:
  `SKIP=check-added-large-files git commit`. Ask first.
