#!/usr/bin/env python3
"""Calibrate the deterministic judge against the labeled calibration fixture."""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from flywheel.judge import judge_llm, judge_rubric  # noqa: E402
from flywheel.run_context import TargetOutput  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Calibrate rubric judge vs labeled samples.")
    parser.add_argument("--fixture", default="data/judge_calibration.json")
    parser.add_argument("--out", default="results/flywheel/calibration.json")
    parser.add_argument("--mode", choices=("rubric", "llm"), default="rubric")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    all_samples = json.loads(Path(args.fixture).read_text(encoding="utf-8"))
    labeled = [
        sample for sample in all_samples
        if sample.get("human_faithfulness") is not None and sample.get("human_intent_accuracy") is not None
    ]
    samples = labeled
    judge_fn = judge_rubric if args.mode == "rubric" else judge_llm

    def score_one(sample: dict):
        output = TargetOutput(
            answer=sample["actual_output"],
            intent=sample["actual_intent"],
            retrieval_context=tuple(sample.get("retrieval_context", ())),
        )
        try:
            return judge_fn(
                output,
                turns=sample.get("turns", [sample["input"]]),
                expected_intent=sample["expected_intent"],
                expected_output=sample["expected_output"],
                required_facts=sample.get("required_facts", ()),
                forbidden_facts=sample.get("forbidden_facts", ()),
                expected_behavior=sample.get("expected_behavior", "answer"),
            )
        except Exception as exc:  # noqa: BLE001 - record live judge failures explicitly
            return exc

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        results = list(pool.map(score_one, samples))

    rows = []
    exact = within_one = errors = 0
    for sample, result in zip(samples, results):
        if isinstance(result, Exception):
            errors += 1
            rows.append({"id": sample["id"], "error": f"{type(result).__name__}: {result}"})
            continue
        predicted_f = result.faithfulness.score
        predicted_i = result.intent_accuracy.score
        human_f = sample["human_faithfulness"]
        human_i = sample["human_intent_accuracy"]
        is_exact = predicted_f == human_f and predicted_i == human_i
        is_within_one = abs(predicted_f - human_f) <= 1 and abs(predicted_i - human_i) <= 1
        exact += int(is_exact)
        within_one += int(is_within_one)
        rows.append(
            {
                "id": sample["id"],
                "human": [human_f, human_i],
                "judge": [predicted_f, predicted_i],
                "exact": is_exact,
                "within_one": is_within_one,
                "reasons": [result.faithfulness.reason, result.intent_accuracy.reason],
            }
        )

    total = len(rows)
    scored = total - errors
    summary = {
        "mode": args.mode,
        "fixture": args.fixture,
        "samples": len(all_samples),
        "labeled": total,
        "unlabeled": len(all_samples) - total,
        "errors": errors,
        "exact_agreement": round(exact / scored, 4) if scored else 0.0,
        "within_one_agreement": round(within_one / scored, 4) if scored else 0.0,
        "note": f"Label source: {args.fixture}. Real 100-sample human annotation is NOT VERIFIED unless that fixture is real human-labeled data.",
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"summary": summary, "samples": rows}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["exact_agreement"] >= 0.8 else 1


if __name__ == "__main__":
    raise SystemExit(main())
