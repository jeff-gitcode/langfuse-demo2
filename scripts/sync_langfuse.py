#!/usr/bin/env python3
"""Push the versioned judge prompt and scenario dataset to Langfuse; run an experiment."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ["LANGFUSE_TRACING_ENABLED"] = "1"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from langfuse import Langfuse  # noqa: E402
from langfuse.experiment import Evaluation  # noqa: E402

from evals.scenarios import all_scenarios, by_id  # noqa: E402
from flywheel.app import run_target  # noqa: E402
from flywheel.config import clear_settings_cache, get_settings  # noqa: E402
from flywheel.judge import JUDGE_PROMPT, JUDGE_PROMPT_VERSION, judge_rubric  # noqa: E402
from flywheel.run_context import SessionState, TargetOutput  # noqa: E402

DATASET_NAME = "hr-admin-flywheel"
PROMPT_NAME = "hr-admin-judge"


def _client() -> Langfuse:
    settings = get_settings()
    if not settings.langfuse_public_key or not settings.langfuse_secret_key:
        raise RuntimeError("LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY are required")
    return Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        base_url=settings.langfuse_base_url,
        tracing_enabled=True,
    )


def push_prompt(client: Langfuse) -> dict:
    prompt = client.create_prompt(
        name=PROMPT_NAME,
        prompt=JUDGE_PROMPT,
        labels=["production"],
        type="text",
        config={
            "prompt_version": JUDGE_PROMPT_VERSION,
            "dimensions": ["faithfulness", "intent_accuracy"],
            "scale": "1-5",
            "judge_mode": "llm",
        },
        commit_message="v3: routed intent + explicit anchors + reference-aware scaling",
    )
    return {"name": prompt.name, "version": prompt.version, "labels": ["production"]}


def push_dataset(client: Langfuse, scenarios) -> int:
    client.create_dataset(
        name=DATASET_NAME,
        description="Synthetic HR admin assistant scenarios from the data flywheel article",
        metadata={"source": "wechat article", "scenario_count": len(scenarios)},
    )
    for scenario in scenarios:
        client.create_dataset_item(
            dataset_name=DATASET_NAME,
            id=scenario.id,
            input={"turns": list(scenario.turns), "expected_intent": scenario.expected_intent},
            expected_output=scenario.expected_output,
            metadata={
                "scenario_id": scenario.id,
                "expected_behavior": scenario.expected_behavior,
                "required_facts": list(scenario.required_facts),
                "forbidden_facts": list(scenario.forbidden_facts),
                "requirement_ids": list(scenario.requirement_ids),
            },
        )
    dataset = client.get_dataset(DATASET_NAME)
    return len(dataset.items)


def run_experiment(client: Langfuse) -> dict:
    dataset = client.get_dataset(DATASET_NAME)

    def task(*, item, **kwargs):
        raw_input = item.get("input") if isinstance(item, dict) else item.input
        raw_meta = item.get("metadata") if isinstance(item, dict) else item.metadata
        meta = raw_meta if isinstance(raw_meta, dict) else {}
        scenario = by_id(meta["scenario_id"])
        session = SessionState(session_id=f"dataset-{scenario.id}")
        output = None
        for turn in scenario.turns:
            output = run_target(turn, variant="fixed", session=session)
        assert output is not None
        return {
            "scenario_id": scenario.id,
            "answer": output.answer,
            "intent": output.intent,
            "slots": dict(output.slots),
            "retrieval_context": list(output.retrieval_context or ()),
        }

    def evaluator(*, input, output, expected_output=None, metadata=None, **kwargs):
        scenario = by_id(output["scenario_id"])
        target = TargetOutput(
            answer=output["answer"],
            intent=output["intent"],
            retrieval_context=tuple(output.get("retrieval_context") or ()),
        )
        result = judge_rubric(
            target,
            turns=scenario.turns,
            expected_intent=scenario.expected_intent,
            expected_output=scenario.expected_output,
            required_facts=scenario.required_facts,
            forbidden_facts=scenario.forbidden_facts,
            expected_behavior=scenario.expected_behavior,
        )
        return [
            Evaluation(name="faithfulness", value=result.faithfulness.score, comment=result.faithfulness.reason, data_type="NUMERIC"),
            Evaluation(name="intent_accuracy", value=result.intent_accuracy.score, comment=result.intent_accuracy.reason, data_type="NUMERIC"),
            Evaluation(name="pass", value=1 if result.passed else 0, comment="rubric pass flag", data_type="NUMERIC"),
        ]

    run_name = f"fixed-rubric-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    result = client.run_experiment(
        name=DATASET_NAME,
        run_name=run_name,
        description="Fixed variant evaluated on the Langfuse dataset with the offline rubric judge",
        data=dataset.items,
        task=task,
        evaluators=[evaluator],
        metadata={"variant": "fixed", "judge": "rubric", "prompt_version": JUDGE_PROMPT_VERSION},
    )
    info = {"run_name": run_name}
    for attr in ("experiment_id", "run_id", "success", "total_items"):
        if hasattr(result, attr):
            value = getattr(result, attr)
            info[attr] = value if isinstance(value, (str, int, float, bool)) else str(value)
    item_results = getattr(result, "item_results", None)
    if item_results is not None:
        info["item_results"] = len(item_results)
        passed = 0
        for item_result in item_results:
            for evaluation in getattr(item_result, "evaluations", []) or []:
                if getattr(evaluation, "name", "") == "pass" and float(getattr(evaluation, "value", 0)) == 1.0:
                    passed += 1
        info["items_passed"] = passed
    return info


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync prompt + dataset to Langfuse and run experiment.")
    parser.add_argument("--out", default="results/live/langfuse_sync.json")
    parser.add_argument("--skip-experiment", action="store_true")
    args = parser.parse_args()

    clear_settings_cache()
    client = _client()
    scenarios = all_scenarios()
    prompt_info = push_prompt(client)
    item_count = push_dataset(client, scenarios)
    experiment_info = {} if args.skip_experiment else run_experiment(client)
    client.flush()

    payload = {
        "prompt": prompt_info,
        "dataset": {"name": DATASET_NAME, "items": item_count},
        "experiment": experiment_info,
        "scenario_count": len(scenarios),
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    ok = item_count == len(scenarios) and (args.skip_experiment or experiment_info.get("items_passed") == len(scenarios))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
