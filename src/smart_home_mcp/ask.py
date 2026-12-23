"""Try one request with the real LLM: python -m smart_home_mcp.ask "lock the back door" """

import asyncio
import sys
from dataclasses import asdict

from anthropic import AsyncAnthropic

from smart_home_mcp import call_log
from smart_home_mcp.agent import run_request
from smart_home_mcp.config import load_settings
from smart_home_mcp.server import create_server


async def main(request: str) -> None:
    settings = load_settings()
    llm = AsyncAnthropic(api_key=settings.api_key)
    run = await run_request(request, create_server(settings), llm, settings.model)
    record = {"request": request, "variant": settings.variant, **asdict(run)}
    call_log.append(settings.call_log.with_name("requests.jsonl"), record)
    for tool, arguments in run.calls:
        print(f"-> {tool} {arguments}")
    print(run.answer)
    print(f"({run.input_tokens} + {run.output_tokens} tokens, {run.seconds} s)")


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:])))
