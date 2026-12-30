"""Claims made in content/articles/2026-12-31-openai-privacy-filter.md."""

import importlib
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.claim

ROOT = Path(__file__).parents[4]
CODE = ROOT / "content/code/2026-12-31-openai-privacy-filter"
NAMES = ("contexts", "evaluate", "masking")

ADDRESS, PHONE, BIRTH, NAME = "address", "phone", "date of birth", "name"


@pytest.fixture(scope="module")
def ev():
    sys.path.insert(0, str(CODE))
    dont_write_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        yield importlib.import_module("evaluate")
    finally:
        sys.dont_write_bytecode = dont_write_bytecode
        sys.path.remove(str(CODE))
        for name in NAMES:
            sys.modules.pop(name, None)


@pytest.fixture(scope="module")
def texts(ev):
    return ev.load_texts()


@pytest.fixture(scope="module")
def detections(ev):
    return ev.load_detections()


def test_size_of_the_test_sets(texts):
    messages = texts["messages"]

    assert len(messages) == 36
    assert sum(bool(truth) for _, truth in messages) == 26
    assert sum(len(truth) for _, truth in messages) == 33
    assert len(texts["contexts"]) == 240
    assert len(texts["clean"]) == 20


@pytest.mark.parametrize(
    "context, counts",
    [
        ("named before", (10, 10, 10, 10)),
        ("named after", (9, 10, 10, 10)),
        ("bot asked", (7, 8, 10, 9)),
        ("bot hinted", (5, 6, 10, 10)),
        ("not named", (5, 6, 7, 10)),
        ("alone", (6, 6, 6, 9)),
    ],
)
def test_context_table(ev, detections, context, counts):
    found = ev.count_contexts(detections["Privacy Filter"]["contexts"])

    assert tuple(found[k, context] for k in (ADDRESS, PHONE, BIRTH, NAME)) == counts


@pytest.mark.parametrize(
    "detector, counts",
    [
        ("Privacy Filter", (27, 1, 5, 4)),
        ("Presidio, defaults", (22, 6, 5, 13)),
        ("Presidio, configured", (19, 4, 10, 5)),
    ],
)
def test_messages_table(ev, texts, detections, detector, counts):
    result = ev.score_all(texts["messages"], detections[detector]["messages"])

    assert tuple(len(result[kind]) for kind in ev.KINDS) == counts


def test_mistakes_of_the_privacy_filter(ev, texts, detections):
    found = detections["Privacy Filter"]["messages"]

    result = ev.score_all(texts["messages"], found)

    assert result["partly"] == ["PRIYA RAGHUNATHAN"]
    assert result["missed"] == [
        "12 Baker Lane, Bristol BS1 4ND",
        "dimitar",
        "Grace",
        "Will",
        "May",
    ]
    assert result["false alarm"] == ["48213907", "09/28", "48213907", "7f3a9c1e-22b4"]


@pytest.mark.parametrize(
    "detector, in_context, false_alarms",
    [("Privacy Filter", 199, 3), ("Privacy Filter, higher recall", 209, 5)],
)
def test_knob_table(ev, texts, detections, detector, in_context, false_alarms):
    found = detections[detector]

    contexts = ev.score_all(texts["contexts"], found["contexts"])
    clean = ev.score_all(texts["clean"], found["clean"])

    assert len(contexts["caught"]) == in_context
    assert len(clean["false alarm"]) == false_alarms


def test_higher_recall_finds_the_address_but_not_the_names(ev, texts, detections):
    found = detections["Privacy Filter, higher recall"]["messages"]

    result = ev.score_all(texts["messages"], found)

    assert result["missed"] == ["dimitar", "Grace", "Will", "May"]
