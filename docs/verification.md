# Verification

## Commands and results

| Command | Exit | Observed |
|---|---|---|
| `uv run pytest -q` | 0 | 100 passed |
| `uv run python scripts/probe_target.py` | 0 | target probe: 4/4 checks passed |
| `uv run python scripts/run_suite.py --variant fixed` | 0 | 15/15 scenarios passed |
| `uv run python scripts/run_flywheel.py --out-dir results/flywheel` | 0 | baseline 2/15 → fixed 15/15; 13 bad cases across 4 root causes |
| `uv run python scripts/calibrate_judge.py` | 0 | exact agreement 1.0, within-one 1.0 |
| `uv run python scripts/prepare_regression_demo.py` | 0 | baseline 15/15, faulted 10/15, reverted 15/15 |
| `uv run python scripts/compare_runs.py .../baseline.json .../faulted.json` | 1 | 5 scenario(s) regressed |
| `uv run python scripts/compare_runs.py .../baseline.json .../reverted.json` | 0 | OK: no regression |
| `uv run python scripts/verify_langfuse.py` | 0 | 15/15 traces confirmed (4 spans, 3 scores each) |
| `uv run python scripts/calibrate_judge.py --mode llm` | 0 | prompt v3: exact 0.9, 0 errors (v2: 0.33, 1 error) |
| `uv run python scripts/compare_judges.py` | 0 | 30/30 exact score agreement; pass agreement 1.0 |
| `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh` | 0 | == all demo gates passed == |

## Negative controls and failure tests

- `fault=wrong_answer`: canned answer fails S1 check and judge (`tests/test_app.py`, `evals/test_e2e.py`).
- `fault=retrieval_miss`: reintroduces stale archive ranking; S1, S2, S6, S11, S15 fail (`tests/test_flywheel.py`).
- `variant=baseline`: 13 of 15 scenarios fail the judge with the four article root causes; S8 and S14 guards pass (`tests/test_attribution.py`, `tests/test_flywheel.py`).
- Unknown fault, unsupported mode, unsupported judge mode, unsupported variant all raise `ValueError` (tests in `tests/test_app.py`, `tests/test_config.py`, `tests/test_judge.py`).

## Offline vs live boundary

- Offline default: `LANGFUSE_TRACING_ENABLED=0`, `JUDGE_MODE=rubric`; no network needed; tracing errors fail open (`observability.py` returns `None`).
- Live: `.env` holds local Langfuse + OpenCode credentials (gitignored); live verification is opt-in.

## NOT VERIFIED

- Real human-annotated calibration (100 samples) and real utterance evaluation (300).
- Regression compare driven by the live LLM judge and host CI run.
- Article's two-week production measurement windows.
