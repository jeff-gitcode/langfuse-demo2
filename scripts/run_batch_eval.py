#!/usr/bin/env python3
"""Batch-evaluate real utterances (JSONL) with the HR assistant + LLM-as-Judge."""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from evals.adapter import make_case_for  # noqa: E402
from evals.scenarios import Scenario  # noqa: E402
from flywheel.attribution import attribute_failure  # noqa: E402
from flywheel.judge import judge_output  # noqa: E402


def _scenario_from_row(row: dict, index: int) -> Scenario:
    turns = row.get("turns") or ([row["input"]] if row.get("input") else None)
    if not turns:
        raise ValueError("row needs 'turns' (list) or 'input'")
    if not row.get("expected_output") or not row.get("expected_intent"):
        raise ValueError("row needs 'expected_output' and 'expected_intent'")
    return Scenario(
        id=str(row.get("id") or f"B{index:04d}"),
        turns=tuple(str(t) for t in turns),
        expected_output=str(row["expected_output"]),
        expected_intent=str(row["expected_intent"]),
        expected_behavior=str(row.get("expected_behavior", "answer")),
        required_facts=tuple(row.get("required_facts", ())),
        forbidden_facts=tuple(row.get("forbidden_facts", ())),
        requirement_ids=tuple(row.get("requirement_ids", ())),
        metadata=dict(row.get("metadata", {})),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch-evaluate utterances with the HR assistant.")
    parser.add_argument("--input", required=True, help="JSONL file of utterances with expected fields")
    parser.add_argument("--variant", choices=("fixed", "baseline"), default="fixed")
    parser.add_argument("--judge-mode", choices=("rubric", "llm"), default="rubric")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--out", default="results/batch/eval.json")
    parser.add_argument("--emit-labeling-queue", default=None)
    args = parser.parse_args()

    lines = Path(args.input).read_text(encoding="utf-8").splitlines()
    parsed: list[tuple[int, dict]] = []
    errors: list[str] = []
    for index, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        if args.limit is not None and len(parsed) >= args.limit:
            break
        try:
            parsed.append((index, json.loads(line)))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"line {index}: invalid JSON ({exc})")

    scenarios: list[Scenario] = []
    for index, row in parsed:
        try:
            scenarios.append(_scenario_from_row(row, index))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"line {index}: {exc}")

    def score(scenario: Scenario) -> dict:
        _, output = make_case_for(scenario, variant=args.variant)
        judge = judge_output(
            output,
            turns=scenario.turns,
            expected_intent=scenario.expected_intent,
            expected_output=scenario.expected_output,
            required_facts=scenario.required_facts,
            forbidden_facts=scenario.forbidden_facts,
            expected_behavior=scenario.expected_behavior,
            mode=args.judge_mode,
        )
        attribution = attribute_failure(
            output,
            judge,
            expected_intent=scenario.expected_intent,
            expected_output=scenario.expected_output,
            required_facts=scenario.required_facts,
            forbidden_facts=scenario.forbidden_facts,
            expected_behavior=scenario.expected_behavior,
            turns=scenario.turns,
        )
        return {
            "id": scenario.id,
            "turns": list(scenario.turns),
            "expected_intent": scenario.expected_intent,
            "actual_intent": output.intent,
            "expected_output": scenario.expected_output,
            "actual_output": output.answer,
            "retrieval_context": list(output.retrieval_context or ()),
            "judge": judge.as_dict(),
            "attribution": attribution.as_dict(),
        }

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        rows = list(pool.map(score, scenarios))

    total = len(rows)
    passed = sum(1 for row in rows if row["judge"]["passed"])
    causes: dict[str, int] = {}
    for row in rows:
        if not row["judge"]["passed"]:
            cause = row["attribution"]["root_cause"]
            causes[cause] = causes.get(cause, 0) + 1
    summary = {
        "source": str(args.input),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "variant": args.variant,
        "judge_mode": args.judge_mode,
        "total": total,
        "valid_rows": total,
        "errors": len(errors),
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(passed / total, 4) if total else 0.0,
        "avg_faithfulness": round(sum(r["judge"]["faithfulness"]["score"] for r in rows) / total, 2) if total else 0.0,
        "avg_intent_accuracy": round(sum(r["judge"]["intent_accuracy"]["score"] for r in rows) / total, 2) if total else 0.0,
        "root_cause_counts": causes,
        "definitions": {
            "pass": "faithfulness>=threshold and intent_accuracy>=threshold (1-5)",
            "sample_range": f"{total} rows from {args.input}",
        },
    }
    payload = {"summary": summary, "error_rows": errors, "rows": rows}
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.emit_labeling_queue:
        queue = [
            {
                "sample_id": row["id"],
                "turns": row["turns"],
                "expected_intent": row["expected_intent"],
                "expected_output": row["expected_output"],
                "actual_intent": row["actual_intent"],
                "actual_output": row["actual_output"],
                "retrieval_context": row["retrieval_context"],
                "human_faithfulness": None,
                "human_intent_accuracy": None,
                "labeler": "",
                "labeled_at": "",
                "notes": "",
            }
            for row in rows
        ]
        Path(args.emit_labeling_queue).parent.mkdir(parents=True, exist_ok=True)
        Path(args.emit_labeling_queue).write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
