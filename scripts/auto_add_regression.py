#!/usr/bin/env python3
"""Validate observed bad cases and append them to the regression scenario set.

A case is only accepted when the current baseline variant fails the judge and the
fixed variant passes it; rejected cases are reported and not written.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from evals.adapter import make_case_for  # noqa: E402
from evals.scenarios import Scenario, all_scenarios  # noqa: E402
from flywheel.judge import judge_output  # noqa: E402


def _to_scenario(item: dict) -> Scenario:
    return Scenario(
        id=item["id"],
        turns=tuple(item["turns"]),
        expected_output=item["expected_output"],
        expected_intent=item["expected_intent"],
        expected_behavior=item.get("expected_behavior", "answer"),
        required_facts=tuple(item.get("required_facts", ())),
        forbidden_facts=tuple(item.get("forbidden_facts", ())),
        requirement_ids=tuple(item.get("requirement_ids", ())),
        metadata=dict(item.get("metadata", {})),
    )


def _judge(scenario: Scenario, variant: str) -> bool:
    _, output = make_case_for(scenario, variant=variant)
    result = judge_output(
        output,
        turns=scenario.turns,
        expected_intent=scenario.expected_intent,
        expected_output=scenario.expected_output,
        required_facts=scenario.required_facts,
        forbidden_facts=scenario.forbidden_facts,
        expected_behavior=scenario.expected_behavior,
        mode="rubric",
    )
    return result.passed


def main() -> int:
    parser = argparse.ArgumentParser(description="Add validated observed bad cases to regression.")
    parser.add_argument("--observed", default="data/observed_bad_cases.json")
    parser.add_argument("--out", default="data/auto_scenarios.json")
    args = parser.parse_args()

    observed = json.loads(Path(args.observed).read_text(encoding="utf-8"))
    out_path = Path(args.out)
    existing = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else []
    existing_ids = {item["id"] for item in existing}
    known_ids = {scenario.id for scenario in all_scenarios()}

    added: list[str] = []
    skipped: list[str] = []
    rejected: list[str] = []
    for raw in observed:
        if raw["id"] in existing_ids or raw["id"] in known_ids:
            skipped.append(raw["id"])
            continue
        scenario = _to_scenario(raw)
        baseline_passes = _judge(scenario, "baseline")
        fixed_passes = _judge(scenario, "fixed")
        if baseline_passes or not fixed_passes:
            rejected.append(f"{raw['id']} (baseline_passes={baseline_passes}, fixed_passes={fixed_passes})")
            continue
        existing.append(raw)
        existing_ids.add(raw["id"])
        added.append(raw["id"])

    out_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"added": added, "skipped": skipped, "rejected": rejected, "total_auto": len(existing)}, ensure_ascii=False, indent=2))
    return 1 if rejected else 0


if __name__ == "__main__":
    raise SystemExit(main())
