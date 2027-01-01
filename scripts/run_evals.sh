#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

RESULTS_DIR="${RESULTS_DIR:-results/final}"
export RESULTS_DIR
export DEMO_MODE="${DEMO_MODE:-deterministic}"
export LANGFUSE_TRACING_ENABLED="${LANGFUSE_TRACING_ENABLED:-0}"
# Keep pytest temporary directories inside the repo: shared Windows temp root can be locked.
export PYTEST_ADDOPTS="${PYTEST_ADDOPTS:+$PYTEST_ADDOPTS }--basetemp=.pytest-tmp"
unset DEMO_FAULT || true
mkdir -p "$RESULTS_DIR"

echo "== offline tests =="
uv run pytest -q

echo "== target probe =="
uv run python scripts/probe_target.py

echo "== markdown links =="
uv run python scripts/check_markdown.py

echo "== deterministic scenario suite =="
uv run python scripts/run_suite.py --variant fixed --export "$RESULTS_DIR/run_export.json"

echo "== data flywheel: baseline -> fixed =="
uv run python scripts/run_flywheel.py --out-dir "$RESULTS_DIR/flywheel"

echo "== fix proposals =="
uv run python scripts/propose_fix.py \
  --report "$RESULTS_DIR/flywheel/baseline.json" \
  --out "$RESULTS_DIR/flywheel/fix_proposals.md" \
  --candidates-out "$RESULTS_DIR/flywheel/regression_candidates.json"

echo "== judge calibration =="
uv run python scripts/calibrate_judge.py --out "$RESULTS_DIR/calibration.json"

echo "== regression demo =="
uv run python scripts/prepare_regression_demo.py --out-dir "$RESULTS_DIR/regression-demo"
set +e
uv run python scripts/compare_runs.py "$RESULTS_DIR/regression-demo/baseline.json" "$RESULTS_DIR/regression-demo/faulted.json" >/dev/null
faulted_rc=$?
set -e
if [ "$faulted_rc" -ne 1 ]; then
  echo "FAIL: expected faulted regression to exit 1, got $faulted_rc"
  exit 1
fi
uv run python scripts/compare_runs.py "$RESULTS_DIR/regression-demo/baseline.json" "$RESULTS_DIR/regression-demo/reverted.json"

echo "== all demo gates passed =="
