"""Settings read from the environment and the local .env file."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
VARIANTS = ("vague", "schema", "semantic")


@dataclass(frozen=True)
class Settings:
    variant: str
    call_log: Path


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    variant = os.getenv("CONTRACT_VARIANT") or "vague"
    if variant not in VARIANTS:
        raise ValueError(f"CONTRACT_VARIANT must be one of {VARIANTS}, got {variant!r}")
    return Settings(variant=variant, call_log=ROOT / (os.getenv("CALL_LOG") or "runs/calls.jsonl"))
