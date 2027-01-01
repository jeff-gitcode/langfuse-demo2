"""Tests for intent routing, including the article's keyword-less bus question."""

from __future__ import annotations

from flywheel.router import classify


def test_bus_keyword_routes_bus() -> None:
    assert classify("明天研发园到总部的班车几点", fix_router=False)["intent"] == "bus"


def test_location_time_without_bus_keyword_needs_few_shot_rule() -> None:
    query = "我明天去总部开会，几点有车"
    assert classify(query, fix_router=False)["intent"] == "proof"  # baseline misroute
    fixed = classify(query, fix_router=True)
    assert fixed["intent"] == "bus"
    assert fixed["matched_rule"] == "few_shot_location_time_rule"


def test_proof_routes_proof() -> None:
    assert classify("开个收入证明，签证用", fix_router=True)["intent"] == "proof"


def test_unknown_intent() -> None:
    assert classify("今天天气怎么样", fix_router=True)["intent"] == "unknown"
