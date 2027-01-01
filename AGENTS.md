# Repository agent instructions — `poc-data-flywheel` (Langfuse data-flywheel POC)

## What this repo is
Deterministic Python target: an HR admin assistant (`src/flywheel`) with a four-stage pipeline
(`route → slots → retrieve → generate`) plus an LLM-as-Judge, root-cause attribution, and a
regression flywheel. Optional live layers: Langfuse traces/scores/dataset/experiment and an
OpenCode live judge. Source spec: `docs/input-requirements.md`; contracts: `docs/build-contract.md`.

## Commands
- Offline tests: `uv run pytest -q` (offline gate forces `LANGFUSE_TRACING_ENABLED=0`).
- One-command gate: `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh`
  (must exit 0 and print `== all demo gates passed ==`).
- Probe: `uv run python scripts/probe_target.py`; suite: `uv run python scripts/run_suite.py --variant fixed`.
- Flywheel: `uv run python scripts/run_flywheel.py --out-dir results/flywheel`.
- Fix proposals: `uv run python scripts/propose_fix.py --report results/final/flywheel/baseline.json`.
- Auto regression intake: `uv run python scripts/auto_add_regression.py` (accepts a case only if baseline fails and fixed passes).
- Judge calibration: `uv run python scripts/calibrate_judge.py [--mode rubric|llm] [--fixture data/judge_calibration.json]`.
- Regression demo: `prepare_regression_demo.py` then `compare_runs.py baseline faulted` (exit 1) / `baseline reverted` (exit 0).
- Docs links: `uv run python scripts/check_markdown.py` (skips verbatim upstream copies in `docs/pack/`).

## Live layers (opt-in, fail-open)
- Loaded from `.env` via `python-dotenv` (gitignored). Never commit `.env`, `.venv`, generated `results/`.
- `LANGFUSE_TRACING_ENABLED=1` + `LANGFUSE_PUBLIC_KEY/SECRET_KEY/BASE_URL` → trace/scores.
  Live checks: `scripts/verify_langfuse.py`, `scripts/sync_langfuse.py` (prompt + dataset + experiment),
  `scripts/compare_judges.py`.
- `JUDGE_MODE=llm` + `OPENCODE_*` → OpenCode judge; the offline gate always uses `JUDGE_MODE=rubric`.
- Telemetry/judge failures must not change the answer contract (`observability.py` fails open).

## Conventions / invariants
- Variants: `variant="fixed"` (default, all four remediations) vs `variant="baseline"` (reproduces the article's four bugs).
  Faults (`faults.py`): `wrong_answer`, `router_misroute`, `retrieval_miss`, `slot_stuck`, `prompt_ambiguity`.
- Requirements FR-01…FR-22 map to scenarios in `evals/scenarios.py` (+ auto cases in `data/auto_scenarios.json`); update `docs/traceability.md` and `docs/test-matrix/traceability.md` when adding scenarios.
- Adding a scenario: deterministic exact check (`evals/checks.py`) + judge dimensions (`src/flywheel/judge.py`) + attribution expectation (`tests/test_attribution.py`) + flywheel counts in tests (`tests/test_flywheel.py`).
- Knowledge lives in `data/knowledge/` (latest) and `data/archive/` (stale/archived, never indexed by fixed variant).
- Report only observed results in docs; mark unexecuted/hosted/production claims **NOT VERIFIED**.
- Keep the starter contract intact: `run_target`, `evals/adapter.py::make_case_for`, `evals/checks.py::evaluate_case`, `evals/runner.py::run_suite`, `scripts/run_evals.sh`.

## Map
- `src/flywheel/`: `app.py` (pipeline), `router.py`, `slots.py`, `tools.py` (retrieval), `judge.py`, `attribution.py`, `observability.py`, `config.py`, `faults.py`, `compare.py`, `run_context.py`, `cli.py`.
- `evals/`: `scenarios.py`, `adapter.py`, `checks.py`, `runner.py`, `flywheel.py` + scenario tests.
- `scripts/`: gate + probes + flywheel + calibration + regression + Langfuse live scripts.
- `docs/`: requirements, build-contract, traceability, system-architecture, user-journeys, acceptance-criteria, test-matrix, calibration, evidence, gate-report, verification, demo-runbook, gap-analysis, `pack/` (upstream copies).
