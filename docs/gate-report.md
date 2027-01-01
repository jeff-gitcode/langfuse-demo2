# Gate Report

- **Gate command:** `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh`
- **Observed result:** exit `0`, final line `== all demo gates passed ==`
- **Environment:** WSL2, Python 3.14.4, uv 0.11.7, pytest 9.2.0, Langfuse 4.101.0 (not used in offline gate)

| Gate step | Command | Observed | Status |
|---|---|---|---|
| Offline tests | `uv run pytest -q` | 114 passed | PASS |
| Target probe | `uv run python scripts/probe_target.py` | 4/4 checks passed | PASS |
| Markdown links | `uv run python scripts/check_markdown.py` | 59 files checked, 3 pack copies skipped, 0 problems | PASS |
| Deterministic suite | `uv run python scripts/run_suite.py --variant fixed --export ...` | 16/16 passed, exit 0 | PASS |
| Flywheel baseline→fixed | `uv run python scripts/run_flywheel.py --out-dir ...` | baseline 2/16 (14 bad cases, 4 root causes), fixed 16/16 | PASS |
| Fix proposals | `uv run python scripts/propose_fix.py --report .../baseline.json` | 14 bad cases grouped into 4 root causes; proposals written | PASS |
| Judge calibration | `uv run python scripts/calibrate_judge.py` | exact 1.0, within-one 1.0 (30 synthetic samples) | PASS |
| Regression faulted | `compare_runs.py baseline faulted` | exit 1, 6 scenario(s) regressed | PASS (expected failure) |
| Regression reverted | `compare_runs.py baseline reverted` | exit 0, `OK: no regression` | PASS |
| Pipeline entry | `uv run python scripts/pipeline.py --out-dir results/pipeline` | `== pipeline passed ==` (7 sub-steps) | PASS (separate run) |
| Live Langfuse verify | `uv run python scripts/verify_langfuse.py` | 16/16 traces confirmed with 4 spans + 3 scores | PASS (separate live run) |
| Langfuse prompt/dataset/experiment | `uv run python scripts/sync_langfuse.py` | prompt v1, dataset 16 items, experiment 16/16 passed | PASS (separate live run) |
| Live-LLM regression | `prepare_regression_demo.py --judge-mode llm` | baseline 16/16, faulted 10/16 (6 regressed, exit 1), reverted 16/16 (exit 0) | PASS (separate live run) |
| Hosted CI | GitHub Actions | runs `53142076396` on `89c6bb8` (English), `53133867976` on `c651fa0`, `53129458947`, `53126872624`, `53125467597`: success | PASS |
| GitNexus analysis | `gitnexus analyze .` | 1,301 nodes / 1,761 edges / 26 clusters / 31 flows; English wiki: 10 module pages + overview + curated index | PASS |

Open items: real human-labeled calibration is **NOT VERIFIED**; see `docs/gap-analysis.md`.
