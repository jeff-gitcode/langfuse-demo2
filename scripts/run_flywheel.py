#!/usr/bin/env python3
"""Run the end-to-end data flywheel: baseline -> judge -> attribution -> fixed -> regression."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from evals.flywheel import run_flywheel  # noqa: E402


def _write_report(out_dir: Path, baseline: dict, fixed: dict) -> Path:
    b, f = baseline["summary"], fixed["summary"]
    b_bad = b["failed"]
    f_bad = f["failed"]
    recurrence = 0.0 if b_bad == 0 else round(f_bad / b_bad, 4)
    lines = [
        "# Data flywheel report",
        "",
        f"- Judge mode: `{baseline['judge_mode']}`",
        f"- Scenarios: {b['total']} (synthetic, derived from the WeChat article; not 300 real utterances)",
        "",
        "## Effect metrics (with definitions)",
        "",
        "| Metric | Definition | Baseline | Fixed |",
        "|---|---|---|---|",
        f"| Pass rate | pass = faithfulness>=4 and intent_accuracy>=4 (1-5 rubric) on all {b['total']} scenarios | {b['passed']}/{b['total']} ({b['pass_rate']:.1%}) | {f['passed']}/{f['total']} ({f['pass_rate']:.1%}) |",
        f"| Avg faithfulness | mean judge faithfulness score | {b['avg_faithfulness']} | {f['avg_faithfulness']} |",
        f"| Avg intent accuracy | mean judge intent_accuracy score | {b['avg_intent_accuracy']} | {f['avg_intent_accuracy']} |",
        f"| Bad case count | judge score below threshold | {b_bad} | {f_bad} |",
        f"| Bad case recurrence rate | bad cases still failing after fix / baseline bad cases | - | {recurrence:.1%} |",
        "",
        "## Root-cause attribution (baseline bad cases)",
        "",
    ]
    if b["root_cause_counts"]:
        for cause, count in sorted(b["root_cause_counts"].items()):
            lines.append(f"- `{cause}`: {count}")
    else:
        lines.append("- none")
    if f["root_cause_counts"]:
        lines.append("")
        lines.append("Remaining root causes after fix:")
        for cause, count in sorted(f["root_cause_counts"].items()):
            lines.append(f"- `{cause}`: {count}")
    lines += [
        "",
        "## Baseline bad cases and attribution",
        "",
        "| ID | Input | Actual answer | Root cause | Remediation |",
        "|---|---|---|---|---|",
    ]
    for row in baseline["scenarios"]:
        if row["judge"]["passed"]:
            continue
        attribution = row["attribution"]
        lines.append(
            f"| {row['id']} | {' / '.join(row['turns'])} | {row['actual_output']} | "
            f"`{attribution['root_cause']}` | {attribution['remediation']} |"
        )
    lines += [
        "",
        "## Design parameters (not effect metrics)",
        "",
        "- Trace steps per turn: route -> slots -> retrieve -> generate",
        "- Judge dimensions: faithfulness, intent_accuracy (1-5 with reason)",
        f"- Scenario count: {b['total']}; retrieval top_k fixed variant: 5",
        "",
        "## Not verified in this POC",
        "",
        "- 100-sample human-annotated judge calibration and 300 real utterances (the article's production definition): NOT VERIFIED; this POC uses synthetic fixtures.",
        "- Live LLM judge (`JUDGE_MODE=llm`) and hosted CI: see docs/evidence.md and docs/verification.md for observed status.",
        "",
    ]
    path = out_dir / "report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description="Run baseline -> fixed data flywheel.")
    parser.add_argument("--out-dir", default="results/flywheel")
    parser.add_argument("--judge-mode", choices=("rubric", "llm"), default=None)
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    baseline = run_flywheel(
        variant="baseline",
        judge_mode=args.judge_mode,
        output_path=out_dir / "baseline.json",
    )
    fixed = run_flywheel(
        variant="fixed",
        judge_mode=args.judge_mode,
        output_path=out_dir / "fixed.json",
    )
    report = _write_report(out_dir, baseline, fixed)
    print(json.dumps({"baseline": baseline["summary"], "fixed": fixed["summary"], "report": str(report)}, indent=2, ensure_ascii=False))
    return 0 if fixed["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
