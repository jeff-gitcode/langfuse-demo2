"""Environment-driven settings for the data flywheel POC."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env", override=False)

FAULT_TO_FIX = {
    "router_misroute": "router",
    "retrieval_miss": "retrieval",
    "slot_stuck": "slots",
    "prompt_ambiguity": "prompt",
}


@dataclass(frozen=True)
class Fixes:
    """Which remediations are active. Baseline disables all four article bugs."""

    router: bool
    retrieval: bool
    slots: bool
    prompt: bool


@dataclass(frozen=True)
class Settings:
    mode: str
    results_dir: Path
    knowledge_dir: Path
    archive_dir: Path
    variant: str
    top_k: int
    thresholds: dict[str, float]
    judge_mode: str
    judge_pass_threshold: int
    trace_enabled: bool
    langfuse_public_key: str | None
    langfuse_secret_key: str | None
    langfuse_base_url: str
    opencode_api_key: str | None
    opencode_base_url: str
    opencode_model: str
    opencode_session_id: str


def _flag(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    data_env = os.getenv("POC_DATA")
    knowledge_env = os.getenv("KNOWLEDGE_DIR")
    results_env = os.getenv("RESULTS_DIR")
    default_knowledge = REPO_ROOT / "data" / "knowledge"
    return Settings(
        mode=os.getenv("DEMO_MODE", "deterministic"),
        results_dir=Path(results_env) if results_env else REPO_ROOT / "results",
        knowledge_dir=Path(knowledge_env) if knowledge_env else default_knowledge,
        archive_dir=REPO_ROOT / "data" / "archive" if data_env is None else Path(data_env),
        variant=os.getenv("AGENT_VARIANT", "fixed").strip().lower(),
        top_k=int(os.getenv("RETRIEVAL_TOP_K", "5")),
        thresholds={"faithfulness": 4.0, "intent_accuracy": 4.0},
        judge_mode=os.getenv("JUDGE_MODE", "rubric").strip().lower(),
        judge_pass_threshold=int(os.getenv("JUDGE_PASS_THRESHOLD", "4")),
        trace_enabled=_flag("LANGFUSE_TRACING_ENABLED", False),
        langfuse_public_key=os.getenv("LANGFUSE_PUBLIC_KEY") or None,
        langfuse_secret_key=os.getenv("LANGFUSE_SECRET_KEY") or None,
        langfuse_base_url=os.getenv("LANGFUSE_BASE_URL", "http://localhost:3000"),
        opencode_api_key=os.getenv("OPENCODE_API_KEY") or None,
        opencode_base_url=os.getenv(
            "OPENCODE_BASE_URL", "https://opencode.ai/inference/go/openai/v1"
        ),
        opencode_model=os.getenv("OPENCODE_MODEL", "hy4-flash"),
        opencode_session_id=os.getenv("OPENCODE_SESSION_ID", "langfuse-demo2"),
    )


def clear_settings_cache() -> None:
    get_settings.cache_clear()


def resolve_fixes(
    settings: Settings,
    *,
    variant: str | None = None,
    fault: str | None = None,
) -> Fixes:
    active = (variant or settings.variant).strip().lower()
    if active not in {"fixed", "baseline"}:
        raise ValueError(f"Unsupported variant {active!r}; expected 'fixed' or 'baseline'")
    enabled = active == "fixed"
    flags = {name: enabled for name in ("router", "retrieval", "slots", "prompt")}
    if variant is None and fault is None:
        for name in flags:
            flags[name] = _flag(f"FIX_{name.upper()}", flags[name])
    if fault in FAULT_TO_FIX:
        flags[FAULT_TO_FIX[fault]] = False
    return Fixes(**flags)
