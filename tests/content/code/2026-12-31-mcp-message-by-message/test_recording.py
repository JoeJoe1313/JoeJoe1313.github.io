"""Claims made in content/articles/2026-12-31-mcp-message-by-message.md."""

import json
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.claim

SLUG = "2026-12-31-mcp-message-by-message"
ROOT = Path(__file__).parents[4]
CODE = ROOT / "content/code" / SLUG
ARTICLE = (ROOT / f"content/articles/{SLUG}.md").read_text()
RECORDING = json.loads((CODE / "recording.json").read_text())
NEW, OLD = "new, shared key", "old, sticky sessions"


def requests(setup):
    bodies = [e["request_body"] for e in RECORDING[setup]["exchanges"]]
    return [json.loads(body) for body in bodies if body]


def replies(setup):
    """Every message the server sent, from JSON bodies and event streams."""
    messages = []
    for exchange in RECORDING[setup]["exchanges"]:
        for line in exchange["response_body"].splitlines():
            text = line.removeprefix("data: ")
            if text.startswith("{"):
                messages.append(json.loads(text))
    return messages


def tools(setup):
    listed = [r["result"] for r in replies(setup) if "tools" in r.get("result", {})]
    return {tool["name"]: tool for tool in listed[0]["tools"]}


def contains(whole, part):
    """Whether part is whole with keys left out and long strings shortened."""
    if isinstance(part, dict):
        return isinstance(whole, dict) and all(
            key in whole and contains(whole[key], value) for key, value in part.items()
        )
    if isinstance(part, list):
        return (
            isinstance(whole, list)
            and len(whole) == len(part)
            and all(map(contains, whole, part))
        )
    if isinstance(part, str) and "..." in part:
        return isinstance(whole, str) and whole.startswith(part.split("...")[0])
    return whole == part


@pytest.mark.parametrize(
    "setup, cancel, order, count",
    [
        ("old, round robin", "Session not found", "processing", 7),
        ("old, sticky sessions", "ok", "cancelled", 8),
        ("old, no sessions", "Cannot send 'elicitation/create'", "processing", 5),
        ("new, no shared key", "Invalid or expired requestState", "processing", 5),
        ("new, shared key", "ok", "cancelled", 5),
    ],
)
def test_table_of_the_five_setups(setup, cancel, order, count):
    run = RECORDING[setup]
    listed = "Session not found" if setup == "old, round robin" else "ok"

    assert run["outcome"]["tools/list"] == listed
    assert run["outcome"]["get_order"] == "ok"
    assert run["outcome"]["cancel_order"].startswith(cancel)
    assert run["order"] == order
    assert len(run["exchanges"]) == count


@pytest.mark.parametrize(
    "setup, copies",
    [
        ("old, round robin", "ABABABA"),
        ("old, sticky sessions", "AAAAAAAA"),
        ("new, no shared key", "ABABA"),
        ("new, shared key", "ABABA"),
    ],
)
def test_which_copy_gets_each_request(setup, copies):
    assert "".join(e["copy"] for e in RECORDING[setup]["exchanges"]) == copies


def test_five_requests_of_the_new_protocol():
    calls = [(r["id"], r["method"], r["params"].get("name")) for r in requests(NEW)]

    assert calls == [
        (1, "server/discover", None),
        (2, "tools/list", None),
        (3, "tools/call", "get_order"),
        (4, "tools/call", "cancel_order"),
        (5, "tools/call", "cancel_order"),
    ]


def test_four_of_eight_old_requests_only_manage_the_connection():
    exchanges = RECORDING[OLD]["exchanges"]
    methods = [json.loads(e["request_body"] or "{}").get("method") for e in exchanges]
    managing = [
        exchange["method"] != "POST" or "initialize" in (method or "")
        for exchange, method in zip(exchanges, methods)
    ]

    assert managing == [True, True, True, False, False, False, False, True]


def test_the_model_never_sees_the_refund_parameter():
    schema = tools(NEW)["cancel_order"]["inputSchema"]

    assert list(schema["properties"]) == ["order_id"]


def test_the_request_state_comes_back_unchanged():
    question = replies(NEW)[3]["result"]
    retry = requests(NEW)[4]["params"]

    assert question["resultType"] == "input_required"
    assert retry["requestState"] == question["requestState"]
    assert len(retry["requestState"]) == 353


def test_sizes_of_the_messages():
    def size(setup):
        exchanges = RECORDING[setup]["exchanges"]
        return sum(len(e["request_body"].encode()) for e in exchanges)

    metas = [r["params"]["_meta"] for r in requests(NEW)]
    repeated = 5 * len(json.dumps(metas[0], separators=(",", ":")))

    assert (size(NEW), size(OLD)) == (1964, 588)
    assert all(meta == metas[0] for meta in metas)
    assert repeated / size(NEW) == pytest.approx(0.5, abs=0.02)


@pytest.mark.parametrize("block", re.findall(r"```json\n(.*?)```", ARTICLE, re.S))
def test_json_in_the_article_was_recorded(block):
    recorded = [m for s in (NEW, OLD) for m in requests(s) + replies(s)]
    recorded += tools(NEW).values()

    assert any(contains(message, json.loads(block)) for message in recorded)


def test_the_interactive_figure_replays_the_recording():
    page = (CODE / "conversation.html").read_text()
    data = re.search(r'id="recording">(.*?)</script>', page, re.S).group(1)

    assert json.loads(data) == RECORDING
