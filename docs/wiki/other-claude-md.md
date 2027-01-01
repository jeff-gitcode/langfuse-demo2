# Other — CLAUDE.md

## Purpose

`CLAUDE.md` is the repository instruction and operating contract for `poc-data-flywheel`, the Langfuse data-flywheel POC. It is a static Markdown module read by coding agents and contributors; it does not execute code or expose a runtime API.

The repository target is a deterministic Python HR admin assistant in `src/flywheel` with a four-stage pipeline:

`route → slots → retrieve → generate`

Around that pipeline, the repo adds an LLM-as-Judge, root-cause attribution, and a regression flywheel. Optional live layers integrate Langfuse traces/scores/dataset/experiments and an OpenCode live judge.

Source specification: `docs/input-requirements.md`  
Build contracts: `docs/build-contract.md`

## Runtime position and connections

`CLAUDE.md` has no runtime call graph:

- Internal calls: None
- Outgoing calls: None
- Incoming calls: None
- Execution flows: No execution flows detected for this module

This is expected because `CLAUDE.md` is documentation and process guidance, not executable Python. The diagram below shows documented control-plane relationships, not Python imports or calls.

```mermaid
flowchart LR
  C["CLAUDE.md"] -->|defines commands| S["scripts/"]
  C -->|defines invariants| P["src/flywheel/"]
  C -->|defines scenario rules| E["evals/"]
  C -->|defines evidence rules| D["docs/"]
  C -->|requires graph checks| G["GitNexus"]
  S -->|gate/probes/flywheel| E
  E -->|target contract| P
  S -->|opt-in live checks| L["Langfuse/OpenCode"]
```

## How it works

`CLAUDE.md` works as a contributor and agent contract across four areas:

1. **Offline deterministic core**  
   The offline gate forces `LANGFUSE_TRACING_ENABLED=0` and always uses `JUDGE_MODE=rubric`. The one-command gate is:

   ```bash
   LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh
   ```

   It must exit `0` and print `== all demo gates passed ==`.

2. **Evaluation, attribution, and regression flywheel**  
   Requirements `FR-01…FR-22` map to scenarios in `evals/scenarios.py` plus auto cases in `data/auto_scenarios.json`. The flywheel uses deterministic checks, judge dimensions, attribution expectations, and regression intake rules to turn failures into repeatable cases.

3. **Optional live layers, fail-open**  
   Langfuse and OpenCode integrations are opt-in and loaded from `.env` via `python-dotenv`. Telemetry and judge failures must not change the answer contract; `observability.py` fails open.

4. **Graph-assisted editing and commit workflow**  
   GitNexus is required before editing functions, classes, or methods and before committing. Impact analysis and graph change detection take precedence over grep-only inspection.

## Command reference

| Command | Purpose / invariant |
| --- | --- |
| `uv run pytest -q` | Offline tests; offline gate forces `LANGFUSE_TRACING_ENABLED=0`. |
| `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh` | One-command gate; must exit `0` and print `== all demo gates passed ==`. |
| `uv run python scripts/probe_target.py` | Probe the target. |
| `uv run python scripts/run_suite.py --variant fixed` | Run the suite with `variant="fixed"`. |
| `uv run python scripts/run_flywheel.py --out-dir results/flywheel` | Run the flywheel. |
| `uv run python scripts/propose_fix.py --report results/final/flywheel/baseline.json` | Generate fix proposals from the baseline flywheel report. |
| `uv run python scripts/auto_add_regression.py` | Auto regression intake; accepts a case only if baseline fails and fixed passes. |
| `uv run python scripts/calibrate_judge.py [--mode rubric|llm] [--fixture data/judge_calibration.json]` | Judge calibration. |
| `prepare_regression_demo.py` then `compare_runs.py baseline faulted` / `compare_runs.py baseline reverted` | Regression demo; `baseline faulted` exits `1`, `baseline reverted` exits `0`. |
| `uv run python scripts/check_markdown.py` | Docs links check; skips verbatim upstream copies in `docs/pack/`. |

## Live layers

Live layers are opt-in and fail-open.

| Layer | Activation | Behavior / checks |
| --- | --- | --- |
| Langfuse traces/scores | `LANGFUSE_TRACING_ENABLED=1` plus `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL` | Live checks: `scripts/verify_langfuse.py`, `scripts/sync_langfuse.py` for prompt + dataset + experiment, and `scripts/compare_judges.py`. |
| OpenCode live judge | `JUDGE_MODE=llm` plus `OPENCODE_*` | Uses the OpenCode judge. The offline gate always uses `JUDGE_MODE=rubric`. |

Environment and generated artifacts:

- `.env` is loaded via `python-dotenv` and is gitignored.
- Never commit `.env`, `.venv`, or generated `results/`.
- Telemetry/judge failures must not change the answer contract; `observability.py` fails open.

## Conventions and invariants

### Variants and faults

- `variant="fixed"` is the default and contains all four remediations.
- `variant="baseline"` reproduces the article's four bugs.
- Faults in `faults.py`: `wrong_answer`, `router_misroute`, `retrieval_miss`, `slot_stuck`, `prompt_ambiguity`.

### Requirements and scenarios

- Requirements `FR-01…FR-22` map to scenarios in `evals/scenarios.py` and auto cases in `data/auto_scenarios.json`.
- When adding scenarios, update `docs/traceability.md` and `docs/test-matrix/traceability.md`.

### Adding a scenario

A new scenario requires all of the following:

1. Deterministic exact check in `evals/checks.py`.
2. Judge dimensions in `src/flywheel/judge.py`.
3. Attribution expectation in `tests/test_attribution.py`.
4. Flywheel counts in `tests/test_flywheel.py`.

### Knowledge separation

- Latest knowledge lives in `data/knowledge/`.
- Stale/archived knowledge lives in `data/archive/`.
- `data/archive/` is never indexed by the `fixed` variant.

### Starter contract

Keep the starter contract intact:

- `run_target`
- `evals/adapter.py::make_case_for`
- `evals/checks.py::evaluate_case`
- `evals/runner.py::run_suite`
- `scripts/run_evals.sh`

### Evidence standard

Report only observed results in docs. Mark unexecuted, hosted, or production claims **NOT VERIFIED**. Live Langfuse/OpenCode behavior is opt-in and outside the offline gate; any hosted/production claim must be marked **NOT VERIFIED** unless observed.

## Repository map

| Area | Contents |
| --- | --- |
| `src/flywheel/` | `app.py` (pipeline), `router.py`, `slots.py`, `tools.py` (retrieval), `judge.py`, `attribution.py`, `observability.py`, `config.py`, `faults.py`, `compare.py`, `run_context.py`, `cli.py`. |
| `evals/` | `scenarios.py`, `adapter.py`, `checks.py`, `runner.py`, `flywheel.py` plus scenario tests. |
| `scripts/` | Gate, probes, flywheel, calibration, regression, and Langfuse live scripts. |
| `docs/` | Requirements, build-contract, traceability, system-architecture, user-journeys, acceptance-criteria, test-matrix, calibration, evidence, gate-report, verification, demo-runbook, gap-analysis, and `pack/` for upstream copies. |

## GitNexus workflow

`CLAUDE.md` records the project as indexed by GitNexus as **langfuse-demo2** with 783 symbols, 1178 relationships, and 28 execution flows.

### Index freshness

If the index is stale, run from the project root:

```bash
node .gitnexus/run.cjs analyze --index-only
```

It auto-selects an available runner. If `.gitnexus/run.cjs` does not exist yet, bootstrap with `npx`, `bunx`, or `pnpm dlx`, for example:

```bash
bunx gitnexus@latest analyze
```

The file notes an npm 11 `npx` crash (`#1939`).

### Always do

- **MUST run impact before editing.** Use:

  ```js
  impact({target: "symbolName", direction: "upstream"})
  ```

  or CLI fallback:

  ```bash
  node .gitnexus/run.cjs impact "symbolName" --direction upstream --repo .
  ```

  Report callers, processes, and risk. Never substitute grep for graph analysis.

- **MUST analyze graph changes before committing.** Use:

  ```js
  detect_changes({scope: "all"})
  ```

  or CLI fallback:

  ```bash
  node .gitnexus/run.cjs detect-changes --scope all --repo .
  ```

  `partial: true` or `truncated: true` is not a clean check — a zero means unseen, not unaffected; re-run it.

- For regression review, use:

  ```js
  detect_changes({scope: "compare", base_ref: "main"})
  ```

  or CLI fallback:

  ```bash
  node .gitnexus/run.cjs detect-changes --scope compare --base-ref "main" --repo .
  ```

- **MUST warn on HIGH/CRITICAL `risk` pre-edit.** Never use `riskSharedAxes` to waive a HIGH/CRITICAL `risk` warning. Compare File/symbol: MCP File omits axes; Graph-RAG expands File.

- **MUST treat `risk: UNKNOWN` as unresolved, not as low.** An empty caller set is not evidence the symbol is unused — it can also mean the callers are not resolvable by the index, such as plain-object property access, dynamic dispatch, or cross-language calls. `impact` pairs `UNKNOWN` with a `riskNote` saying so. Confirm with a text search before treating the symbol as safe to change or delete; do not proceed on the strength of a zero.

- **MUST use graph tools for read-only exploration.** Use `query({search_query: "concept"})` for concepts/flows, `context({name: "symbolName"})` for a named symbol, or `impact` for blast radius, on read-only callers, dependencies, imports, or execution flow. Graph first; text search only for empty/`UNKNOWN`/literals.

- For security review, `explain({target: "fileOrSymbol"})` lists taint findings, source→sink flows; this needs `analyze --pdg`.

### Never do

- NEVER edit a function, class, or method before MCP/CLI impact analysis.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis, and never read `UNKNOWN` as an all-clear — it means the walk could not answer, which is the one verdict that requires confirming by other means.
- NEVER rename symbols with find-and-replace — use `rename`, which understands the call graph.
- NEVER commit before MCP/CLI graph change analysis.

### GitNexus resources

| Resource | Use for |
| --- | --- |
| `gitnexus://repo/langfuse-demo2/context` | Codebase overview, check index freshness. |
| `gitnexus://repo/langfuse-demo2/clusters` | All functional areas. |
| `gitnexus://repo/langfuse-demo2/processes` | All execution flows. |
| `gitnexus://repo/langfuse-demo2/process/{name}` | Step-by-step execution trace. |

### GitNexus CLI skill files

| Task | Read this skill file |
| --- | --- |
| Understand architecture / “How does X work?” | `.claude/skills/gitnexus-exploring/SKILL.md` |
| Blast radius / “What breaks if I change X?” | `.claude/skills/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / “Why is X failing?” | `.claude/skills/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus-cli/SKILL.md` |
