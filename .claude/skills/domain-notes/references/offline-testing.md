# Testing a note's code without the live API

A note's code has to run before it's published (`.claude/rules/posts.md`). Code that calls Claude
needs credentials, and a live run spends the user's money. So check first, and ask before any live
run, even when credentials exist:

```bash
[ -n "$ANTHROPIC_API_KEY" ] && echo "key set"; ant auth status 2>/dev/null | head -5
```

Otherwise, test offline as described here, and say in the report that the live API wasn't called.
An offline run shows how the SDK builds requests and reads responses, and what your code does with
each response. It can't show what Claude would do, so write model behavior in the note as a
possibility, and mark any model output you show as scripted.

Run everything in the scratchpad with a throwaway environment, and read the versions you name in
the note from it:

```bash
env -u VIRTUAL_ENV uv run --no-project --with anthropic --with pydantic python -I harness.py
env -u VIRTUAL_ENV uv run --no-project --with anthropic python -I -c \
    'import anthropic; print(anthropic.__version__)'
```

## Messages API code: a mock transport

The Python SDK sends requests through an HTTP client, and a mock transport can answer them inside
the process. `anthropic` 2.17.0 uses `httpx2` (check with
`grep -n "^import httpx" <site-packages>/anthropic/_base_client.py`; older versions use `httpx`):

```python
import json

import anthropic
import httpx2


def message(content, stop_reason):
    return {
        "id": "msg_x", "type": "message", "role": "assistant",
        "model": "claude-opus-5-5", "content": content,
        "stop_reason": stop_reason, "stop_sequence": None,
        "usage": {"input_tokens": 10, "output_tokens": 10},
    }


replies = [message([{"type": "text", "text": "Done."}], "end_turn")]
requests = []


def handler(request):
    requests.append(json.loads(request.content))
    return httpx2.Response(200, json=replies.pop(0))


client = anthropic.Anthropic(
    api_key="test",
    http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handler)),
)
```

To test the code exactly as published:

1. Keep each of the note's code blocks in its own file.
2. Replace `anthropic.Anthropic` with a function that returns the mocked client, so the snippet's
   own `client = anthropic.Anthropic()` gets it.
3. `exec` the files, in order, into one namespace that already holds stand-ins for the reader's
   own functions (Domain 1's `get_purchase_order`, `get_deliveries`, ...).
4. Call the entry point once per path, with replies scripted for that path.

Cover the paths the note discusses, and assert on what was sent as well as what came back:

- the happy path, a failing tool, the turn cap, and a stop reason the loop doesn't expect
  (`max_tokens`)
- the same `tools` on every request
- the assistant's content sent back unchanged, thinking blocks included (script one as
  `{"type": "thinking", "thinking": "", "signature": "sig"}`)
- one `tool_result` per `tool_use`, with matching ids, and `is_error` on a failure
- that the scripted replies were all used, so the run took the path you meant

## Agent SDK and `claude -p` code: a local stand-in for the API

The Agent SDK runs the Claude Code binary it bundles, which streams requests to the Messages API.
`scripts/mock_messages_server.py` answers them: each request that offers tools gets the next reply
from a JSON script, and every request is logged. A script, with `{cwd}` filled in from `--cwd`:

```json
[
  {"content": [{"type": "tool_use", "id": "toolu_a", "name": "Bash",
                "input": {"command": "rm orders.csv", "description": "Remove orders"}}],
   "stop_reason": "tool_use"},
  {"content": [{"type": "tool_use", "id": "toolu_b", "name": "Write",
                "input": {"file_path": "{cwd}/report.md", "content": "# November\n"}}],
   "stop_reason": "tool_use"},
  {"content": [{"type": "text", "text": "Wrote report.md."}], "stop_reason": "end_turn"}
]
```

Start the server, then run the snippet from the folder it expects, pointed at the server:

```bash
SK=.claude/skills/domain-notes/scripts
python3 -I $SK/mock_messages_server.py --port 18765 --script <scratch>/replies.json \
    --log <scratch>/requests.jsonl --cwd <scratch>/run/<work dir> &
MOCK=$!
cd <scratch>/run && env -u VIRTUAL_ENV -u ANTHROPIC_AUTH_TOKEN \
    ANTHROPIC_BASE_URL=http://127.0.0.1:18765 ANTHROPIC_API_KEY=test-key \
    CLAUDE_CONFIG_DIR=<scratch>/claude-config \
    CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 DISABLE_TELEMETRY=1 \
    uv run --no-project --with claude-agent-sdk python -I <scratch>/snippet.py
kill $MOCK
```

- `CLAUDE_CONFIG_DIR` keeps the run away from the user's own `~/.claude`: their settings, hooks,
  memory, and transcripts.
- For a `claude -p` example, put the bundled binary first on `PATH`. Its folder is
  `os.path.join(os.path.dirname(claude_agent_sdk.__file__), "_bundled")`.
- The CLI really runs the tools, inside the run folder, so script only harmless commands, and use
  stand-in files there.
- Read `requests.jsonl` afterwards: the tools offered on the first request, and each `tool_result`
  with its `is_error`. In Domain 1 this showed that `disallowed_tools` hides a tool completely,
  that `dontAsk` denies an unapproved `Bash` call, and what the denial tells Claude.

## Managed Agents code

The beta event flow (agent, environment, session, events, tool confirmations) needs more code than
a five-minute note can carry, and a mock only shows that the SDK's methods exist. Unless a note is
about Managed Agents itself, describe the flow in prose and link the quickstart. If a note does show
the code, test it with a mock transport as above, and say in the report that the event flow wasn't
run.
