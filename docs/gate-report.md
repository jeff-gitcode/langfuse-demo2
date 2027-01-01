# Gate Report

- **Gate command:** `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh`
- **Observed result:** exit `0`, final line `== all demo gates passed ==`
- **Environment:** WSL2, Python 3.14.4, uv 0.11.7, pytest 9.2.0, Langfuse 4.101.0 (not used in offline gate)

| Gate step | Command | Observed | Status |
|---|---|---|---|
| Offline tests | `uv run pytest -q` | 100 passed in 4.17s | PASS |
| Target probe | `uv run python scripts/probe_target.py` | 4/4 checks passed | PASS |
| Deterministic suite | `uv run python scripts/run_suite.py --variant fixed --export ...` | 15/15 passed, exit 0 | PASS |
| Flywheel baseline→fixed | `uv run python scripts/run_flywheel.py --out-dir ...` | baseline 2/15 (13 bad cases, 4 root causes), fixed 15/15 | PASS |
| Judge calibration | `uv run python scripts/calibrate_judge.py` | exact 1.0, within-one 1.0 (10 synthetic samples) | PASS |
| Regression faulted | `compare_runs.py baseline faulted` | exit 1, 5 scenario(s) regressed | PASS (expected failure) |
| Regression reverted | `compare_runs.py baseline reverted` | exit 0, `OK: no regression` | PASS |
| Live Langfuse verify | `uv run python scripts/verify_langfuse.py` | 15/15 traces confirmed with 4 spans + 3 scores | PASS (separate live run, not in offline gate) |

Open item: hosted CI execution is **NOT VERIFIED**.
