# Verification

## Commands and results

| Command | Exit | Observed |
|---|---|---|
| `uv run pytest -q` | 0 | 114 passed |
| `uv run python scripts/probe_target.py` | 0 | target probe: 4/4 checks passed |
| `uv run python scripts/check_markdown.py` | 0 | 58 files checked, 3 `docs/pack/` copies skipped, 0 problems |
| `uv run python scripts/run_suite.py --variant fixed` | 0 | 16/16 scenarios passed |
| `uv run python scripts/run_flywheel.py --out-dir results/flywheel` | 0 | baseline 2/16 → fixed 16/16; 14 bad cases across 4 root causes |
| `uv run python scripts/propose_fix.py --report .../baseline.json` | 0 | fix_proposals.md (14 cases) + 0 new regression candidates |
| `uv run python scripts/auto_add_regression.py` | 0 | S16 validated (baseline fails, fixed passes) and appended |
| `uv run python scripts/calibrate_judge.py` | 0 | rubric exact 1.0, within-one 1.0 (30 synthetic samples) |
| `uv run python scripts/prepare_regression_demo.py` | 0 | baseline 16/16, faulted 10/16, reverted 16/16 |
| `uv run python scripts/compare_runs.py .../baseline.json .../faulted.json` | 1 | 6 scenario(s) regressed |
| `uv run python scripts/compare_runs.py .../baseline.json .../reverted.json` | 0 | OK: no regression |
| `uv run python scripts/pipeline.py --out-dir results/pipeline` | 0 | `== pipeline passed ==` (suite, flywheel, fixes, calibration, regression) |
| `uv run python scripts/verify_langfuse.py` | 0 | 16/16 traces confirmed (4 spans, 3 scores each) |
| `uv run python scripts/calibrate_judge.py --mode llm` | 0 | prompt v3 + label reviews (English fixture): exact 0.8667 (26/30), within-1 0.9, 0 errors; residuals C12/C18/C26/C29 |
| `uv run python scripts/compare_judges.py` | 0 | baseline 87.5% exact / 100% within-1 / 100% pass; fixed 100% exact |
| `uv run python scripts/sync_langfuse.py` | 0 | prompt `hr-admin-judge` v2; dataset 16 items; experiment `fixed-rubric-20270101T124931Z` 16/16 passed |
| `uv run python scripts/prepare_regression_demo.py --judge-mode llm --workers 4` | 0 | baseline 16/16, faulted 10/16, reverted 16/16 |
| `compare_runs.py .../regression-llm/faulted.json` | 1 | 6 scenario(s) regressed |
| `compare_runs.py .../regression-llm/reverted.json` | 0 | OK: no regression |
| `gitnexus analyze .` | 0 | 1,301 nodes / 1,761 edges / 26 clusters / 31 flows (English tree) |
| GitHub Actions runs `53142076396`, `53133867976`, `53129458947`, `53126872624` | 0 (job success) | `offline` job success on `89c6bb8` (English), `c651fa0`, `c233280`, `252e41a` (earlier `53125467597` on `185c885`) |
| `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh` | 0 | == all demo gates passed == |

## Negative controls and failure tests

- `fault=wrong_answer`: canned answer fails S1 check and judge (`tests/test_app.py`, `evals/test_e2e.py`).
- `fault=retrieval_miss`: reintroduces stale archive ranking; S1, S2, S6, S11, S15, S16 fail (`tests/test_flywheel.py`, rubric + live judge regression runs).
- `variant=baseline`: 14 of 16 scenarios fail the judge with the four article root causes; S8 and S14 guards pass (`tests/test_attribution.py`, `tests/test_flywheel.py`).
- Unknown fault, unsupported mode, unsupported judge mode, unsupported variant all raise `ValueError` (tests in `tests/test_app.py`, `tests/test_config.py`, `tests/test_judge.py`).
- Judge rule tests: duration conflict, copies conflict, unknown-intent unfounded answer (`tests/test_judge.py`).

## Offline vs live boundary

- Offline default: `LANGFUSE_TRACING_ENABLED=0`, `JUDGE_MODE=rubric`; no network needed; tracing errors fail open (`observability.py` returns `None`).
- Live: `.env` holds local Langfuse + OpenCode credentials (gitignored); live verification/regression/calibration are opt-in.

## NOT VERIFIED

- Real human-annotated calibration (30–100 samples) and real utterance evaluation (300); queue/template and protocol are ready (`docs/calibration.md`).
- GitNexus generator index.html (curated index used; 2 of 10 English module pages translated from pre-localization pages after the English wiki run failed them).
