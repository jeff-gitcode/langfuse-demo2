# Repository agent instructions

- Python 3.12+ / uv. Source package: `src/flywheel`. Tests: `tests/` + `evals/`.
- The offline gate is `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh`.
- Default agent variant is `fixed`; `variant="baseline"` reproduces the four article bugs. Faults live in `src/flywheel/faults.py`.
- Do not enable Langfuse tracing in offline tests; live verification is `scripts/verify_langfuse.py` and requires `.env` keys.
- Report only observed results; mark unexecuted items NOT VERIFIED.
- Do not commit `.env`, `.venv`, or generated `results/` files.
