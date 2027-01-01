"""Shared run/output/trace records for app, adapter, judge, and runner."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TraceStep:
    """One observable step of the agent pipeline."""

    name: str
    input: dict[str, Any] = field(default_factory=dict)
    output: dict[str, Any] = field(default_factory=dict)
    latency_ms: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TargetOutput:
    answer: str
    tools_called: tuple[str, ...] = ()
    retrieval_context: tuple[str, ...] | None = None
    context: tuple[str, ...] | None = None
    plan: tuple[str, ...] | None = None
    run_id: str | None = None
    trace_id: str | None = None
    trace: tuple[TraceStep, ...] = ()
    intent: str | None = None
    slots: dict[str, Any] = field(default_factory=dict)


@dataclass
class SessionState:
    """Multi-turn conversation state: slots are written back turn by turn."""

    session_id: str = "default"
    turn: int = 0
    intent: str | None = None
    slots: dict[str, Any] = field(default_factory=dict)
    history: list[str] = field(default_factory=list)
    last_question: str | None = None
    repeat_questions: int = 0
    clarification_count: int = 0


@dataclass
class RunRecord:
    scenario_id: str
    input: str
    output: TargetOutput
    passed: bool | None = None
    score: float | None = None
    reason: str = ""
    metadata: dict[str, str] = field(default_factory=dict)
