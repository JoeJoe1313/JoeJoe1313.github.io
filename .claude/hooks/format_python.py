"""Claude Code PostToolUse hook: check the Python file that was just edited.

Runs isort and black on the file, and then flake8. Claude Code starts it after
Edit and Write (see .claude/settings.json) and sends a JSON payload on stdin.

Exit codes: 0 if there is nothing to report, and 2 if a tool found a problem. An
edit can't be undone here, but with 2 Claude sees stderr and can fix the problem.

- The tools always run through uv, so their versions are those in uv.lock and not
  those of whatever environment is active.
- Some files are skipped here, because black and isort format any file that is
  passed by name, even if pyproject.toml excludes it.
- It is started by `python3`, which may be macOS's Python 3.9, so it uses only
  the standard library and no newer syntax.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

TOOLS = (
    ("isort", "--quiet", "--filter-files"),
    ("black", "--quiet"),
    ("flake8",),
)
SKIPPED_PATHS = (
    ".claude/worktrees/",
    "content/code/",  # published word for word
    "output/",
)
SKIPPED_FOLDERS = {".venv", "venv", "__pycache__"}
UV_MISSING = "Python file not formatted: uv is not installed (brew install uv)."


def project_root():
    root = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(root or Path(__file__).parents[2]).resolve()


def edited_file(payload):
    """The path in the payload, or None."""
    if not isinstance(payload, dict):
        return None
    for key, name in (("tool_response", "filePath"), ("tool_input", "file_path")):
        section = payload.get(key)
        if isinstance(section, dict) and isinstance(section.get(name), str):
            return section[name] or None
    return None


def path_to_check(file, root):
    """The file relative to the root, or None if it should be left alone."""
    if not file or not file.lower().endswith(".py") or not os.path.isfile(file):
        return None
    try:
        path = Path(file).resolve().relative_to(root)
    except ValueError:
        return None  # outside the project
    if path.as_posix().startswith(SKIPPED_PATHS):
        return None
    if SKIPPED_FOLDERS.intersection(path.parts):
        return None
    return path.as_posix()


def run(command, root):
    # An active environment, such as the pyenv one, must not replace the project's.
    environment = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    return subprocess.run(
        command,
        cwd=str(root),
        env=environment,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )


def uv_is_installed(root):
    try:
        return run(["uv", "--version"], root).returncode == 0  # a pyenv shim fails
    except OSError:
        return False


def problems_in(path, root):
    """Format the file, and return what the tools couldn't fix."""
    problems = []
    for tool in TOOLS:
        # --frozen: don't update uv.lock as a side effect.
        result = run(["uv", "run", "--frozen", "--quiet", *tool, path], root)
        if result.returncode != 0:
            problems.append(result.stdout.strip() or f"{tool[0]} failed")
    return problems


def main():
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0

    root = project_root()
    path = path_to_check(edited_file(payload), root)
    if path is None:
        return 0

    if not uv_is_installed(root):
        print(json.dumps({"systemMessage": UV_MISSING}))
        return 0

    problems = problems_in(path, root)
    if problems:
        print(f"{path} has problems to fix:", *problems, sep="\n", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
