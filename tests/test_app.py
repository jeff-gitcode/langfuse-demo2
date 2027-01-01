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


def test_bus_answer_ignores_archive() -> None:
    output = run_target("明天研发园到总部的班车几点")
    assert output.answer == "研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。"
    assert output.intent == "bus"
    assert output.tools_called == ("route", "retrieve_knowledge")


def test_router_fix_handles_keyword_less_bus_question() -> None:
    output = run_target("我明天去总部开会，几点有车")
    assert output.intent == "bus"
    assert "8:00" in output.answer


def test_baseline_router_misroutes_to_proof() -> None:
    output = run_target("我明天去总部开会，几点有车", variant="baseline")
    assert output.intent == "proof"
    assert output.answer == "已为您提交在职证明申请。"


def test_baseline_retrieval_returns_stale_time() -> None:
    output = run_target("明天研发园到总部的班车几点", variant="baseline")
    assert output.answer.startswith("研发园→总部班车明天发车时间：7:30")


def test_fixed_proof_answer() -> None:
    output = run_target("帮我开个在职证明，贷款用，2份")
    assert output.answer == "可以开具在职证明（贷款用），2份；需部门主管审批，1 个工作日内办结。"


def test_ambiguous_proof_asks_for_type() -> None:
    output = run_target("开个证明")
    assert output.answer == ASK_TYPE_ANSWER


def test_policy_question_does_not_submit_proof() -> None:
    output = run_target("我这个证明能用来办签证吗")
    assert output.answer == POLICY_QUESTION_ANSWER


def test_missing_purpose_asks_question() -> None:
    output = run_target("开个收入证明")
    assert output.answer == ASK_PURPOSE_ANSWER


def test_multi_turn_fixed_completes_with_provided_purpose() -> None:
    session = SessionState()
    first = run_target("开个收入证明，签证用", session=session)
    second = run_target("签证啊", session=session)
    assert first.answer == second.answer
    assert "收入证明" in second.answer and "签证" in second.answer


def test_multi_turn_baseline_slot_stuck_repeats_question() -> None:
    session = SessionState()
    first = run_target("开个收入证明，签证用", session=session, variant="baseline")
    second = run_target("签证啊", session=session, variant="baseline")
    assert first.answer == ASK_PURPOSE_ANSWER
    assert second.answer == ASK_PURPOSE_ANSWER
    assert session.repeat_questions == 1


def test_unknown_intent_guard() -> None:
    output = run_target("今天天气怎么样")
    assert output.answer == UNKNOWN_ANSWER
    assert output.tools_called == ("route",)


def test_trace_contains_four_stages() -> None:
    output = run_target("明天研发园到总部的班车几点")
    assert [step.name for step in output.trace] == ["route", "slots", "retrieve", "generate"]
    assert output.plan == ("route", "slots", "retrieve", "generate")
    assert output.trace_id is None  # offline: tracing disabled


def test_fault_wrong_answer() -> None:
    output = run_target("明天研发园到总部的班车几点", fault="wrong_answer")
    assert output.answer == "Incorrect response."


def test_fault_retrieval_miss_reintroduces_bug() -> None:
    output = run_target("明天研发园到总部的班车几点", fault="retrieval_miss")
    assert "7:30" in output.answer


def test_unknown_fault_raises() -> None:
    with pytest.raises(ValueError, match="Unknown fault"):
        run_target("明天研发园到总部的班车几点", fault="not-a-fault")


def test_unsupported_mode_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported mode"):
        run_target("明天研发园到总部的班车几点", mode="live")


def test_out_of_scope_purpose_transfers_to_hr() -> None:
    output = run_target("开个在职证明，落户用")
    assert output.answer == "落户用途的证明不在自助办理范围，请转 HR 人工服务台。"


def test_empty_query_gets_capability_guard() -> None:
    output = run_target("")
    assert output.answer == UNKNOWN_ANSWER
