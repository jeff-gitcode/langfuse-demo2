"""Langfuse trace emission. Telemetry failures must never change the answer contract."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from .config import get_settings
from .run_context import TargetOutput, TraceStep


@lru_cache(maxsize=1)
def _get_client() -> Any | None:
    settings = get_settings()
    if not (
        settings.trace_enabled
        and settings.langfuse_public_key
        and settings.langfuse_secret_key
    ):
        return None
    try:
        from langfuse import Langfuse

        return Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            base_url=settings.langfuse_base_url,
            tracing_enabled=True,
        )
    except Exception:  # noqa: BLE001 - optional telemetry
        return None


def reset_client() -> None:
    _get_client.cache_clear()


def tracing_configured() -> bool:
    return _get_client() is not None


def emit_turn(
    *,
    steps: tuple[TraceStep, ...],
    query: str,
    output: TargetOutput,
    session_id: str,
    metadata: dict[str, Any] | None = None,
) -> str | None:
    client = _get_client()
    if client is None:
        return None
    try:
        from langfuse import propagate_attributes

        with propagate_attributes(
            session_id=session_id,
            trace_name="hr-agent-turn",
            metadata=metadata or {},
        ), client.start_as_current_observation(
            name="hr-agent-turn",
            as_type="span",
            input={"question": query},
            metadata=metadata or {},
        ) as root:
            for step in steps:
                with client.start_as_current_observation(
                    name=step.name,
                    as_type="span",
                    input=step.input,
                    output=step.output,
                    metadata=step.metadata or None,
                ):
                    pass
            root.update(
                output={
                    "answer": output.answer,
                    "intent": output.intent,
                    "slots": dict(output.slots),
                }
            )
            trace_id = client.get_current_trace_id()
        return str(trace_id) if trace_id else None
    except Exception:  # noqa: BLE001 - optional telemetry
        return None


def flush() -> None:
    client = _get_client()
    if client is not None:
        try:
            client.flush()
        except Exception:  # noqa: BLE001
            return


def create_scores(trace_id: str, scores: dict[str, tuple[float, str]]) -> bool:
    client = _get_client()
    if client is None:
        return False
    try:
        for name, (value, comment) in scores.items():
            client.create_score(
                trace_id=trace_id,
                name=name,
                value=value,
                data_type="NUMERIC",
                comment=comment,
            )
        client.flush()
        return True
    except Exception:  # noqa: BLE001
        return False


def fetch_trace(trace_id: str) -> dict[str, Any] | None:
    client = _get_client()
    if client is None:
        return None
    try:
        trace = client.api.trace.get(trace_id)
        return trace.model_dump() if hasattr(trace, "model_dump") else dict(trace)
    except Exception:  # noqa: BLE001
        return None
