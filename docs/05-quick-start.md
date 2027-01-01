# 05 — Quick Start

```bash
uv sync

# Fixed (default) vs baseline behaviours
uv run python -m flywheel "明天研发园到总部的班车几点"
uv run python -m flywheel "我明天去总部开会，几点有车" --variant baseline
uv run python -m flywheel "我明天去总部开会，几点有车"
uv run python -m flywheel --turns "开个收入证明，签证用||签证啊" --variant baseline

# Flywheel report: baseline -> fixed with attribution
uv run python scripts/run_flywheel.py --out-dir results/flywheel
cat results/flywheel/report.md

# Full offline gate
LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh

# Fix proposals and auto regression intake
uv run python scripts/propose_fix.py --report results/final/flywheel/baseline.json
uv run python scripts/auto_add_regression.py

# Judge calibration (rubric, then optional live)
uv run python scripts/calibrate_judge.py
uv run python scripts/calibrate_judge.py --mode llm --out results/live/calibration_llm.json
uv run python scripts/compare_judges.py --out-dir results/live

# Live Langfuse verification + prompt/dataset/experiment sync (needs .env + running server)
uv run python scripts/verify_langfuse.py
uv run python scripts/sync_langfuse.py --out results/live/langfuse_sync.json
```

Detailed walkthrough: [demo-runbook.md](demo-runbook.md).
