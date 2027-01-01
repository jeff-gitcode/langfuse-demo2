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

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **langfuse-demo2** (783 symbols, 1178 relationships, 28 execution flows).

> Index stale? Run `node .gitnexus/run.cjs analyze --index-only` from the project root — it auto-selects an available runner. No `.gitnexus/run.cjs` yet? Bootstrap with `npx`, `bunx`, or `pnpm dlx` — e.g. `bunx gitnexus@latest analyze` (npm 11 npx crash; #1939).

## Always Do

- **MUST run impact before editing.** Use `impact({target: "symbolName", direction: "upstream"})` or `node .gitnexus/run.cjs impact "symbolName" --direction upstream --repo .`; report callers, processes, and risk. Never substitute grep for graph analysis.
- **MUST analyze graph changes before committing.** Use `detect_changes({scope: "all"})` (MCP) or `node .gitnexus/run.cjs detect-changes --scope all --repo .` (CLI fallback). `partial: true` or `truncated: true` is not a clean check — a zero means unseen, not unaffected; re-run it. For regression review: `detect_changes({scope: "compare", base_ref: "main"})` or `node .gitnexus/run.cjs detect-changes --scope compare --base-ref "main" --repo .`.
- MUST warn on HIGH/CRITICAL `risk` pre-edit; never use `riskSharedAxes` to waive a HIGH/CRITICAL `risk` warning. Compare File/symbol: MCP File omits axes; Graph-RAG expands File.
- **MUST treat `risk: UNKNOWN` as unresolved, not as low.** An empty caller set is not evidence the symbol is unused — it can also mean the callers are not resolvable by the index (plain-object property access, dynamic dispatch, cross-language calls). `impact` pairs `UNKNOWN` with a `riskNote` saying so. Confirm with a text search before treating the symbol as safe to change or delete; do not proceed on the strength of a zero.
- **MUST use `query({search_query: "concept"})` for concepts/flows, `context({name: "symbolName"})` for a named symbol, or `impact` for blast radius, on read-only callers, dependencies, imports, or execution flow.** Graph first; text search only for empty/`UNKNOWN`/literals.
- For security review, `explain({target: "fileOrSymbol"})` lists taint findings (source→sink flows; needs `analyze --pdg`).

## Never Do

- NEVER edit a function, class, or method before MCP/CLI impact analysis.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis, and never read `UNKNOWN` as an all-clear — it means the walk could not answer, which is the one verdict that requires confirming by other means.
- NEVER rename symbols with find-and-replace — use `rename` which understands the call graph.
- NEVER commit before MCP/CLI graph change analysis.

## Resources

| Resource | Use for |
| --- | --- |
| `gitnexus://repo/langfuse-demo2/context` | Codebase overview, check index freshness |
| `gitnexus://repo/langfuse-demo2/clusters` | All functional areas |
| `gitnexus://repo/langfuse-demo2/processes` | All execution flows |
| `gitnexus://repo/langfuse-demo2/process/{name}` | Step-by-step execution trace |

## CLI

| Task | Read this skill file |
| --- | --- |
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus-cli/SKILL.md` |

<!-- gitnexus:end -->
