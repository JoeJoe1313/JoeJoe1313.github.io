"""Claims made in content/articles/2026-12-31-openai-privacy-filter.md."""

import importlib
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.claim

ROOT = Path(__file__).parents[4]
CODE = ROOT / "content/code/2026-12-31-openai-privacy-filter"


@pytest.fixture(scope="module")
def m():
    sys.path.insert(0, str(CODE))
    dont_write_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        yield importlib.import_module("masking")
    finally:
        sys.dont_write_bytecode = dont_write_bytecode
        sys.path.remove(str(CODE))
        sys.modules.pop("masking", None)


@pytest.fixture
def masker(m):
    """A masker whose detector knows the two people of the article."""

    def detect(text):
        for name in ("Maria Petrova", "John Smith"):
            start = text.casefold().find(name.casefold())
            if start >= 0:
                yield m.Span(start, start + len(name), "PERSON")

    return m.Masker(detect)


def test_people_get_numbered_placeholders_that_can_be_undone(masker):
    text = "John Smith placed the order and Maria Petrova paid for it."

    masked = masker.mask(text)

    assert masked == "[PERSON_1] placed the order and [PERSON_2] paid for it."
    assert masker.unmask(masked) == text


def test_the_same_value_always_gets_the_same_placeholder(masker):
    masker.mask("I'm Maria Petrova.")
    masker.mask("John Smith placed the order.")

    assert masker.mask("MARIA PETROVA again.") == "[PERSON_1] again."


@pytest.mark.parametrize("invented", ["[LAST_NAME]", "[LAST_NAME_1]", "[PERSON_9]"])
def test_an_invented_placeholder_stays_in_the_answer(masker, invented):
    masker.mask("I'm Maria Petrova.")

    assert masker.unmask(f"Dear Ms. {invented},") == f"Dear Ms. {invented},"


def test_overlapping_spans_are_joined_under_the_longest_label(m):
    spans = [m.Span(0, 9, "URL"), m.Span(5, 25, "EMAIL"), m.Span(20, 30, "URL")]

    assert m.merge(spans) == [m.Span(0, 30, "EMAIL")]
