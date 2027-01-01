#!/usr/bin/env python3
"""Create baseline, faulted, and reverted run exports for regression demos.

Default mode uses exact deterministic checks (offline gate). Pass `--judge-mode rubric|llm`
to compare runs with the LLM-as-Judge instead; `--judge-mode llm` is opt-in and calls the
live OpenCode model, so it is never part of the offline gate.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from evals.adapter import make_case_for  # noqa: E402
from evals.runner import run_suite  # noqa: E402
from evals.scenarios import all_scenarios  # noqa: E402
from flywheel.judge import judge_output  # noqa: E402


def _judge_suite(*, fault: str | None, judge_mode: str, workers: int) -> dict:
    scenarios = all_scenarios()

    def score(scenario):
        _, output = make_case_for(scenario, fault=fault, variant="fixed")
        judge = judge_output(
            output,
            turns=scenario.turns,
            expected_intent=scenario.expected_intent,
            expected_output=scenario.expected_output,
            required_facts=scenario.required_facts,
            forbidden_facts=scenario.forbidden_facts,
            expected_behavior=scenario.expected_behavior,
            mode=judge_mode,
        )
        average = round((judge.faithfulness.score + judge.intent_accuracy.score) / 10, 2)
        return {
            "id": scenario.id,
            "input": scenario.input,
            "actual_output": output.answer,
            "passed": judge.passed,
            "score": average,
            "reason": f"faithfulness={judge.faithfulness.score}; intent_accuracy={judge.intent_accuracy.score}",
            "judge": judge.as_dict(),
        }

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        rows = list(pool.map(score, scenarios))
    passed = sum(1 for row in rows if row["passed"])
    return {
        "run_id": uuid.uuid4().hex[:12],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": "deterministic",
        "variant": "fixed",
        "fault": fault,
        "judge_mode": judge_mode,
        "scenarios": rows,
        "summary": {"total": len(rows), "passed": passed, "failed": len(rows) - passed},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare regression comparison exports.")
    parser.add_argument("--out-dir", default="results/regression-demo")
    parser.add_argument(
        "--judge-mode",
        choices=("rubric", "llm"),
        default=None,
        help="Compare with the LLM-as-Judge instead of exact checks (llm is opt-in live).",
    )
    parser.add_argument("--workers", type=int, default=4, help="Judge-mode concurrency")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    candidates = (
        ("baseline", None),
        ("faulted", "retrieval_miss"),
        ("reverted", None),
    )
    for name, fault in candidates:
        target = out_dir / f"{name}.json"
        if args.judge_mode is None:
            record = run_suite(fault=fault, variant="fixed", output_path=target)
        else:
            record = _judge_suite(fault=fault, judge_mode=args.judge_mode, workers=args.workers)
            target.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        summary = record["summary"]
        print(f"{name}: {summary['passed']}/{summary['total']} passed (fault={fault}, judge_mode={args.judge_mode or 'exact'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
