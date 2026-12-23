# smart-home-mcp-assistant

Do semantic contracts in MCP tool descriptions (JSON Schema) reduce an LLM's tool-calling errors?
Project for Distributed Data Engineering.

## Setup

With [uv](https://docs.astral.sh/uv/):

    uv sync
    cp .env.example .env
    uv run pytest

## Layout

| Path | Contents |
|---|---|
| `src/smart_home_mcp/` | MCP server; `tools/` has one module per tool |
| `contracts/` | Tool descriptions: `vague`, `schema`, `semantic` |
| `data/` | `raw` (not committed), `test_cases`, `home` (fake house state) |
| `runner/`, `evaluation/` | Run the experiment and score it |
| `azure/` | Data Factory and Databricks definitions |
| `docs/` | Paper and AI-use declaration |

## Adding a tool

1. `src/smart_home_mcp/tools/<name>.py` with `handle(**arguments) -> dict`.
2. `contracts/<variant>/<name>.json` for all three variants, with `description` and `parameters`.
3. `pytest` fails if a variant is missing.

## Rules

- Work on branches and open a pull request. Do not commit to `main`.
- No keys in the repository. Locally they go in `.env`; in Azure, in Key Vault.
