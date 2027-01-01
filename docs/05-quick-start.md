# 05 — Quick Start

```bash
uv sync

# Fixed (default) vs baseline behaviours
uv run python -m flywheel "What time is the shuttle from R&D Park to Headquarters tomorrow?"
uv run python -m flywheel "I'm going to Headquarters tomorrow, what time is there a ride?" --variant baseline
uv run python -m flywheel "I'm going to Headquarters tomorrow, what time is there a ride?"
uv run python -m flywheel --turns "I need an income certificate for a visa||For a visa" --variant baseline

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
