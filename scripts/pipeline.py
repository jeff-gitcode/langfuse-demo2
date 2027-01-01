#!/usr/bin/env python3
"""Single-entry data-flywheel pipeline: suite -> flywheel -> fixes -> calibration -> regression."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = ("suite", "flywheel", "fixes", "calibration", "regression")


def _run(script: str, args: list[str], *, expect: int = 0) -> dict:
    env = {
        **os.environ,
        "LANGFUSE_TRACING_ENABLED": os.environ.get("LANGFUSE_TRACING_ENABLED", "0"),
        "DEMO_MODE": "deterministic",
    }
    completed = subprocess.run(
        [sys.executable, script, *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    ok = completed.returncode == expect
    result = {
        "script": script,
        "args": args,
        "exit": completed.returncode,
        "expected_exit": expect,
        "ok": ok,
    }
    if not ok:
        result["stdout_tail"] = completed.stdout[-600:]
        result["stderr_tail"] = completed.stderr[-600:]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the data flywheel pipeline end to end.")
    parser.add_argument("--out-dir", default="results/pipeline")
    parser.add_argument(
        "--steps",
        default=",".join(STEPS),
        help=f"Comma-separated subset of: {', '.join(STEPS)}",
    )
    parser.add_argument("--judge-mode", choices=("rubric", "llm"), default="rubric")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    selected = [step.strip() for step in args.steps.split(",") if step.strip()]
    unknown = [step for step in selected if step not in STEPS]
    if unknown:
        print(f"unknown step(s): {unknown}; expected subset of {list(STEPS)}")
        return 2

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []

    if "suite" in selected:
        results.append(
            _run("scripts/run_suite.py", ["--variant", "fixed", "--export", str(out_dir / "run_export.json")])
        )
    if "flywheel" in selected:
        fly_args = ["--out-dir", str(out_dir / "flywheel")]
        if args.judge_mode == "llm":
            fly_args += ["--judge-mode", "llm"]
        results.append(_run("scripts/run_flywheel.py", fly_args))
    if "fixes" in selected:
        results.append(
            _run(
                "scripts/propose_fix.py",
                [
                    "--report", str(out_dir / "flywheel" / "baseline.json"),
                    "--out", str(out_dir / "flywheel" / "fix_proposals.md"),
                    "--candidates-out", str(out_dir / "flywheel" / "regression_candidates.json"),
                ],
            )
        )
    if "calibration" in selected:
        cal_args = ["--out", str(out_dir / "calibration.json")]
        if args.judge_mode == "llm":
            cal_args += ["--mode", "llm"]
        results.append(_run("scripts/calibrate_judge.py", cal_args))
    if "regression" in selected:
        regression_args = ["--out-dir", str(out_dir / "regression-demo")]
        if args.judge_mode == "llm":
            regression_args += ["--judge-mode", "llm", "--workers", str(args.workers)]
        results.append(_run("scripts/prepare_regression_demo.py", regression_args))
        baseline = str(out_dir / "regression-demo" / "baseline.json")
        faulted = str(out_dir / "regression-demo" / "faulted.json")
        reverted = str(out_dir / "regression-demo" / "reverted.json")
        results.append(_run("scripts/compare_runs.py", [baseline, faulted], expect=1))
        results.append(_run("scripts/compare_runs.py", [baseline, reverted], expect=0))

    ok = all(item["ok"] for item in results)
    summary = {
        "out_dir": str(out_dir),
        "steps": selected,
        "judge_mode": args.judge_mode,
        "results": results,
        "ok": ok,
    }
    (out_dir / "pipeline.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    if ok:
        print("== pipeline passed ==")
        return 0
    print("== pipeline failed ==")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
