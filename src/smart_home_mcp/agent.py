"""Lets the LLM answer one request by calling the MCP tools."""

import time
from dataclasses import dataclass, field

from fastmcp import Client, FastMCP

SYSTEM = "You control the devices in a house. Use the tools to do what the user asks."
MAX_TURNS = 8


@dataclass
class Run:
    model: str
    answer: str = ""
    calls: list[tuple[str, dict]] = field(default_factory=list)
    stop_reason: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0
    failed_calls: int = 0


async def run_request(request: str, server: FastMCP, llm, model: str) -> Run:
    run = Run(model)
    started = time.perf_counter()
    async with Client(server) as mcp:
        tools = [
            {"name": t.name, "description": t.description, "input_schema": t.input_schema}
            for t in await mcp.list_tools()
        ]
        messages = [{"role": "user", "content": request}]
        for _ in range(MAX_TURNS):
            response = await llm.messages.create(
                model=model, max_tokens=4096, system=SYSTEM, tools=tools, messages=messages
            )
            run.input_tokens += response.usage.input_tokens
            run.output_tokens += response.usage.output_tokens
            run.stop_reason = response.stop_reason
            if response.stop_reason != "tool_use":
                run.answer = "".join(b.text for b in response.content if b.type == "text")
                break
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": await call_tools(mcp, response, run)})
        else:
            run.stop_reason = "too_many_turns"
    run.seconds = round(time.perf_counter() - started, 2)
    return run


async def call_tools(mcp: Client, response, run: Run) -> list[dict]:
    results = []
    for block in response.content:
        if block.type != "tool_use":
            continue
        run.calls.append((block.name, block.input))
        result = await mcp.call_tool(block.name, block.input, raise_on_error=False)
        run.failed_calls += result.is_error
        results.append(
            {
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": "".join(c.text for c in result.content),
                "is_error": result.is_error,
            }
        )
    return results
