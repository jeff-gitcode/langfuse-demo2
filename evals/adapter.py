"""Adapter seam: scenarios -> real target calls -> evaluation case."""

from __future__ import annotations

from dataclasses import dataclass, field

from evals.scenarios import Scenario
from flywheel.app import run_target
from flywheel.run_context import SessionState, TargetOutput


@dataclass(frozen=True)
class EvaluationCase:
    scenario_id: str
    input: str
    turns: tuple[str, ...]
    actual_output: str
    expected_output: str
    expected_intent: str
    expected_behavior: str = "answer"
    required_facts: tuple[str, ...] = ()
    forbidden_facts: tuple[str, ...] = ()
    tools_called: tuple[str, ...] = ()
    expected_tools: tuple[str, ...] = ()
    retrieval_context: tuple[str, ...] | None = None
    context: tuple[str, ...] | None = None
    output: TargetOutput | None = field(default=None, repr=False)


def expected_tools_for(scenario: Scenario) -> tuple[str, ...]:
    if scenario.expected_intent == "unknown":
        return ("route",)
    return ("route", "retrieve_knowledge")


def make_case_for(
    scenario: Scenario,
    *,
    fault: str | None = None,
    variant: str | None = None,
) -> tuple[EvaluationCase, TargetOutput]:
    session = SessionState(session_id=f"eval-{scenario.id}")
    output: TargetOutput | None = None
    for turn in scenario.turns:
        output = run_target(turn, fault=fault, session=session, variant=variant)
    assert output is not None
    case = EvaluationCase(
        scenario_id=scenario.id,
        input=scenario.input,
        turns=scenario.turns,
        actual_output=output.answer,
        expected_output=scenario.expected_output,
        expected_intent=scenario.expected_intent,
        expected_behavior=scenario.expected_behavior,
        required_facts=scenario.required_facts,
        forbidden_facts=scenario.forbidden_facts,
        tools_called=output.tools_called,
        expected_tools=expected_tools_for(scenario),
        retrieval_context=output.retrieval_context,
        context=output.context,
        output=output,
    )
    return case, output
