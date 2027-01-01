#!/usr/bin/env python3
"""Export an unlabeled queue for human judge calibration (real utterances or scenarios)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from evals.adapter import make_case_for  # noqa: E402
from evals.scenarios import all_scenarios  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Export human labeling queue.")
    parser.add_argument("--variants", nargs="*", default=["fixed", "baseline"])
    parser.add_argument("--out", default="results/human/labeling_queue.json")
    args = parser.parse_args()

    rows = []
    for variant in args.variants:
        for scenario in all_scenarios():
            _, output = make_case_for(scenario, variant=variant)
            rows.append(
                {
                    "sample_id": f"{variant}-{scenario.id}",
                    "turns": list(scenario.turns),
                    "expected_intent": scenario.expected_intent,
                    "expected_output": scenario.expected_output,
                    "expected_behavior": scenario.expected_behavior,
                    "required_facts": list(scenario.required_facts),
                    "forbidden_facts": list(scenario.forbidden_facts),
                    "actual_intent": output.intent,
                    "actual_output": output.answer,
                    "retrieval_context": list(output.retrieval_context or ()),
                    "human_faithfulness": None,
                    "human_intent_accuracy": None,
                    "labeler": "",
                    "labeled_at": "",
                    "notes": "",
                }
            )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"rows": len(rows), "out": str(out_path), "note": "Fill human_* 1-5 scores, then pass this file to calibrate_judge.py --fixture"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
