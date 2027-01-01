"""Tests for slot extraction and session write-back."""

from __future__ import annotations

from flywheel.slots import extract_slots, merge_slots


def test_fixed_extracts_type_purpose_and_copies() -> None:
    slots = extract_slots("proof", "Please issue an employment certificate for a loan, 2 copies", fix_slots=True)
    assert slots["proof_type"] == "employment certificate"
    assert slots["purpose"] == "loan"
    assert slots["copies"] == 2


def test_baseline_misses_purpose() -> None:
    slots = extract_slots("proof", "I need an income certificate for a visa", fix_slots=False)
    assert slots["proof_type"] == "income certificate"
    assert slots["purpose"] is None


def test_fixed_purpose_write_back() -> None:
    first = extract_slots("proof", "I need an income certificate for a visa", fix_slots=True)
    state = merge_slots({}, first, fix_slots=True)
    second = extract_slots("proof", "For a visa", fix_slots=True)
    state = merge_slots(state, second, fix_slots=True)
    assert state["proof_type"] == "income certificate"
    assert state["purpose"] == "visa"


def test_baseline_purpose_not_persisted() -> None:
    first = extract_slots("proof", "I need an income certificate for a visa", fix_slots=False)
    state = merge_slots({}, first, fix_slots=False)
    assert state["proof_type"] == "income certificate"
    second = extract_slots("proof", "For a visa", fix_slots=False)
    state = merge_slots(state, second, fix_slots=False)
    assert state.get("purpose") is None
    assert state["proof_type"] == "income certificate"


def test_bus_slots() -> None:
    slots = extract_slots("bus", "What time is tomorrow's shuttle from Headquarters back to R&D Park?", fix_slots=True)
    assert slots == {"direction": "Headquarters→R&D Park", "date": "tomorrow"}
