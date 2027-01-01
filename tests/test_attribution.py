"""Tests for root-cause attribution on the article's four failure classes."""

from __future__ import annotations

from evals.flywheel import run_flywheel


def _baseline_by_id() -> dict[str, dict]:
    record = run_flywheel(variant="baseline", judge_mode="rubric")
    return {row["id"]: row for row in record["scenarios"]}


def test_article_four_failures_are_attributed() -> None:
    baseline = _baseline_by_id()
    assert baseline["S1"]["attribution"]["root_cause"] == "routing_error"
    assert baseline["S2"]["attribution"]["root_cause"] == "retrieval_miss"
    assert baseline["S3"]["attribution"]["root_cause"] == "slot_stuck"
    assert baseline["S4"]["attribution"]["root_cause"] == "prompt_ambiguity"
    assert baseline["S7"]["attribution"]["root_cause"] == "prompt_ambiguity"
    assert baseline["S10"]["attribution"]["root_cause"] == "slot_stuck"
    assert baseline["S11"]["attribution"]["root_cause"] == "retrieval_miss"
    assert baseline["S12"]["attribution"]["root_cause"] == "slot_stuck"
    assert baseline["S13"]["attribution"]["root_cause"] == "slot_stuck"
    assert baseline["S15"]["attribution"]["root_cause"] == "retrieval_miss"
    assert baseline["S16"]["attribution"]["root_cause"] == "retrieval_miss"


def test_passing_case_has_no_attribution() -> None:
    baseline = _baseline_by_id()
    assert baseline["S8"]["attribution"]["root_cause"] == "none"
    assert baseline["S8"]["attribution"]["is_bad_case"] is False
    assert baseline["S14"]["attribution"]["root_cause"] == "none"
    assert baseline["S14"]["attribution"]["is_bad_case"] is False


def test_fixed_variant_has_no_bad_cases() -> None:
    record = run_flywheel(variant="fixed", judge_mode="rubric")
    assert record["summary"]["failed"] == 0
    assert record["summary"]["root_cause_counts"] == {}
