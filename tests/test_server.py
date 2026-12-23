import asyncio
import json

import pytest
from fastmcp import Client

from smart_home_mcp.config import VARIANTS, Settings
from smart_home_mcp.server import CONTRACTS, create_server, discover_tools


@pytest.mark.parametrize("variant", VARIANTS)
def test_llm_sees_the_contract_and_the_call_is_logged(tmp_path, variant):
    contract = {
        "description": f"{variant} description",
        "parameters": {"type": "object", "properties": {"text": {"type": "string"}}},
    }
    (tmp_path / variant).mkdir()
    (tmp_path / variant / "echo.json").write_text(json.dumps(contract), encoding="utf-8")
    log = tmp_path / "calls.jsonl"
    server = create_server(
        Settings(variant=variant, call_log=log),
        handlers={"echo": lambda text: {"text": text}},
        contracts=tmp_path,
    )

    async def run():
        async with Client(server) as client:
            return await client.list_tools(), await client.call_tool("echo", {"text": "hi"})

    listed, result = asyncio.run(run())

    assert listed[0].description == contract["description"]
    assert listed[0].input_schema["properties"] == contract["parameters"]["properties"]
    assert result.data == {"text": "hi"}
    assert json.loads(log.read_text(encoding="utf-8"))["variant"] == variant


@pytest.mark.parametrize("variant", VARIANTS)
def test_every_tool_has_a_contract(variant):
    missing = [n for n in discover_tools() if not (CONTRACTS / variant / f"{n}.json").exists()]
    assert not missing
