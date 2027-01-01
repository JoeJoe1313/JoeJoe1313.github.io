"""A minimal MCP host: a user, a model, and one MCP client.

python shop_assistant.py <server URL, or a command> "<question>"

The model is any OpenAI-compatible server at MODEL. In the article:
mlx_lm.server --model mlx-community/Qwen3-4B-Instruct-2507-bf16 --temp 0
"""

import asyncio
import json
import sys

import httpx2
from mcp import Client, StdioServerParameters
from mcp.types import ElicitationCapability, ElicitResult, Implementation

MODEL = "http://127.0.0.1:8080/v1/chat/completions"


def for_the_model(tool) -> dict:
    """Rewrite an MCP tool in the format of the model's API."""
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.input_schema,
        },
    }


def allowed(tool, arguments: dict) -> bool:
    """Run read-only tools directly, and ask the user about the others."""
    if tool.annotations and tool.annotations.read_only_hint:
        return True
    return input(f"[host asks] Run {tool.name}({arguments})? [y/n] ") == "y"


async def ask_user(context, params) -> ElicitResult:
    """Show the server's question to the user, and return the answer."""
    properties = params.requested_schema["properties"]
    field, schema = next(iter(properties.items()))
    choices = "/".join(schema["enum"])
    answer = input(f"[server asks] {params.message} [{choices}] ")
    if answer not in schema["enum"]:
        return ElicitResult(action="decline")
    return ElicitResult(action="accept", content={field: answer})


async def ask_model(http, messages: list, tools: list) -> dict:
    body = {"messages": messages, "tools": tools}
    response = await http.post(MODEL, json=body)
    return response.raise_for_status().json()["choices"][0]["message"]


async def chat(client: Client, http, question: str) -> str:
    tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    offered = [for_the_model(tool) for tool in tools.values()]
    messages = [{"role": "user", "content": question}]
    while True:
        reply = await ask_model(http, messages, offered)
        messages.append(reply)
        if not reply.get("tool_calls"):
            return reply["content"]
        for call in reply["tool_calls"]:
            name = call["function"]["name"]
            arguments = json.loads(call["function"]["arguments"])
            print(f"[model proposes] {name}({arguments})")
            text = "The user refused this call."
            if allowed(tools[name], arguments):
                result = await client.call_tool(name, arguments)
                text = result.content[0].text
            print(f"[tool result] {text}")
            messages.append(
                {"role": "tool", "tool_call_id": call["id"], "content": text}
            )


async def main(server, question: str) -> None:
    client = Client(
        server,
        client_info=Implementation(name="shop-assistant", version="1.0"),
        elicitation_callback=ask_user,
        elicitation_capabilities=ElicitationCapability(),
    )
    async with client, httpx2.AsyncClient(timeout=120) as http:
        print(f"[model] {await chat(client, http, question)}")


if __name__ == "__main__":
    target, question = sys.argv[1:3]
    if not target.startswith("http"):
        command, *args = target.split()
        target = StdioServerParameters(command=command, args=args)
    asyncio.run(main(target, question))
