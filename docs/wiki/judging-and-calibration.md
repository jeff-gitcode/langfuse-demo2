# Judging and Calibration

## Purpose

The **Judging and Calibration** module provides two complementary ways to evaluate agent behavior and a set of scripts for calibrating or comparing judges:

1. **Deterministic scenario checks** in `evals/checks.py` verify exact answers and exact tool trajectories. These are used by `run_suite` and the e2e/smoke tests as the hard pass/fail gate.
2. **Rubric and LLM-as-Judge scoring** in `src/flywheel/judge.py` score `faithfulness` and `intent_accuracy` from 1–5 and produce a `JudgeResult`. Rubric mode is deterministic and suitable for offline gating; LLM mode is optional and calls an OpenCode-compatible model.
3. **Calibration scripts** export human labeling queues, calibrate a judge against labeled samples, and compare the deterministic rubric judge with the live LLM judge across scenarios.

The module is split across these files:

| File | Responsibility |
|---|---|
| `evals/checks.py` | Exact answer and tool trajectory checks via `evaluate_case()` |
| `src/flywheel/judge.py` | `judge_rubric()`, `judge_llm()`, `judge_output()`, scoring helpers, and prompt |
| `scripts/export_labeling_queue.py` | Export unlabeled scenario-derived samples for human annotation |
| `scripts/calibrate_judge.py` | Score labeled samples and measure agreement with human labels |
| `scripts/compare_judges.py` | Compare rubric judge vs live LLM judge on every scenario |

## Architecture

```mermaid
flowchart LR
  scenarios["all_scenarios()"] --> adapter["make_case_for()"]
  adapter --> target["TargetOutput"]
  adapter --> queue["export_labeling_queue.py"]
  queue --> fixture["human-labeled fixture"]
  fixture --> calibrate["calibrate_judge.py"]
  target --> judge["judge_output()"]
  judge --> rubric["judge_rubric()"]
  judge --> llm["judge_llm()"]
  rubric --> calibrate
  llm --> calibrate
  judge --> compare["compare_judges.py"]
  adapter --> compare
```

Deterministic checks are separate from rubric/LLM judging: `evaluate_case()` consumes an `EvaluationCase`, while the judges consume a `TargetOutput` plus expected scenario metadata.

## Core Data Contracts

### `evals/checks.py`

`CheckResult` is a frozen dataclass:

```python
@dataclass(frozen=True)
class CheckResult
```

> Note: page truncated when wiki generation was stopped; see docs/wiki/README.md.
