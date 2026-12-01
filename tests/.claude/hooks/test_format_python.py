"""The decisions the hook makes, with the tools replaced by fakes."""

import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

ROOT = Path(__file__).parents[3]
HOOK = ROOT / ".claude/hooks/format_python.py"


@pytest.fixture
def hook(monkeypatch):
    monkeypatch.setattr("sys.dont_write_bytecode", True)
    spec = importlib.util.spec_from_file_location("format_python", HOOK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def root(tmp_path, monkeypatch):
    """A project of its own, in a folder with a space in its name."""
    path = tmp_path / "my project"
    path.mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(path))
    return path.resolve()


@pytest.fixture
def add_file(root):
    def add(name, folder=root):
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x = 1\n", encoding="utf-8")
        return path

    return add


@pytest.fixture
def tools(hook, monkeypatch):
    """Record the commands. `results` maps a tool to its exit code and output."""

    class Tools:
        commands = []
        results = {}

        def run(self, command, root):
            self.commands.append(command)
            name = command[4] if command[:2] == ["uv", "run"] else "uv"
            code, output = self.results.get(name, (0, ""))
            return subprocess.CompletedProcess(command, code, stdout=output)

        @property
        def used(self):
            return [c[4] for c in self.commands if c[:2] == ["uv", "run"]]

    fake = Tools()
    fake.commands, fake.results = [], {}
    monkeypatch.setattr(hook, "run", fake.run)
    return fake


@pytest.fixture
def send(hook, monkeypatch):
    """Run the hook with this text, or with this payload, on stdin."""

    def send(payload):
        text = payload if isinstance(payload, str) else json.dumps(payload)
        monkeypatch.setattr("sys.stdin", io.StringIO(text))
        return hook.main()

    return send


def edit(path):
    return {"tool_name": "Edit", "tool_input": {"file_path": str(path)}}


@pytest.mark.parametrize(
    "name",
    [
        "a.py",
        "scripts/a.py",
        "tests/content/code/2026-01-01-a/test_a.py",
        "plugins/search/search.py",
        "scripts/with a space.py",
        "scripts/UPPER.PY",
        "content/codex.py",
    ],
)
def test_python_file_is_formatted_and_checked(send, tools, add_file, name):
    assert send(edit(add_file(name))) == 0
    assert tools.used == ["isort", "black", "flake8"]
    assert {command[-1] for command in tools.commands[1:]} == {name}


@pytest.mark.parametrize(
    "name",
    [
        "README.md",
        "a.pyc",
        "notebook.ipynb",
        "content/code/2026-01-01-a/a.py",
        "output/code/a.py",
        ".claude/worktrees/feature/scripts/a.py",
        ".venv/lib/a.py",
        "scripts/venv/a.py",
        "scripts/__pycache__/a.py",
    ],
)
def test_other_file_is_left_alone(send, tools, add_file, name):
    assert send(edit(add_file(name))) == 0
    assert tools.commands == []


def test_file_outside_the_project_is_left_alone(send, tools, add_file, tmp_path):
    assert send(edit(add_file("a.py", folder=tmp_path / "elsewhere"))) == 0
    assert tools.commands == []


def test_folder_that_starts_like_the_project_is_outside(send, tools, add_file, root):
    sibling = root.with_name(root.name + " 2")

    assert send(edit(add_file("a.py", folder=sibling))) == 0
    assert tools.commands == []


def test_link_to_a_file_outside_the_project_is_left_alone(
    send, tools, add_file, root, tmp_path
):
    target = add_file("a.py", folder=tmp_path / "elsewhere")
    (root / "link.py").symlink_to(target)

    assert send(edit(root / "link.py")) == 0
    assert tools.commands == []


def test_deleted_file_is_left_alone(send, tools, root):
    assert send(edit(root / "gone.py")) == 0
    assert tools.commands == []


@pytest.mark.parametrize(
    "payload",
    [
        "",
        "not json",
        "[]",
        "null",
        {},
        {"tool_input": None},
        {"tool_input": {"file_path": 1}},
        {"tool_input": {"file_path": ""}},
    ],
)
def test_unexpected_payload_is_ignored(send, tools, root, payload):
    assert send(payload) == 0
    assert tools.commands == []


def test_path_in_the_response_is_preferred(send, tools, add_file):
    written, asked = add_file("written.py"), add_file("asked.py")
    payload = {**edit(asked), "tool_response": {"filePath": str(written)}}

    assert send(payload) == 0
    assert tools.commands[-1][-1] == "written.py"


def test_response_that_is_text_is_ignored(send, tools, add_file):
    payload = {**edit(add_file("a.py")), "tool_response": "done"}

    assert send(payload) == 0
    assert tools.commands[-1][-1] == "a.py"


def test_tools_use_the_lockfile_without_changing_it(send, tools, add_file):
    send(edit(add_file("a.py")))

    assert [command[:4] for command in tools.commands[1:]] == [
        ["uv", "run", "--frozen", "--quiet"]
    ] * 3


def test_isort_respects_its_skip_settings(send, tools, add_file):
    send(edit(add_file("a.py")))

    assert "--filter-files" in tools.commands[1]


def test_problem_is_reported_to_claude(send, tools, add_file, capsys):
    tools.results["flake8"] = (1, "a.py:1:1: F401 'os' imported but unused\n")

    assert send(edit(add_file("a.py"))) == 2
    assert capsys.readouterr().err.splitlines() == [
        "a.py has problems to fix:",
        "a.py:1:1: F401 'os' imported but unused",
    ]


def test_every_tool_runs_even_if_one_fails(send, tools, add_file, capsys):
    tools.results["black"] = (123, "cannot parse")
    tools.results["flake8"] = (1, "E999")

    assert send(edit(add_file("a.py"))) == 2
    assert tools.used == ["isort", "black", "flake8"]
    assert "cannot parse\nE999" in capsys.readouterr().err


def test_failure_without_output_is_reported(send, tools, add_file, capsys):
    tools.results["isort"] = (1, "")

    assert send(edit(add_file("a.py"))) == 2
    assert "isort failed" in capsys.readouterr().err


def test_warning_without_failure_is_not_reported(send, tools, add_file, capsys):
    tools.results["isort"] = (0, "Skipped 1 files\n")

    assert send(edit(add_file("a.py"))) == 0
    assert capsys.readouterr().err == ""


def test_uv_that_does_not_work_is_mentioned(send, tools, hook, add_file, capsys):
    tools.results["uv"] = (127, "pyenv: uv: command not found")

    assert send(edit(add_file("a.py"))) == 0
    assert json.loads(capsys.readouterr().out) == {"systemMessage": hook.UV_MISSING}
    assert tools.used == []


def test_missing_uv_is_mentioned(send, hook, add_file, monkeypatch, capsys):
    def run(command, root):
        raise FileNotFoundError(command[0])

    monkeypatch.setattr(hook, "run", run)

    assert send(edit(add_file("a.py"))) == 0
    assert json.loads(capsys.readouterr().out) == {"systemMessage": hook.UV_MISSING}


def test_active_environment_is_not_passed_on(hook, root, monkeypatch):
    monkeypatch.setenv("VIRTUAL_ENV", "/another/environment")
    monkeypatch.setenv("KEPT", "yes")
    print_environment = "import os; print(os.getenv('VIRTUAL_ENV'), os.getenv('KEPT'))"

    result = hook.run([sys.executable, "-c", print_environment], root)

    assert result.stdout.split() == ["None", "yes"]


def test_tools_run_in_the_project(hook, root):
    result = hook.run([sys.executable, "-c", "import os; print(os.getcwd())"], root)

    assert Path(result.stdout.strip()) == root


def test_project_is_found_without_the_variable(hook, monkeypatch):
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)

    assert hook.project_root() == ROOT.resolve()


def test_settings_start_the_hook_after_edit_and_write():
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    (group,) = settings["hooks"]["PostToolUse"]
    (command,) = group["hooks"]

    assert set(group["matcher"].split("|")) == {"Edit", "Write"}
    assert command["command"] == (
        'python3 "$CLAUDE_PROJECT_DIR"/.claude/hooks/format_python.py'
    )
