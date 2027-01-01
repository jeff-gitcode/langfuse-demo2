"""Tests for intent routing, including the article's keyword-less shuttle question."""

from __future__ import annotations

from flywheel.router import classify


def test_bus_keyword_routes_bus() -> None:
    assert classify("What time is the shuttle from R&D Park to Headquarters tomorrow?", fix_router=False)["intent"] == "bus"


def test_location_time_without_bus_keyword_needs_few_shot_rule() -> None:
    query = "I'm going to Headquarters tomorrow, what time is there a ride?"
    assert classify(query, fix_router=False)["intent"] == "proof"  # baseline misroute
    fixed = classify(query, fix_router=True)
    assert fixed["intent"] == "bus"
    assert fixed["matched_rule"] == "few_shot_location_time_rule"


def test_proof_routes_proof() -> None:
    assert classify("I need an income certificate for a visa", fix_router=True)["intent"] == "proof"


def test_unknown_intent() -> None:
    assert classify("What's the weather like today?", fix_router=True)["intent"] == "unknown"
