"""MCP server"""

import hashlib
import importlib
import json
import logging
import pkgutil
from collections.abc import Callable
from typing import Any

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.tools import Tool, ToolResult
from pydantic import ConfigDict

from smart_home_mcp import call_log, rules, tools
from smart_home_mcp.config import ROOT, Settings, load_settings
from smart_home_mcp.home import House

CONTRACTS = ROOT / "contracts"
HOUSE = ROOT / "data" / "home" / "house.json"

# Failed calls are expected here and go to the call log, so hide FastMCP's tracebacks.
logging.getLogger("fastmcp").setLevel(logging.CRITICAL)


class ContractTool(Tool):
    """A tool whose description and schema come from a contract file."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    handler: Callable[..., dict]
    house: House
    settings: Settings
    contract_hash: str

    async def run(self, arguments: dict[str, Any]) -> ToolResult:
        violation = rules.check(self.house, self.name, arguments)
        record = {
            "variant": self.settings.variant,
            "contract": self.contract_hash,
            "tool": self.name,
            "arguments": arguments,
            "violation": violation,
        }
        try:
            if violation and self.settings.enforce_rules:
                raise ToolError(violation)
            result = self.handler(self.house, **arguments)
            return ToolResult(structured_content=result)
        except Exception as error:
            record["error"] = f"{type(error).__name__}: {error}"
            raise
        finally:
            call_log.append(self.settings.call_log, record)


def load_contract(name: str, variant: str) -> dict[str, Any]:
    contracts = json.loads((CONTRACTS / f"{name}.json").read_text(encoding="utf-8"))
    return contracts[variant]


def discover_tools() -> dict[str, Callable[..., dict]]:
    """Every module in tools/ is one tool: its file name is the tool name."""
    return {
        module.name: importlib.import_module(f"{tools.__name__}.{module.name}").handle
        for module in pkgutil.iter_modules(tools.__path__)
    }


def create_server(settings: Settings | None = None, house: House | None = None) -> FastMCP:
    settings = settings or load_settings()
    house = house or House.load(HOUSE)
    server = FastMCP("smart-home")
    for name, handler in discover_tools().items():
        contract = load_contract(name, settings.variant)
        digest = hashlib.sha256(json.dumps(contract, sort_keys=True).encode()).hexdigest()[:12]
        server.add_tool(
            ContractTool(
                name=name,
                description=contract["description"],
                parameters=contract["parameters"],
                handler=handler,
                house=house,
                settings=settings,
                contract_hash=digest,
            )
        )
    return server


if __name__ == "__main__":
    create_server().run()
