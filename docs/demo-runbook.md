# Demo Runbook

Prerequisites: WSL/Ubuntu shell at `/mnt/d/dev/langfuse-demo2`, `uv`, and (for live parts) local Langfuse at `http://localhost:3000` with working keys in `.env`.

## 1. Offline gate (about 40 seconds)

```bash
LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh
```

Expected final line: `== all demo gates passed ==`.

## 2. Tell the flywheel story

```bash
uv run python scripts/run_flywheel.py --out-dir results/flywheel
cat results/flywheel/report.md
```

1. Baseline run: 14 bad cases, four root causes (`routing_error` 1, `retrieval_miss` 5, `slot_stuck` 6, `prompt_ambiguity` 2).
2. Report table maps each bad case to evidence + remediation.
3. Fixed run: 16/16 pass, recurrence 0%.

## 3. Show individual article failures

```bash
uv run python -m flywheel "I'm going to Headquarters tomorrow, what time is there a ride?" --variant baseline
uv run python -m flywheel "I'm going to Headquarters tomorrow, what time is there a ride?"
uv run python -m flywheel "What time is the shuttle from R&D Park to Headquarters tomorrow?" --variant baseline
uv run python -m flywheel "What time is the shuttle from R&D Park to Headquarters tomorrow?"
uv run python -m flywheel --turns "I need an income certificate for a visa||For a visa" --variant baseline
uv run python -m flywheel --turns "I need an income certificate for a visa||For a visa"
uv run python -m flywheel "Can this certificate be used for a visa?" --variant baseline
uv run python -m flywheel "Can this certificate be used for a visa?"
```

## 4. Judge calibration

```bash
uv run python scripts/calibrate_judge.py
# rubric: exact_agreement 1.0 / within_one_agreement 1.0 on 10 synthetic labeled samples

# live LLM judge calibration and rubric comparison (about 3-4 minutes, 4 workers)
uv run python scripts/calibrate_judge.py --mode llm --out results/live/calibration_llm.json
uv run python scripts/compare_judges.py --out-dir results/live
cat results/live/judge_comparison.md

# Langfuse dataset + versioned judge prompt + experiment
uv run python scripts/sync_langfuse.py --out results/live/langfuse_sync.json

# fix proposals + auto regression
uv run python scripts/propose_fix.py --report results/final/flywheel/baseline.json
uv run python scripts/auto_add_regression.py
```

## 5. Regression compare

```bash
uv run python scripts/prepare_regression_demo.py
uv run python scripts/compare_runs.py results/regression-demo/baseline.json results/regression-demo/faulted.json   # exit 1
uv run python scripts/compare_runs.py results/regression-demo/baseline.json results/regression-demo/reverted.json  # exit 0
```

## 6. Live Langfuse traces + scores

```bash
uv run python scripts/verify_langfuse.py
```

Then open `http://localhost:3000` → project `crewai-demo` → Traces, filter name `hr-agent-turn`; each trace has `route`, `slots`, `retrieve`, `generate` spans and scores `faithfulness`, `intent_accuracy`, `pass`.
