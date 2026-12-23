"""MCP server. Tool code is written once; the contract variant decides what the LLM sees."""

import hashlib
import importlib
import json
import pkgutil
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastmcp import FastMCP
from fastmcp.tools import Tool, ToolResult

from smart_home_mcp import tools
from smart_home_mcp.config import ROOT, Settings, load_settings

CONTRACTS = ROOT / "contracts"


def load_contract(variant: str, name: str, contracts: Path = CONTRACTS) -> dict[str, Any]:
    """Read contracts/<variant>/<tool>.json: {"description": ..., "parameters": ...}."""
    return json.loads((contracts / variant / f"{name}.json").read_text(encoding="utf-8"))


class ContractTool(Tool):
    """A tool whose description and schema come from a contract file."""

    handler: Callable[..., dict]
    variant: str
    contract_hash: str
    call_log: Path

    async def run(self, arguments: dict[str, Any]) -> ToolResult:
        record = {
            "time": datetime.now(UTC).isoformat(),
            "variant": self.variant,
            "contract": self.contract_hash,
            "tool": self.name,
            "arguments": arguments,
        }
        try:
            result = self.handler(**arguments)
            record["result"] = result
            return ToolResult(structured_content=result)
        except Exception as error:
            record["error"] = f"{type(error).__name__}: {error}"
            raise
        finally:
            self.call_log.parent.mkdir(parents=True, exist_ok=True)
            with self.call_log.open("a", encoding="utf-8") as log:
                log.write(json.dumps(record, default=str) + "\n")


def discover_tools() -> dict[str, Callable[..., dict]]:
    """Every module in tools/ is one tool: its file name is the tool name, handle() runs it."""
    return {
        module.name: importlib.import_module(f"{tools.__name__}.{module.name}").handle
        for module in pkgutil.iter_modules(tools.__path__)
    }


def create_server(
    settings: Settings | None = None,
    handlers: dict[str, Callable[..., dict]] | None = None,
    contracts: Path = CONTRACTS,
) -> FastMCP:
    settings = settings or load_settings()
    server = FastMCP("smart-home")
    for name, handler in (discover_tools() if handlers is None else handlers).items():
        contract = load_contract(settings.variant, name, contracts)
        digest = hashlib.sha256(json.dumps(contract, sort_keys=True).encode()).hexdigest()[:12]
        server.add_tool(
            ContractTool(
                name=name,
                description=contract["description"],
                parameters=contract["parameters"],
                handler=handler,
                variant=settings.variant,
                contract_hash=digest,
                call_log=settings.call_log,
            )
        )
    return server


if __name__ == "__main__":
    create_server().run()
