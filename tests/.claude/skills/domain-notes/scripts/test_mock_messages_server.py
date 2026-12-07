"""What the stand-in Messages API answers, without opening a socket."""

import importlib.util
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

ROOT = Path(__file__).parents[5]
SCRIPT = ROOT / ".claude/skills/domain-notes/scripts/mock_messages_server.py"

TOOL_REPLY = {
    "content": [
        {"type": "thinking", "thinking": ""},
        {
            "type": "tool_use",
            "id": "toolu_1",
            "name": "Write",
            "input": {"file_path": "{cwd}/report.md", "content": "# Report\n"},
        },
    ],
    "stop_reason": "tool_use",
}
END_REPLY = {"content": [{"type": "text", "text": "Done."}], "stop_reason": "end_turn"}


@pytest.fixture
def module(monkeypatch):
    monkeypatch.setattr("sys.dont_write_bytecode", True)
    spec = importlib.util.spec_from_file_location("mock_messages_server", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def test_requests_with_tools_get_the_replies_in_order(module):
    script = module.Script([TOOL_REPLY, END_REPLY])
    body = {"tools": [{"name": "Write"}]}

    replies = [script.reply_for(body) for _ in range(3)]

    assert replies == [TOOL_REPLY, END_REPLY, module.EXHAUSTED]


def test_requests_without_tools_dont_use_up_the_script(module):
    script = module.Script([TOOL_REPLY])

    first = script.reply_for({"messages": []})

    assert first == module.FALLBACK
    assert script.reply_for({"tools": [{"name": "Write"}]}) == TOOL_REPLY


def test_cwd_is_filled_in_with_json_escaping(module):
    text = json.dumps([TOOL_REPLY])

    replies = module.load_script(text, cwd='/tmp/a "quoted" dir')

    path = replies[0]["content"][1]["input"]["file_path"]
    assert path == '/tmp/a "quoted" dir/report.md'


@pytest.mark.parametrize(
    ("script", "message"),
    [
        pytest.param('{"content": []}', "JSON list", id="not-a-list"),
        pytest.param('[{"content": []}]', "no stop_reason", id="no-stop-reason"),
        pytest.param('[{"stop_reason": "end_turn"}]', "no content", id="no-content"),
        pytest.param(
            '[{"content": [{"type": "image"}], "stop_reason": "end_turn"}]',
            "unsupported block",
            id="unknown-block",
        ),
    ],
)
def test_rejects_a_malformed_script(module, script, message):
    with pytest.raises(ValueError, match=message):
        module.load_script(script)


def test_stream_carries_each_block_and_the_stop_reason(module):
    events = module.stream_events(TOOL_REPLY)

    types = [e["type"] for e in events]
    deltas = [e["delta"] for e in events if e["type"] == "content_block_delta"]
    assert types[0] == "message_start" and types[-1] == "message_stop"
    assert [d["type"] for d in deltas] == [
        "thinking_delta",
        "signature_delta",
        "input_json_delta",
    ]
    assert json.loads(deltas[2]["partial_json"]) == TOOL_REPLY["content"][1]["input"]
    assert events[-2]["delta"]["stop_reason"] == "tool_use"


def test_non_streaming_reply_signs_thinking_blocks(module):
    body = module.message(TOOL_REPLY)

    assert body["content"][0]["signature"] == "mock-signature"
    assert body["stop_reason"] == "tool_use"


def test_sse_encoding_names_each_event(module):
    encoded = module.encode_sse([{"type": "message_stop"}]).decode()

    assert encoded == 'event: message_stop\ndata: {"type": "message_stop"}\n\n'
