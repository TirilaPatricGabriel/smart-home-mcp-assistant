"""Settings read from the environment and the local .env file."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
VARIANTS = ("vague", "schema", "semantic")
DEFAULT_MODEL = "claude-haiku-5-5"


@dataclass(frozen=True)
class Settings:
    variant: str
    call_log: Path
    enforce_rules: bool = False
    model: str = DEFAULT_MODEL
    api_key: str = field(default="", repr=False)


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    variant = os.getenv("CONTRACT_VARIANT") or "vague"
    if variant not in VARIANTS:
        raise ValueError(f"CONTRACT_VARIANT must be one of {VARIANTS}, got {variant!r}")
    return Settings(
        variant=variant,
        call_log=ROOT / (os.getenv("CALL_LOG") or "runs/calls.jsonl"),
        enforce_rules=os.getenv("ENFORCE_RULES", "").lower() == "true",
        model=os.getenv("LLM_MODEL") or DEFAULT_MODEL,
        api_key=os.getenv("ANTHROPIC_API_KEY", ""),
    )
