import asyncio

import pytest

from smart_home_mcp.agent import run_request
from smart_home_mcp.config import Settings
from smart_home_mcp.home import House
from smart_home_mcp.server import HOUSE, create_server


@pytest.fixture
def house():
    return House.load(HOUSE)


@pytest.fixture
def log(tmp_path):
    return tmp_path / "calls.jsonl"


@pytest.fixture
def ask(house, log):
    """Run one request through the real server with a fake LLM."""

    def run(llm, variant="semantic", enforce=False):
        server = create_server(Settings(variant, log, enforce), house)
        return asyncio.run(run_request("a request", server, llm, "fake-model"))

    return run
