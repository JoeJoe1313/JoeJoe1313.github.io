"""The hook with the real tools. CI's test job doesn't install isort and black."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.local_integration

ROOT = Path(__file__).parents[3]
UNFORMATTED = 'import sys\nimport os\nx = {  "a":1 }\nprint(os,sys,x)\n'
FORMATTED = 'import os\nimport sys\n\nx = {"a": 1}\nprint(os, sys, x)\n'


@pytest.fixture
def project(tmp_path):
    """A copy of the project's settings, with the environment that is already there."""
    for name in ("pyproject.toml", "uv.lock"):
        shutil.copy(ROOT / name, tmp_path / name)
    return tmp_path


@pytest.fixture
def run_hook(project):
    def run(name, text, python=sys.executable):
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        result = subprocess.run(
            [python, str(ROOT / ".claude/hooks/format_python.py")],
            input=json.dumps({"tool_input": {"file_path": str(path)}}),
            env={
                **os.environ,
                "CLAUDE_PROJECT_DIR": str(project),
                "UV_PROJECT_ENVIRONMENT": sys.prefix,
            },
            capture_output=True,
            text=True,
            timeout=60,
        )
        return result, path.read_text(encoding="utf-8")

    return run


def test_file_is_sorted_and_formatted(run_hook):
    result, text = run_hook("scripts/a.py", UNFORMATTED)

    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
    assert text == FORMATTED


def test_unused_import_is_reported(run_hook):
    result, _ = run_hook("scripts/a.py", "import os\n")

    assert result.returncode == 2
    assert "scripts/a.py:1:1: F401" in result.stderr


def test_syntax_error_is_reported(run_hook):
    result, text = run_hook("scripts/a.py", "def f(:\n")

    assert result.returncode == 2
    assert "E999" in result.stderr
    assert text == "def f(:\n"


def test_file_name_with_a_space(run_hook):
    _, text = run_hook("scripts/a b.py", UNFORMATTED)

    assert text == FORMATTED


def test_published_code_is_unchanged(run_hook):
    result, text = run_hook("content/code/2026-01-01-a/a.py", UNFORMATTED)

    assert result.returncode == 0
    assert text == UNFORMATTED


def test_third_party_plugin_is_formatted_but_not_checked(run_hook):
    result, text = run_hook("plugins/search/a.py", "import os\nx = {  'a':1 }\n")

    assert result.returncode == 0
    assert text == 'import os\n\nx = {"a": 1}\n'


def test_stale_lockfile_is_not_updated(run_hook, project):
    settings = project / "pyproject.toml"
    old, new = '"rtoml>=0.9",', '"rtoml>=0.9",\n    "six",'
    text = settings.read_text(encoding="utf-8")
    assert old in text
    settings.write_text(text.replace(old, new), encoding="utf-8")
    before = (project / "uv.lock").read_bytes()

    _, formatted = run_hook("scripts/a.py", UNFORMATTED)

    assert formatted == FORMATTED
    assert (project / "uv.lock").read_bytes() == before


@pytest.mark.skipif(
    not Path("/usr/bin/python3").exists(), reason="needs the system's Python"
)
def test_system_python_can_run_the_hook(run_hook):
    result, text = run_hook("scripts/a.py", UNFORMATTED, python="/usr/bin/python3")

    assert (result.returncode, result.stderr) == (0, "")
    assert text == FORMATTED
