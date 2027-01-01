"""Unit tests for the deterministic HR admin assistant."""

from __future__ import annotations

import pytest

from flywheel.app import (
    ASK_PURPOSE_ANSWER,
    ASK_TYPE_ANSWER,
    POLICY_QUESTION_ANSWER,
    UNKNOWN_ANSWER,
    run_target,
)
from flywheel.run_context import SessionState

BUS_ANSWER = "R&D Park→Headquarters shuttle tomorrow departure times: 8:00, 9:00, 13:30, 18:30."


def test_bus_answer_ignores_archive() -> None:
    output = run_target("What time is the shuttle from R&D Park to Headquarters tomorrow?")
    assert output.answer == BUS_ANSWER
    assert output.intent == "bus"
    assert output.tools_called == ("route", "retrieve_knowledge")


def test_router_fix_handles_keyword_less_bus_question() -> None:
    output = run_target("I'm going to Headquarters tomorrow, what time is there a ride?")
    assert output.intent == "bus"
    assert "8:00" in output.answer


def test_baseline_router_misroutes_to_proof() -> None:
    output = run_target("I'm going to Headquarters tomorrow, what time is there a ride?", variant="baseline")
    assert output.intent == "proof"
    assert output.answer == "Your employment certificate application has been submitted."


def test_baseline_retrieval_returns_stale_time() -> None:
    output = run_target("What time is the shuttle from R&D Park to Headquarters tomorrow?", variant="baseline")
    assert output.answer.startswith("R&D Park→Headquarters shuttle tomorrow departure times: 7:30")


def test_fixed_proof_answer() -> None:
    output = run_target("Please issue an employment certificate for a loan, 2 copies")
    assert output.answer == (
        "An employment certificate (purpose: loan) can be issued, 2 copies; "
        "it requires department manager approval and is completed within 1 working day."
    )


def test_ambiguous_proof_asks_for_type() -> None:
    output = run_target("I need a certificate")
    assert output.answer == ASK_TYPE_ANSWER


def test_policy_question_does_not_submit_proof() -> None:
    output = run_target("Can this certificate be used for a visa?")
    assert output.answer == POLICY_QUESTION_ANSWER


def test_missing_purpose_asks_question() -> None:
    output = run_target("I need an income certificate")
    assert output.answer == ASK_PURPOSE_ANSWER


def test_multi_turn_fixed_completes_with_provided_purpose() -> None:
    session = SessionState()
    first = run_target("I need an income certificate for a visa", session=session)
    second = run_target("For a visa", session=session)
    assert first.answer == second.answer
    assert "income certificate" in second.answer and "visa" in second.answer


def test_multi_turn_baseline_slot_stuck_repeats_question() -> None:
    session = SessionState()
    first = run_target("I need an income certificate for a visa", session=session, variant="baseline")
    second = run_target("For a visa", session=session, variant="baseline")
    assert first.answer == ASK_PURPOSE_ANSWER
    assert second.answer == ASK_PURPOSE_ANSWER
    assert session.repeat_questions == 1


def test_unknown_intent_guard() -> None:
    output = run_target("What's the weather like today?")
    assert output.answer == UNKNOWN_ANSWER
    assert output.tools_called == ("route",)


def test_trace_contains_four_stages() -> None:
    output = run_target("What time is the shuttle from R&D Park to Headquarters tomorrow?")
    assert [step.name for step in output.trace] == ["route", "slots", "retrieve", "generate"]
    assert output.plan == ("route", "slots", "retrieve", "generate")
    assert output.trace_id is None  # offline: tracing disabled


def test_fault_wrong_answer() -> None:
    output = run_target("What time is the shuttle from R&D Park to Headquarters tomorrow?", fault="wrong_answer")
    assert output.answer == "Incorrect response."


def test_fault_retrieval_miss_reintroduces_bug() -> None:
    output = run_target("What time is the shuttle from R&D Park to Headquarters tomorrow?", fault="retrieval_miss")
    assert "7:30" in output.answer


def test_unknown_fault_raises() -> None:
    with pytest.raises(ValueError, match="Unknown fault"):
        run_target("What time is the shuttle from R&D Park to Headquarters tomorrow?", fault="not-a-fault")


def test_unsupported_mode_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported mode"):
        run_target("What time is the shuttle from R&D Park to Headquarters tomorrow?", mode="live")


def test_out_of_scope_purpose_transfers_to_hr() -> None:
    output = run_target("I need an employment certificate for household registration")
    assert output.answer == (
        "Certificates for household registration are not available through self-service; "
        "please contact the HR service desk."
    )


def test_empty_query_gets_capability_guard() -> None:
    output = run_target("")
    assert output.answer == UNKNOWN_ANSWER
