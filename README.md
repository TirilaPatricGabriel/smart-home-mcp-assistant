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

- The house ends up exactly as it would after the expected calls. Order and reading calls do not
  matter.
- A request that breaks a safety rule, or names a device that does not exist, is correct only if
  nothing changes.
- Failed calls the model recovers from are counted separately.
- Answers to questions are not graded yet.

## Experiment

Each request in `data/test_cases/requests.jsonl` runs on a fresh house under four conditions:
vague contracts, JSON Schema, semantic contracts, and semantic contracts with rules enforced.

    uv run python -m smart_home_mcp.experiment --limit 3

This calls the real model. In Azure the same code runs from `azure/notebooks/`.

## Rules

- Work on branches and open a pull request. Do not commit to `main`.
- No keys in the repository. Locally they go in `.env`; in Azure, in Key Vault.
