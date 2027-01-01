# Verification

## Commands and results

| Command | Exit | Observed |
|---|---|---|
| `uv run pytest -q` | 0 | 81 passed |
| `uv run python scripts/probe_target.py` | 0 | target probe: 4/4 checks passed |
| `uv run python scripts/run_suite.py --variant fixed` | 0 | 9/9 scenarios passed |
| `uv run python scripts/run_flywheel.py --out-dir results/flywheel` | 0 | baseline 1/9 → fixed 9/9; 4 root causes attributed |
| `uv run python scripts/calibrate_judge.py` | 0 | exact agreement 1.0, within-one 1.0 |
| `uv run python scripts/prepare_regression_demo.py` | 0 | baseline 9/9, faulted 6/9, reverted 9/9 |
| `uv run python scripts/compare_runs.py .../baseline.json .../faulted.json` | 1 | 3 scenario(s) regressed |
| `uv run python scripts/compare_runs.py .../baseline.json .../reverted.json` | 0 | OK: no regression |
| `uv run python scripts/verify_langfuse.py` | 0 | 9/9 traces confirmed (4 spans, 3 scores each) |
| `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh` | 0 | == all demo gates passed == |

## Negative controls and failure tests

- `fault=wrong_answer`: canned answer fails S1 check and judge (`tests/test_app.py`, `evals/test_e2e.py`).
- `fault=retrieval_miss`: reintroduces stale archive ranking; S1, S2, S6 fail (`tests/test_flywheel.py`).
- `variant=baseline`: S1–S7 and S9 fail the judge with the four article root causes; S8 guard passes (`tests/test_attribution.py`, `tests/test_flywheel.py`).
- Unknown fault, unsupported mode, unsupported judge mode, unsupported variant all raise `ValueError` (tests in `tests/test_app.py`, `tests/test_config.py`, `tests/test_judge.py`).

## Offline vs live boundary

- Offline default: `LANGFUSE_TRACING_ENABLED=0`, `JUDGE_MODE=rubric`; no network needed; tracing errors fail open (`observability.py` returns `None`).
- Live: `.env` holds local Langfuse + OpenCode credentials (gitignored); live verification is opt-in.

## NOT VERIFIED

- Real human-annotated calibration (100 samples) and real utterance evaluation (300).
- Full live LLM judge suite and host CI run.
- Article's two-week production measurement windows.
