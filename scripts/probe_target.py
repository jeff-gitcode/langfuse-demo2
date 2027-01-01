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
        "bus route without shuttle keyword",
        "I'm going to Headquarters tomorrow, what time is there a ride?",
        "R&D Park→Headquarters shuttle tomorrow departure times: 8:00, 9:00, 13:30, 18:30.",
        ("route", "retrieve_knowledge"),
    ),
    (
        "bus timetable latest version",
        "What time is the shuttle from R&D Park to Headquarters tomorrow?",
        "R&D Park→Headquarters shuttle tomorrow departure times: 8:00, 9:00, 13:30, 18:30.",
        ("route", "retrieve_knowledge"),
    ),
    (
        "proof answer with slots",
        "Please issue an employment certificate for a loan, 2 copies",
        "An employment certificate (purpose: loan) can be issued, 2 copies; it requires department manager approval and is completed within 1 working day.",
        ("route", "retrieve_knowledge"),
    ),
    (
        "unknown intent guard",
        "What's the weather like today?",
        "I can help with employment/income certificates or shuttle schedules. Please tell me what you need.",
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
