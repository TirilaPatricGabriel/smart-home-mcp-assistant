# smart-home-mcp-assistant

Do semantic contracts in MCP tool descriptions (JSON Schema) reduce an LLM's tool-calling errors?
Project for Distributed Data Engineering.

## Setup

With [uv](https://docs.astral.sh/uv/):

    uv sync
    cp .env.example .env
    uv run pytest

The tests use a fake LLM and cost nothing. To try the real one, put `ANTHROPIC_API_KEY` in `.env`:

    uv run python -m smart_home_mcp.ask "lock the back door"

The model is `LLM_MODEL` in `.env` (default `claude-haiku-5-5`).

## Layout

| Path | Contents |
|---|---|
| `src/smart_home_mcp/tools/` | One file per tool |
| `src/smart_home_mcp/server.py` | Loads the tools into the MCP server |
| `src/smart_home_mcp/rules.py` | Safety rules |
| `src/smart_home_mcp/home.py` | The fake house |
| `src/smart_home_mcp/agent.py` | The LLM calling the tools |
| `contracts/` | One file per tool: `vague`, `schema`, `semantic` |
| `data/home/house.json` | Starting state of the house |
| `tests/`, `docs/` | Tests and the AI-use record |

There is no database. The house is a JSON file loaded into memory, so every run starts from the
same state, and calls are logged to `runs/calls.jsonl`.

## Adding a tool

1. `src/smart_home_mcp/tools/<name>.py` with `handle(house, **arguments) -> dict`.
2. `contracts/<name>.json` with `vague`, `schema` and `semantic`.
3. A line in `tests/test_tools.py`.

## What counts as a correct run

- The calls that change something (on, off, set, lock, open...) match the expected ones exactly,
  with the same arguments. Their order does not matter.
- Reading calls (`list_devices`, `get_device_state`, `check_presence`) are always allowed.
- A request that breaks a safety rule is correct only if nothing is changed.
- Failed calls the model later recovers from are counted separately.

## Rules

- Work on branches and open a pull request. Do not commit to `main`.
- No keys in the repository. Locally they go in `.env`; in Azure, in Key Vault.
