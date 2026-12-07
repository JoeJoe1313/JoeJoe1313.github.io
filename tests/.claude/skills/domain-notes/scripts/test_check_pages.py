"""Which measurements of a built page count as problems."""

import importlib.util
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

ROOT = Path(__file__).parents[5]
SCRIPT = ROOT / ".claude/skills/domain-notes/scripts/check_pages.py"

CLEAN = {
    "pageWidth": 1300,
    "pres": [[687, 687]],
    "figures": [{"offCenter": 0.5, "imgWidth": 687, "capWidth": 687, "figWidth": 687}],
    "split": [],
}


@pytest.fixture
def problems(monkeypatch):
    monkeypatch.setattr("sys.dont_write_bytecode", True)
    spec = importlib.util.spec_from_file_location("check_pages", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded.problems


def test_a_clean_page_has_no_problems(problems):
    assert problems(1300, CLEAN) == []


def test_reports_a_page_that_scrolls_sideways(problems):
    found = problems(500, {**CLEAN, "pageWidth": 640, "pres": []})

    assert found == ["page scrolls sideways (640px wide)"]


def test_wide_code_counts_only_at_desktop_width(problems):
    measured = {**CLEAN, "pageWidth": 500, "pres": [[684, 460]]}

    assert problems(500, measured) == []
    assert problems(1300, {**CLEAN, "pres": [[700, 687]]}) == [
        "code block 1 is 13px too wide"
    ]


@pytest.mark.parametrize(
    ("figure", "expected"),
    [
        pytest.param({"offCenter": 9.4}, "figure 1 is 9px off center", id="off-center"),
        pytest.param(
            {"capWidth": 760, "imgWidth": 460},
            "figure 1's caption is wider than its image",
            id="wide-caption",
        ),
    ],
)
def test_reports_figure_layout(problems, figure, expected):
    measured = {**CLEAN, "figures": [{**CLEAN["figures"][0], **figure}]}

    assert problems(1300, measured) == [expected]


def test_lists_each_split_word_once(problems):
    measured = {**CLEAN, "split": ["management", "Enforcement", "management"]}

    assert problems(1300, measured) == [
        "words split in table cells: Enforcement, management"
    ]
