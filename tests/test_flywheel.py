"""Tests for the end-to-end data flywheel pipeline."""

from __future__ import annotations

from evals.flywheel import run_flywheel


def test_flywheel_improves_baseline_to_fixed() -> None:
    baseline = run_flywheel(variant="baseline", judge_mode="rubric")
    fixed = run_flywheel(variant="fixed", judge_mode="rubric")
    assert baseline["summary"]["failed"] == 14
    assert fixed["summary"]["failed"] == 0
    assert fixed["summary"]["pass_rate"] == 1.0
    assert set(baseline["summary"]["root_cause_counts"]) == {
        "routing_error",
        "retrieval_miss",
        "slot_stuck",
        "prompt_ambiguity",
    }
    assert fixed["summary"]["avg_faithfulness"] >= baseline["summary"]["avg_faithfulness"]


def test_flywheel_fault_retrieval_miss_fails_bus_cases() -> None:
    record = run_flywheel(variant="fixed", fault="retrieval_miss", judge_mode="rubric")
    failed_ids = {row["id"] for row in record["scenarios"] if not row["judge"]["passed"]}
    assert failed_ids == {"S1", "S2", "S6", "S11", "S15", "S16"}
    assert record["summary"]["root_cause_counts"] == {"retrieval_miss": 6}
