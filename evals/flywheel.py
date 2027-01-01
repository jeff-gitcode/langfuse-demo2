"""The data flywheel: collect traces -> judge -> attribute -> fixed variant -> regression."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evals.adapter import make_case_for
from evals.scenarios import all_scenarios
from flywheel.attribution import attribute_failure
from flywheel.config import get_settings
from flywheel.judge import judge_output


def run_flywheel(
    *,
    variant: str,
    fault: str | None = None,
    judge_mode: str | None = None,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    mode = (judge_mode or settings.judge_mode).strip().lower()
    rows: list[dict[str, Any]] = []
    root_causes: dict[str, int] = {}
    for scenario in all_scenarios():
        case, output = make_case_for(scenario, fault=fault, variant=variant)
        judge = judge_output(
            output,
            turns=scenario.turns,
            expected_intent=scenario.expected_intent,
            expected_output=scenario.expected_output,
            required_facts=scenario.required_facts,
            forbidden_facts=scenario.forbidden_facts,
            expected_behavior=scenario.expected_behavior,
            mode=mode,
        )
        attribution = attribute_failure(
            output,
            judge,
            expected_intent=scenario.expected_intent,
            expected_output=scenario.expected_output,
            required_facts=scenario.required_facts,
            forbidden_facts=scenario.forbidden_facts,
            expected_behavior=scenario.expected_behavior,
            turns=scenario.turns,
        )
        if not judge.passed:
            root_causes[attribution.root_cause] = root_causes.get(attribution.root_cause, 0) + 1
        rows.append(
            {
                "id": scenario.id,
                "turns": list(scenario.turns),
                "expected_output": scenario.expected_output,
                "actual_output": output.answer,
                "intent": output.intent,
                "expected_intent": scenario.expected_intent,
                "tools_called": list(output.tools_called),
                "retrieval_context": list(output.retrieval_context or ()),
                "trace_id": output.trace_id,
                "judge": judge.as_dict(),
                "attribution": attribution.as_dict(),
            }
        )

    total = len(rows)
    passed = sum(1 for row in rows if row["judge"]["passed"])
    faith_avg = round(sum(row["judge"]["faithfulness"]["score"] for row in rows) / total, 2)
    intent_avg = round(sum(row["judge"]["intent_accuracy"]["score"] for row in rows) / total, 2)
    record: dict[str, Any] = {
        "flywheel_run_id": uuid.uuid4().hex[:12],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "variant": variant,
        "fault": fault,
        "judge_mode": mode,
        "scenarios": rows,
        "summary": {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(passed / total, 4),
            "avg_faithfulness": faith_avg,
            "avg_intent_accuracy": intent_avg,
            "root_cause_counts": root_causes,
        },
    }
    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return record
