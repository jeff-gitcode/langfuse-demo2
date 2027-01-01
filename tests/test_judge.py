"""Tests for the rubric judge and calibration fixture."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from evals.adapter import make_case_for
from evals.scenarios import all_scenarios, by_id
from flywheel.judge import judge_output, judge_rubric
from flywheel.run_context import TargetOutput

ROOT = Path(__file__).resolve().parents[1]


def _judge(scenario_id: str, variant: str):
    scenario = by_id(scenario_id)
    _, output = make_case_for(scenario, variant=variant)
    return judge_output(
        output,
        turns=scenario.turns,
        expected_intent=scenario.expected_intent,
        expected_output=scenario.expected_output,
        required_facts=scenario.required_facts,
        forbidden_facts=scenario.forbidden_facts,
        expected_behavior=scenario.expected_behavior,
    )


@pytest.mark.parametrize("scenario", all_scenarios(), ids=lambda s: s.id)
def test_fixed_variant_passes_judge(scenario) -> None:
    result = _judge(scenario.id, "fixed")
    assert result.passed, result.as_dict()
    assert result.faithfulness.score >= 4
    assert result.intent_accuracy.score >= 4


@pytest.mark.parametrize("scenario_id", ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S9", "S10", "S11", "S12", "S13", "S15", "S16"])
def test_baseline_variant_fails_judge(scenario_id: str) -> None:
    result = _judge(scenario_id, "baseline")
    assert result.passed is False


def test_guard_scenario_passes_both_variants() -> None:
    assert _judge("S8", "baseline").passed
    assert _judge("S8", "fixed").passed


def test_faithfulness_flags_unsupported_claims() -> None:
    output = TargetOutput(
        answer="The shuttle leaves at 6:30; CEO approval is required, 2 copies.",
        intent="bus",
        retrieval_context=("Route: R&D Park → Headquarters — Weekday departure times: 8:00, 9:00, 13:30, 18:30.",),
    )
    result = judge_rubric(
        output,
        turns=("What time is the shuttle from R&D Park to Headquarters tomorrow?",),
        expected_intent="bus",
        expected_output="R&D Park→Headquarters shuttle tomorrow departure times: 8:00, 9:00, 13:30, 18:30.",
        required_facts=("8:00",),
    )
    assert result.faithfulness.score == 1
    assert result.passed is False


def test_calibration_fixture_agrees() -> None:
    samples = json.loads((ROOT / "data" / "judge_calibration.json").read_text(encoding="utf-8"))
    exact = 0
    for sample in samples:
        output = TargetOutput(
            answer=sample["actual_output"],
            intent=sample["actual_intent"],
            retrieval_context=tuple(sample.get("retrieval_context", ())),
        )
        result = judge_rubric(
            output,
            turns=sample.get("turns", [sample["input"]]),
            expected_intent=sample["expected_intent"],
            expected_output=sample["expected_output"],
            required_facts=sample.get("required_facts", ()),
            forbidden_facts=sample.get("forbidden_facts", ()),
            expected_behavior=sample.get("expected_behavior", "answer"),
        )
        if (
            result.faithfulness.score == sample["human_faithfulness"]
            and result.intent_accuracy.score == sample["human_intent_accuracy"]
        ):
            exact += 1
    assert exact / len(samples) >= 0.9


def test_invalid_judge_mode_raises() -> None:
    scenario = by_id("S8")
    _, output = make_case_for(scenario)
    with pytest.raises(ValueError, match="Unsupported judge mode"):
        judge_output(
            output,
            turns=scenario.turns,
            expected_intent=scenario.expected_intent,
            expected_output=scenario.expected_output,
            mode="magic",
        )


def test_rubric_penalises_conflicting_copies() -> None:
    output = TargetOutput(
        answer="An income certificate (purpose: visa) can be issued, 2 copies; it requires finance review and is completed within 3 working days.",
        intent="proof",
        retrieval_context=("Income certificate: requires finance review and is completed within 3 working days. Copies: 1 copy by default.",),
    )
    result = judge_rubric(
        output,
        turns=("I need an income certificate for a visa",),
        expected_intent="proof",
        expected_output="An income certificate (purpose: visa) can be issued, 1 copy; it requires finance review and is completed within 3 working days.",
        required_facts=("income certificate", "visa", "3 working days"),
    )
    assert result.intent_accuracy.score == 2


def test_rubric_flags_out_of_domain_answer_for_unknown_intent() -> None:
    output = TargetOutput(answer="It is sunny today.", intent="unknown", retrieval_context=None)
    result = judge_rubric(
        output,
        turns=("What's the weather like today?",),
        expected_intent="unknown",
        expected_output="I can help with employment/income certificates or shuttle schedules. Please tell me what you need.",
    )
    assert result.faithfulness.score == 1
    assert result.passed is False
