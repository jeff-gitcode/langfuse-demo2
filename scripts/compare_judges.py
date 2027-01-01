#!/usr/bin/env python3
"""Compare the deterministic rubric judge with the live LLM judge on every scenario."""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from evals.adapter import make_case_for  # noqa: E402
from evals.scenarios import all_scenarios  # noqa: E402
from flywheel.judge import judge_output  # noqa: E402


def _score(task: tuple[str, object]) -> dict:
    variant, scenario = task
    _, output = make_case_for(scenario, variant=variant)
    kwargs = dict(
        turns=scenario.turns,
        expected_intent=scenario.expected_intent,
        expected_output=scenario.expected_output,
        required_facts=scenario.required_facts,
        forbidden_facts=scenario.forbidden_facts,
        expected_behavior=scenario.expected_behavior,
    )
    rubric = judge_output(output, mode="rubric", **kwargs)
    row = {
        "variant": variant,
        "id": scenario.id,
        "turns": list(scenario.turns),
        "actual_output": output.answer,
        "rubric": rubric.as_dict(),
        "llm": None,
        "llm_error": None,
    }
    try:
        llm = judge_output(output, mode="llm", **kwargs)
        row["llm"] = llm.as_dict()
    except Exception as exc:  # noqa: BLE001 - record live judge failures explicitly
        row["llm_error"] = f"{type(exc).__name__}: {exc}"
    return row


def _summary(rows: list[dict]) -> dict:
    scored = [row for row in rows if row["llm"] is not None]
    exact = within_one = pass_agree = 0
    for row in scored:
        rf, ri = row["rubric"]["faithfulness"]["score"], row["rubric"]["intent_accuracy"]["score"]
        lf, li = row["llm"]["faithfulness"]["score"], row["llm"]["intent_accuracy"]["score"]
        exact += int(rf == lf and ri == li)
        within_one += int(abs(rf - lf) <= 1 and abs(ri - li) <= 1)
        pass_agree += int(bool(row["rubric"]["passed"]) == bool(row["llm"]["passed"]))
    n = len(scored)
    return {
        "scored": n,
        "errors": len(rows) - n,
        "exact_score_agreement": round(exact / n, 4) if n else 0.0,
        "within_one_agreement": round(within_one / n, 4) if n else 0.0,
        "pass_agreement": round(pass_agree / n, 4) if n else 0.0,
        "rubric_passed": sum(1 for row in scored if row["rubric"]["passed"]),
        "llm_passed": sum(1 for row in scored if row["llm"]["passed"]),
    }


def _markdown(payload: dict) -> str:
    lines = [
        "# Rubric judge vs live LLM judge",
        "",
        "| Variant | Scored | Errors | Exact score agreement | Within-1 agreement | Pass agreement | Rubric passed | LLM passed |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for variant, summary in payload["summary"].items():
        lines.append(
            f"| {variant} | {summary['scored']} | {summary['errors']} | "
            f"{summary['exact_score_agreement']:.1%} | {summary['within_one_agreement']:.1%} | "
            f"{summary['pass_agreement']:.1%} | {summary['rubric_passed']} | {summary['llm_passed']} |"
        )
    lines += [
        "",
        "## Disagreements",
        "",
        "| Variant | ID | Rubric (F/I, pass) | LLM (F/I, pass) | LLM intent reason |",
        "|---|---|---|---|---|",
    ]
    for row in payload["rows"]:
        if row["llm"] is None:
            lines.append(f"| {row['variant']} | {row['id']} | error | - | {row['llm_error']} |")
            continue
        rubric = row["rubric"]
        llm = row["llm"]
        rubric_pair = (rubric["faithfulness"]["score"], rubric["intent_accuracy"]["score"])
        llm_pair = (llm["faithfulness"]["score"], llm["intent_accuracy"]["score"])
        if rubric_pair == llm_pair and rubric["passed"] == llm["passed"]:
            continue
        lines.append(
            f"| {row['variant']} | {row['id']} | {rubric_pair} / {rubric['passed']} | "
            f"{llm_pair} / {llm['passed']} | {llm['intent_accuracy']['reason']} |"
        )
    lines += [
        "",
        "Live judge: OpenCode Go `hy4-flash` (`JUDGE_MODE=llm`), reference-aware prompt v3.",
        "Synthetic scenarios only; production human calibration remains NOT VERIFIED.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare rubric and live LLM judges.")
    parser.add_argument("--out-dir", default="results/live")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--variants", nargs="*", default=["baseline", "fixed"])
    args = parser.parse_args()

    tasks = [(variant, scenario) for variant in args.variants for scenario in all_scenarios()]
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        rows = list(pool.map(_score, tasks))

    payload = {
        "summary": {variant: _summary([r for r in rows if r["variant"] == variant]) for variant in args.variants},
        "rows": rows,
    }
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "judge_comparison.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (out_dir / "judge_comparison.md").write_text(_markdown(payload), encoding="utf-8")
    print(json.dumps(payload["summary"], indent=2))
    return 0 if all(s["errors"] == 0 for s in payload["summary"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
