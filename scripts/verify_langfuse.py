#!/usr/bin/env python3
"""Live Langfuse verification: emit real traces + judge scores and confirm via API."""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ["LANGFUSE_TRACING_ENABLED"] = "1"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from evals.adapter import make_case_for  # noqa: E402
from evals.scenarios import all_scenarios, by_id  # noqa: E402
from flywheel.config import clear_settings_cache, get_settings  # noqa: E402
from flywheel.judge import judge_rubric  # noqa: E402
from flywheel.observability import create_scores, reset_client  # noqa: E402


def _fetch_trace(
    base_url: str, public_key: str, secret_key: str, trace_id: str, *, attempts: int = 8
) -> tuple[int, dict | None]:
    """Langfuse ingestion is async: retry the read until the trace is visible."""
    token = base64.b64encode(f"{public_key}:{secret_key}".encode()).decode()
    last: tuple[int, dict | None] = (0, None)
    for attempt in range(attempts):
        request = urllib.request.Request(
            f"{base_url.rstrip('/')}/api/public/traces/{trace_id}",
            headers={"Authorization": f"Basic {token}"},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            last = (0, {"error": str(exc), "attempt": attempt + 1})
            time.sleep(2)
    return last


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify live Langfuse trace + score emission.")
    parser.add_argument("--scenarios", nargs="*", default=None, help="Scenario IDs (default: all)")
    parser.add_argument("--out", default="results/live/langfuse_verify.json")
    args = parser.parse_args()

    clear_settings_cache()
    reset_client()
    settings = get_settings()
    if not settings.trace_enabled or not settings.langfuse_public_key or not settings.langfuse_secret_key:
        print("FAIL: Langfuse tracing is not configured (LANGFUSE_* keys missing)")
        return 1

    scenarios = [by_id(sid) for sid in args.scenarios] if args.scenarios else all_scenarios()
    rows = []
    failures = 0
    for scenario in scenarios:
        case, output = make_case_for(scenario, variant="fixed")
        judge = judge_rubric(
            output,
            turns=scenario.turns,
            expected_intent=scenario.expected_intent,
            expected_output=scenario.expected_output,
            required_facts=scenario.required_facts,
            forbidden_facts=scenario.forbidden_facts,
            expected_behavior=scenario.expected_behavior,
        )
        trace_id = output.trace_id
        scores_ok = False
        if trace_id:
            scores_ok = create_scores(
                trace_id,
                {
                    "faithfulness": (judge.faithfulness.score, judge.faithfulness.reason),
                    "intent_accuracy": (judge.intent_accuracy.score, judge.intent_accuracy.reason),
                    "pass": (1.0 if judge.passed else 0.0, "judge pass flag"),
                },
            )
        status, payload = (
            _fetch_trace(settings.langfuse_base_url, settings.langfuse_public_key, settings.langfuse_secret_key, trace_id)
            if trace_id
            else (0, None)
        )
        steps_seen: list[str] = []
        if payload:
            names = [obs.get("name") for obs in payload.get("observations", [])]
            steps_seen = [name for name in ("route", "slots", "retrieve", "generate") if name in names]
        ok = bool(trace_id) and status == 200 and scores_ok and len(steps_seen) == 4
        failures += 0 if ok else 1
        rows.append(
            {
                "scenario": scenario.id,
                "trace_id": trace_id,
                "trace_api_status": status,
                "steps_seen": steps_seen,
                "scores_ok": scores_ok,
                "judge": judge.as_dict(),
                "ok": ok,
            }
        )
        print(f"{scenario.id}: trace_id={trace_id} api={status} steps={steps_seen} scores={scores_ok} ok={ok}")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {
                "base_url": settings.langfuse_base_url,
                "scenarios": rows,
                "summary": {"total": len(rows), "failed": failures},
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"live langfuse verification: {len(rows) - failures}/{len(rows)} traces confirmed")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
