"""A stand-in for POST /v1/messages, for running agent code without credentials.

Point the Agent SDK or `claude -p` at it with ANTHROPIC_BASE_URL. Each request that
offers tools gets the next reply from a script, in order. Other requests get a short
text reply, and count_tokens gets a fixed count. Every request body is appended to a
log, so you can read what the agent sent: tool results, denials, the tools offered.

The script is a JSON list of replies. A reply has "content" (text, tool_use, or
thinking blocks, as the API returns them) and a "stop_reason". The string "{cwd}"
anywhere in the script is replaced with the --cwd value, for absolute file paths.

Usage:
    python3 -I mock_messages_server.py --port 18765 --script replies.json \
        --log requests.jsonl [--cwd DIR]
"""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FALLBACK = {"content": [{"type": "text", "text": "OK"}], "stop_reason": "end_turn"}
EXHAUSTED = {
    "content": [{"type": "text", "text": "The mock script has no replies left."}],
    "stop_reason": "end_turn",
}
BLOCK_TYPES = {"text", "tool_use", "thinking"}


def load_script(text: str, cwd: str | None = None) -> list[dict]:
    """Parse and check a reply script, filling in {cwd}."""
    if cwd is not None:
        text = text.replace("{cwd}", json.dumps(cwd)[1:-1])
    replies = json.loads(text)
    if not isinstance(replies, list):
        raise ValueError("the script must be a JSON list of replies")
    for number, reply in enumerate(replies, start=1):
        if not isinstance(reply.get("stop_reason"), str):
            raise ValueError(f"reply {number} has no stop_reason")
        blocks = reply.get("content")
        if not isinstance(blocks, list) or not blocks:
            raise ValueError(f"reply {number} has no content blocks")
        for block in blocks:
            if block.get("type") not in BLOCK_TYPES:
                raise ValueError(f"reply {number} has an unsupported block: {block}")
    return replies


class Script:
    """Hands out scripted replies to the requests that offer tools."""

    def __init__(self, replies: list[dict]):
        self.replies = list(replies)
        self.used = 0

    def reply_for(self, body: dict) -> dict:
        if not body.get("tools"):
            return FALLBACK
        if self.used >= len(self.replies):
            return EXHAUSTED
        reply = self.replies[self.used]
        self.used += 1
        return reply


def full_block(block: dict) -> dict:
    """A content block with the fields a complete response carries."""
    if block["type"] == "thinking":
        return {"signature": "mock-signature", **block}
    return block


def message(reply: dict) -> dict:
    """The JSON body of a non-streaming response."""
    return {
        "id": "msg_mock",
        "type": "message",
        "role": "assistant",
        "model": "mock",
        "content": [full_block(b) for b in reply["content"]],
        "stop_reason": reply["stop_reason"],
        "stop_sequence": None,
        "usage": {"input_tokens": 100, "output_tokens": 20},
    }


def stream_events(reply: dict) -> list[dict]:
    """The server-sent events of a streaming response, in order."""
    start = {**message(reply), "content": [], "stop_reason": None}
    start["usage"] = {"input_tokens": 100, "output_tokens": 1}
    events = [{"type": "message_start", "message": start}]
    for index, block in enumerate(reply["content"]):
        kind = block["type"]
        if kind == "text":
            opening = {"type": "text", "text": ""}
            deltas = [{"type": "text_delta", "text": block["text"]}]
        elif kind == "thinking":
            opening = {"type": "thinking", "thinking": "", "signature": ""}
            deltas = [
                {"type": "thinking_delta", "thinking": block.get("thinking", "")},
                {"type": "signature_delta", "signature": "mock-signature"},
            ]
        else:
            opening = {**block, "input": {}}
            partial = json.dumps(block.get("input", {}))
            deltas = [{"type": "input_json_delta", "partial_json": partial}]
        events.append(
            {"type": "content_block_start", "index": index, "content_block": opening}
        )
        for delta in deltas:
            events.append(
                {"type": "content_block_delta", "index": index, "delta": delta}
            )
        events.append({"type": "content_block_stop", "index": index})
    events.append(
        {
            "type": "message_delta",
            "delta": {"stop_reason": reply["stop_reason"], "stop_sequence": None},
            "usage": {"output_tokens": 20},
        }
    )
    events.append({"type": "message_stop"})
    return events


def encode_sse(events: list[dict]) -> bytes:
    return "".join(
        f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events
    ).encode()


def make_handler(script: Script, log_path: Path):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, payload: bytes, content_type: str) -> None:
            self.send_response(200)
            self.send_header("content-type", content_type)
            self.send_header("content-length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_POST(self):
            length = int(self.headers.get("content-length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
            with log_path.open("a") as log:
                log.write(json.dumps({"path": self.path, "body": body}) + "\n")
            if "count_tokens" in self.path:
                payload = json.dumps({"input_tokens": 100}).encode()
                self.send(payload, "application/json")
                return
            reply = script.reply_for(body)
            if body.get("stream"):
                self.send(encode_sse(stream_events(reply)), "text/event-stream")
            else:
                self.send(json.dumps(message(reply)).encode(), "application/json")

        def do_GET(self):
            self.send_response(404)
            self.end_headers()

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--script", type=Path, required=True)
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("--cwd", help="replaces {cwd} in the script")
    args = parser.parse_args()
    script = Script(load_script(args.script.read_text(), args.cwd))
    server = ThreadingHTTPServer(
        ("127.0.0.1", args.port), make_handler(script, args.log)
    )
    print(f"Mock Messages API on http://127.0.0.1:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
