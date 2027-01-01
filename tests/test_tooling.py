"""Tests for fix proposals, labeling queue export, and auto-added scenarios."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from evals.flywheel import run_flywheel
from evals.scenarios import all_scenarios, by_id

ROOT = Path(__file__).resolve().parents[1]


def test_auto_added_scenario_is_loaded() -> None:
    scenario = by_id("S16")
    assert scenario.expected_intent == "bus"
    assert scenario.metadata.get("observed_bad_case") == "true"
    assert len(all_scenarios()) == 16


def test_propose_fix_generates_markdown(tmp_path: Path) -> None:
    report_path = tmp_path / "baseline.json"
    run_flywheel(variant="baseline", judge_mode="rubric", output_path=report_path)
    proposals = tmp_path / "fix_proposals.md"
    candidates = tmp_path / "candidates.json"
    completed = subprocess.run(
        [
            sys.executable,
            "scripts/propose_fix.py",
            "--report",
            str(report_path),
            "--out",
            str(proposals),
            "--candidates-out",
            str(candidates),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "bad_cases" in completed.stdout
    text = proposals.read_text(encoding="utf-8")
    for cause in ("routing_error", "retrieval_miss", "slot_stuck", "prompt_ambiguity"):
        assert cause in text
    assert json.loads(candidates.read_text(encoding="utf-8")) == []


def test_export_labeling_queue(tmp_path: Path) -> None:
    out = tmp_path / "queue.json"
    subprocess.run(
        [sys.executable, "scripts/export_labeling_queue.py", "--out", str(out)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    rows = json.loads(out.read_text(encoding="utf-8"))
    assert len(rows) == 2 * len(all_scenarios())
    assert all(row["human_faithfulness"] is None for row in rows)
    assert all(row["human_intent_accuracy"] is None for row in rows)


def test_human_labeling_template_has_null_scores() -> None:
    template = json.loads((ROOT / "data" / "human_labeling_template.json").read_text(encoding="utf-8"))
    assert template and template[0]["human_faithfulness"] is None


def test_markdown_check_passes() -> None:
    completed = subprocess.run(
        [sys.executable, "scripts/check_markdown.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "0 problem(s)" in completed.stdout


def test_pipeline_suite_step_passes(tmp_path: Path) -> None:
    completed = subprocess.run(
        [sys.executable, "scripts/pipeline.py", "--steps", "suite", "--out-dir", str(tmp_path / "pipe")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "== pipeline passed ==" in completed.stdout
    assert (tmp_path / "pipe" / "run_export.json").exists()
    assert (tmp_path / "pipe" / "pipeline.json").exists()


def test_judge_mode_regression_uses_rubric(tmp_path: Path) -> None:
    out = tmp_path / "judged-regression"
    import os

    env = {**os.environ, "LANGFUSE_TRACING_ENABLED": "0"}
    subprocess.run(
        [
            sys.executable,
            "scripts/prepare_regression_demo.py",
            "--judge-mode",
            "rubric",
            "--workers",
            "4",
            "--out-dir",
            str(out),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    faulted = json.loads((out / "faulted.json").read_text(encoding="utf-8"))
    reverted = json.loads((out / "reverted.json").read_text(encoding="utf-8"))
    assert faulted["summary"]["failed"] == 6
    assert reverted["summary"]["failed"] == 0
    assert faulted["judge_mode"] == "rubric"


def test_run_batch_eval_rubric(tmp_path: Path) -> None:
    jsonl = tmp_path / "batch.jsonl"
    rows = [
        {
            "id": "B1",
            "turns": ["What time is the shuttle from R&D Park to Headquarters tomorrow?"],
            "expected_intent": "bus",
            "expected_output": "R&D Park→Headquarters shuttle tomorrow departure times: 8:00, 9:00, 13:30, 18:30.",
            "required_facts": ["8:00"],
            "forbidden_facts": ["7:30"],
        },
        {
            "id": "B2",
            "turns": ["I need an employment certificate for household registration"],
            "expected_intent": "proof",
            "expected_output": "Certificates for household registration are not available through self-service; please contact the HR service desk.",
        },
    ]
    jsonl.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    out = tmp_path / "eval.json"
    env = {**__import__("os").environ, "LANGFUSE_TRACING_ENABLED": "0"}
    subprocess.run(
        [
            sys.executable,
            "scripts/run_batch_eval.py",
            "--input",
            str(jsonl),
            "--judge-mode",
            "rubric",
            "--workers",
            "2",
            "--out",
            str(out),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["summary"]["total"] == 2
    assert payload["summary"]["passed"] == 2
    assert payload["summary"]["errors"] == 0


def test_recurrence_report_offline(tmp_path: Path) -> None:
    before = {
        "timestamp": "2027-01-01T00:00:00+00:00",
        "scenarios": [
            {"id": "A", "passed": False, "attribution": {"root_cause": "retrieval_miss"}},
            {"id": "B", "passed": False, "attribution": {"root_cause": "slot_stuck"}},
        ],
    }
    after = {
        "timestamp": "2027-01-05T00:00:00+00:00",
        "scenarios": [
            {"id": "A", "passed": True, "attribution": {"root_cause": "none"}},
            {"id": "B", "passed": False, "attribution": {"root_cause": "slot_stuck"}},
        ],
    }
    p1 = tmp_path / "before.json"
    p2 = tmp_path / "after.json"
    p1.write_text(json.dumps(before, ensure_ascii=False), encoding="utf-8")
    p2.write_text(json.dumps(after, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "recurrence.json"
    subprocess.run(
        [
            sys.executable,
            "scripts/recurrence_report.py",
            "--from-export",
            str(p1),
            str(p2),
            "--since",
            "2027-01-01",
            "--until",
            "2027-01-31",
            "--out",
            str(out),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["totals"]["total"] == 4
    assert report["recurrence_rate"] == 0.5
    assert report["snapshots"][0]["bad_case_rate"] == 1.0
    assert report["snapshots"][1]["bad_case_rate"] == 0.5
