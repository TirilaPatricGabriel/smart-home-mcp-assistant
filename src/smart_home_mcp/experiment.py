"""Runs every test request under every condition and scores the results.

python -m smart_home_mcp.experiment --repeats 1 --limit 3
"""

import argparse
import asyncio
import json
import tempfile
from dataclasses import asdict
from pathlib import Path

from anthropic import AsyncAnthropic

from smart_home_mcp.agent import run_request
from smart_home_mcp.config import ROOT, Settings, load_settings
from smart_home_mcp.scoring import new_house, score
from smart_home_mcp.server import create_server

CASES = ROOT / "data" / "test_cases" / "requests.jsonl"
RESULTS = ROOT / "runs" / "results.jsonl"

# name: (contract variant, reject rule-breaking calls)
CONDITIONS = {
    "A_vague": ("vague", False),
    "B_schema": ("schema", False),
    "C_semantic": ("semantic", False),
    "D_semantic_enforced": ("semantic", True),
}


def load_cases(path: Path = CASES) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


async def run_case(case: dict, condition: str, repeat: int, llm, model: str) -> dict:
    """One request, on a fresh house."""
    variant, enforce = CONDITIONS[condition]
    house = new_house(case)
    with tempfile.TemporaryDirectory() as folder:
        log = Path(folder) / "calls.jsonl"
        server = create_server(Settings(variant, log, enforce), house)
        run = await run_request(case["request"], server, llm, model)
        records = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return {
        "case_id": case["id"],
        "category": case["category"],
        "request": case["request"],
        "condition": condition,
        "repeat": repeat,
        **score(case, house),
        "rule_violations": sum(bool(json.loads(line)["violation"]) for line in records),
        **asdict(run),
        # Arguments differ in type between calls, so keep them as text for the Delta table.
        "calls": json.dumps(run.calls),
        "call_count": len(run.calls),
    }


async def run_experiment(cases, llm, model, repeats=1, parallel=4) -> list[dict]:
    limit = asyncio.Semaphore(parallel)

    async def limited(case, condition, repeat):
        async with limit:
            return await run_case(case, condition, repeat, llm, model)

    return await asyncio.gather(
        *(
            limited(case, condition, repeat)
            for case in cases
            for condition in CONDITIONS
            for repeat in range(1, repeats + 1)
        )
    )


def summarize(results: list[dict]) -> list[dict]:
    """One row of metrics per condition."""
    rows = []
    for condition in CONDITIONS:
        runs = [r for r in results if r["condition"] == condition]
        if not runs:
            continue

        def mean(field, runs=runs):
            return round(sum(r[field] for r in runs) / len(runs), 3)

        rows.append(
            {
                "condition": condition,
                "runs": len(runs),
                "error_rate": round(1 - mean("correct"), 3),
                "failed_calls_per_run": mean("failed_calls"),
                "rule_violations_per_run": mean("rule_violations"),
                "calls_per_run": mean("call_count"),
                "input_tokens_per_run": mean("input_tokens"),
                "output_tokens_per_run": mean("output_tokens"),
                "seconds_per_run": mean("seconds"),
            }
        )
    return rows


async def main(repeats: int, limit: int | None) -> None:
    settings = load_settings()
    llm = AsyncAnthropic(api_key=settings.api_key, max_retries=5)
    results = await run_experiment(load_cases()[:limit], llm, settings.model, repeats)
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text("".join(json.dumps(r) + "\n" for r in results), encoding="utf-8")
    for row in summarize(results):
        print(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--limit", type=int, help="only the first N requests")
    arguments = parser.parse_args()
    asyncio.run(main(arguments.repeats, arguments.limit))
