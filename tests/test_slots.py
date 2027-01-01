"""Tests for slot extraction and session write-back."""

from __future__ import annotations

from flywheel.slots import extract_slots, merge_slots


def test_fixed_extracts_type_purpose_and_copies() -> None:
    slots = extract_slots("proof", "帮我开个在职证明，贷款用，2份", fix_slots=True)
    assert slots["proof_type"] == "在职证明"
    assert slots["purpose"] == "贷款"
    assert slots["copies"] == 2


def test_baseline_misses_purpose() -> None:
    slots = extract_slots("proof", "开个收入证明，签证用", fix_slots=False)
    assert slots["proof_type"] == "收入证明"
    assert slots["purpose"] is None


def test_fixed_purpose_write_back() -> None:
    first = extract_slots("proof", "开个收入证明，签证用", fix_slots=True)
    state = merge_slots({}, first, fix_slots=True)
    second = extract_slots("proof", "签证啊", fix_slots=True)
    state = merge_slots(state, second, fix_slots=True)
    assert state["proof_type"] == "收入证明"
    assert state["purpose"] == "签证"


def test_baseline_purpose_not_persisted() -> None:
    first = extract_slots("proof", "开个收入证明，签证用", fix_slots=False)
    state = merge_slots({}, first, fix_slots=False)
    assert state["proof_type"] == "收入证明"
    second = extract_slots("proof", "签证啊", fix_slots=False)
    state = merge_slots(state, second, fix_slots=False)
    assert state.get("purpose") is None
    assert state["proof_type"] == "收入证明"


def test_bus_slots() -> None:
    slots = extract_slots("bus", "明天总部回研发园的班车几点", fix_slots=True)
    assert slots == {"direction": "总部→研发园", "date": "明天"}
