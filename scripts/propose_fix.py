#!/usr/bin/env python3
"""Turn flywheel bad cases + attribution into concrete, reviewable fix proposals."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from evals.scenarios import all_scenarios  # noqa: E402

SUGGESTIONS = {
    "routing_error": [
        "Add few-shot examples / regex rules to the fixed router in `src/flywheel/router.py` so keyword-less questions route to the right intent.",
        "Add the user utterances below to the few-shot set and rerun regression.",
    ],
    "retrieval_miss": [
        "Update `data/knowledge/` to the latest version and make sure archived files never enter the live index.",
        "Add alias mappings in `src/flywheel/tools.py::ALIASES`; raise `RETRIEVAL_TOP_K` if needed.",
        "Check that retrieved chunks contain the expected facts and no stale facts.",
    ],
    "slot_stuck": [
        "Write user-provided slots back into the session in `src/flywheel/slots.py::merge_slots`; never re-ask filled slots.",
        "Multi-turn test: each slot is asked at most once.",
    ],
    "prompt_ambiguity": [
        "Tighten the system prompt / generation branch: clarify type and purpose when information is incomplete; policy questions get a policy answer without submitting an application.",
    ],
    "answer_mismatch": [
        "Manually review the case, add it to the evaluation set, and inspect the generation template.",
    ],
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate fix proposals from flywheel baseline report.")
    parser.add_argument("--report", default="results/final/flywheel/baseline.json")
    parser.add_argument("--out", default="results/final/flywheel/fix_proposals.md")
    parser.add_argument("--candidates-out", default="results/final/flywheel/regression_candidates.json")
    args = parser.parse_args()

    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    known_ids = {scenario.id for scenario in all_scenarios()}
    grouped: dict[str, list[dict]] = defaultdict(list)
    candidates: list[dict] = []

    for row in report["scenarios"]:
        if row["judge"]["passed"]:
            continue
        attribution = row["attribution"]
        cause = attribution["root_cause"]
        grouped[cause].append(row)
        if row["id"] not in known_ids:
            candidates.append(
                {
                    "id": row["id"],
                    "turns": row["turns"],
                    "expected_output": row["expected_output"],
                    "expected_intent": row["expected_intent"],
                    "required_facts": [],
                    "forbidden_facts": [],
                    "expected_behavior": "answer",
                    "requirement_ids": [],
                    "metadata": {"source": "regression_candidate", "root_cause": cause},
                }
            )

    lines = [
        "# Fix proposals",
        "",
        f"- Source report: `{args.report}`",
        f"- Variant: `{report.get('variant')}` · judge: `{report.get('judge_mode')}`",
        f"- Bad cases: {sum(len(v) for v in grouped.values())} / {report['summary']['total']}",
        "",
    ]
    for cause in ("routing_error", "retrieval_miss", "slot_stuck", "prompt_ambiguity", "answer_mismatch"):
        rows = grouped.get(cause)
        if not rows:
            continue
        lines += [f"## {cause} ({len(rows)} case(s))", "", "**Suggested changes**", ""]
        lines += [f"- {line}" for line in SUGGESTIONS[cause]]
        lines += ["", "**Cases and evidence**", "", "| ID | Input | Evidence |", "|---|---|---|"]
        for row in rows:
            lines.append(f"| {row['id']} | {' / '.join(row['turns'])} | {row['attribution']['evidence']} |")
        lines += ["", "**Concrete regression inputs to keep**", ""]
        for row in rows:
            lines.append(f"- `{row['id']}`: {row['turns']} → expected `{row['expected_output']}`")
        lines.append("")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    Path(args.candidates_out).write_text(
        json.dumps(candidates, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "bad_cases": sum(len(v) for v in grouped.values()),
        "root_causes": {k: len(v) for k, v in grouped.items()},
        "proposals": str(out_path),
        "regression_candidates": len(candidates),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
