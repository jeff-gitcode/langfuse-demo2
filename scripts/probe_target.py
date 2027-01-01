#!/usr/bin/env python3
"""Readiness probe for the deterministic HR admin assistant (fixed variant)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from flywheel.app import run_target  # noqa: E402

CHECKS = (
    (
        "bus route without 班车 keyword",
        "我明天去总部开会，几点有车",
        "研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。",
        ("route", "retrieve_knowledge"),
    ),
    (
        "bus timetable latest version",
        "明天研发园到总部的班车几点",
        "研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。",
        ("route", "retrieve_knowledge"),
    ),
    (
        "proof answer with slots",
        "帮我开个在职证明，贷款用，2份",
        "可以开具在职证明（贷款用），2份；需部门主管审批，1 个工作日内办结。",
        ("route", "retrieve_knowledge"),
    ),
    (
        "unknown intent guard",
        "今天天气怎么样",
        "我可以帮您办理在职/收入证明，或查询班车时刻，请说明需求。",
        ("route",),
    ),
)


def main() -> int:
    failures: list[str] = []
    for name, query, expected_answer, expected_tools in CHECKS:
        output = run_target(query)
        if output.answer != expected_answer:
            failures.append(f"{name}: answer expected {expected_answer!r}, got {output.answer!r}")
        if tuple(output.tools_called) != tuple(expected_tools):
            failures.append(
                f"{name}: tools expected {list(expected_tools)!r}, got {list(output.tools_called)!r}"
            )

    passed = len(CHECKS) - len(failures)
    print(f"target probe: {passed}/{len(CHECKS)} checks passed")
    for failure in failures:
        print(f"FAIL {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
