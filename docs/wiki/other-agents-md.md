# Other — AGENTS.md

`AGENTS.md` is the repository operating contract for `poc-data-flywheel` (Langfuse data-flywheel POC). It is a Markdown instruction module, not executable code: it defines the target architecture, evaluation commands, opt-in live integrations, development invariants, repository map, and GitNexus graph-analysis requirements for contributors and coding agents.

## Purpose

The repository implements a deterministic Python HR admin assistant in `src/flywheel` with a four-stage pipeline:

`route → slots → retrieve → generate`

Around that target, the repo provides:

- LLM-as-Judge evaluation (`src/flywheel/judge.py`)
- Root-cause attribution (`src/flywheel/attribution.py`)
- A regression flywheel (`evals/flywheel.py`, `scripts/run_flywheel.py`)
- Optional live Langfuse traces/scores/dataset/experiment integration
- Optional OpenCode live judge integration

`AGENTS.md` tells developers how to run the offline gate, how to add scenarios safely, which contracts must remain intact, and what graph checks are mandatory before editing or committing.

Source spec: `docs/input-requirements.md`  
Contracts: `docs/build-contract.md`

## How it works

The file works as a control document for the development loop:

1. **Defines the deterministic target and evaluation model.** The default variant is `variant="fixed"`, which applies all four remediations. `variant="baseline"` reproduces the article's four bugs.
2. **Defines the offline gate.** The one-command gate runs `scripts/run_evals.sh` with `LANGFUSE_TRACING_ENABLED=0` and `RESULTS_DIR=results/final`, and must exit `0` while printing `== all demo gates passed ==`.
3. **Separates offline determinism from opt-in live layers.** Langfuse and OpenCode integrations are fail-open and never change the answer contract.
4. **Constrains scenario and regression changes.** New scenarios require deterministic checks, judge dimensions, attribution expectations, flywheel count updates, and traceability updates.
5. **Requires graph-first analysis.** Before editing symbols, contributors must run GitNexus `impact`; before committing, they must run `detect_changes`.

## Call graph and execution flow

Graph analysis reports no internal, outgoing, or incoming calls and no execution flows for this module. This is expected because `AGENTS.md` is Markdown documentation and is not imported or executed by `src/flywheel`.

The diagram below shows documentation/workflow relationships, not detected runtime call edges.

```mermaid
flowchart LR
  AGENTS["AGENTS.md<br/>instructions + invariants"]
  CORE["src/flywheel/<br/>route → slots → retrieve → generate"]
  EVALS["evals/<br/>scenarios, adapter, checks,<br/>runner, flywheel"]
  SCRIPTS["scripts/<br/>gate, probes, calibration,<br/>regression, live checks"]
  DATA["data/<br/>knowledge, archive,<br/>auto_scenarios"]
  DOCS["docs/<br/>requirements, contracts,<br/>traceability"]
  LIVE["Live layers<br/>Langfuse / OpenCode"]

  AGENTS -. documents .-> CORE
  AGENTS -. documents .-> EVALS
  AGENTS -. documents .-> SCRIPTS
  AGENTS -. documents .-> DATA
  AGENTS -. documents .-> DOCS
  SCRIPTS -. invokes .-> CORE
  EVALS -. exercises .-> CORE
  SCRIPTS -. optional .-> LIVE
```

## Commands

| Purpose | Command / expectation |
| --- | --- |
| Offline tests | `uv run pytest -q` — offline gate forces `LANGFUSE_TRACING_ENABLED=0`. |
| One-command gate | `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh` — must exit `0` and print `== all demo gates passed ==`. |
| Probe | `uv run python scripts/probe_target.py` |
| Fixed-variant suite | `uv run python scripts/run_suite.py --variant fixed` |
| Flywheel | `uv run python scripts/run_flywheel.py --out-dir results/flywheel` |
| Fix proposals | `uv run python scripts/propose_fix.py --report results/final/flywheel/baseline.json` |
| Auto regression intake | `uv run python scripts/auto_add_regression.py` — accepts a case only if baseline fails and fixed passes. |
| Judge calibration | `uv run python scripts/calibrate_judge.py [--mode rubric\|llm] [--fixture data/judge_calibration.json]` |
| Regression demo | `prepare_regression_demo.py` then `compare_runs.py baseline faulted` (exit `1`) / `baseline reverted` (exit `0`). |
| Docs links | `uv run python scripts/check_markdown.py` — skips verbatim upstream copies in `docs/pack/`. |

## Live layers (opt-in, fail-open)

Live configuration is loaded from `.env` via `python-dotenv`. `.env` is gitignored. Never commit `.env`, `.venv`, or generated `results/`.

| Layer | Activation | Behavior / checks |
| --- | --- | --- |
| Langfuse traces and scores | `LANGFUSE_TRACING_ENABLED=1` plus `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL` | Live checks: `scripts/verify_langfuse.py`, `scripts/sync_langfuse.py` (prompt + dataset + experiment), `scripts/compare_judges.py`. |
| OpenCode live judge | `JUDGE_MODE=llm` plus `OPENCODE_*` | The offline gate always uses `JUDGE_MODE=rubric`. |

Telemetry and judge failures must not change the answer contract: `observability.py` fails open.

## Conventions and invariants

- **Variants**
  - `variant="fixed"` is the default and applies all four remediations.
  - `variant="baseline"` reproduces the article's four bugs.
- **Faults** in `faults.py`:
  - `wrong_answer`
  - `router_misroute`
  - `retrieval_miss`
  - `slot_stuck`
  - `prompt_ambiguity`
- **Requirements and traceability**
  - Requirements `FR-01…FR-22` map to scenarios in `evals/scenarios.py` plus auto cases in `data/auto_scenarios.json`.
  - When adding scenarios, update `docs/traceability.md` and `docs/test-matrix/traceability.md`.
- **Knowledge sources**
  - `data/knowledge/` contains latest knowledge.
  - `data/archive/` contains stale/archived knowledge and is never indexed by the fixed variant.
- **Starter contract — keep intact**
  - `run_target`
  - `evals/adapter.py::make_case_for`
  - `evals/checks.py::evaluate_case`
  - `evals/runner.py::run_suite`
  - `scripts/run_evals.sh`
- **Documentation accuracy**
  - Report only observed results in docs.
  - Mark unexecuted, hosted, or production claims **NOT VERIFIED**.

## Adding a scenario

When adding a scenario, update all of the following:

1. Deterministic exact check in `evals/checks.py`.
2. Judge dimensions in `src/flywheel/judge.py`.
3. Attribution expectation in `tests/test_attribution.py`.
4. Flywheel counts in `tests/test_flywheel.py`.
5. Requirement mapping in `docs/traceability.md` and `docs/test-matrix/traceability.md`.
6. Auto cases in `data/auto_scenarios.json` if the scenario is part of the auto regression intake flow.

## Repository map

| Area | Contents |
| --- | --- |
| `src/flywheel/` | `app.py` (pipeline), `router.py`, `slots.py`, `tools.py` (retrieval), `judge.py`, `attribution.py`, `observability.py`, `config.py`, `faults.py`, `compare.py`, `run_context.py`, `cli.py`. |
| `evals/` | `scenarios.py`, `adapter.py`, `checks.py`, `runner.py`, `flywheel.py` + scenario tests. |
| `scripts/` | Gate + probes + flywheel + calibration + regression + Langfuse live scripts. |
| `docs/` | Requirements, build-contract, traceability, system-architecture, user-journeys, acceptance-criteria, test-matrix, calibration, evidence, gate-report, verification, demo-runbook, gap-analysis, `pack/` (upstream copies). |
| `data/` | `knowledge/` (latest), `archive/` (stale/archived), `auto_scenarios.json`, `judge_calibration.json`. |

## GitNexus workflow

This project is indexed by GitNexus as **langfuse-demo2** (783 symbols, 1178 relationships, 28 execution flows).

### Index freshness

If the index is stale, run from the project root:

```bash
node .gitnexus/run.cjs analyze --index-only
```

This auto-selects an available runner. If `.gitnexus/run.cjs` does not exist yet, bootstrap with `npx`, `bunx`, or `pnpm dlx`, for example:

```bash
bunx gitnexus@latest analyze
```

Note: npm 11 `npx` crash is tracked as `#1939`.

### Always do

- **MUST run impact before editing.** Use `impact({target: "symbolName", direction: "upstream"})` or:

  ```bash
  node .gitnexus/run.cjs impact "symbolName" --direction upstream --repo .
  ```

  Report callers, processes, and risk. Never substitute grep for graph analysis.

- **MUST analyze graph changes before committing.** Use `detect_changes({scope: "all"})` (MCP) or:

  ```bash
  node .gitnexus/run.cjs detect-changes --scope all --repo .
  ```

  `partial: true` or `truncated: true` is not a clean check — a zero means unseen, not unaffected; re-run it.

  For regression review, use `detect_changes({scope: "compare", base_ref: "main"})` or:

  ```bash
  node .gitnexus/run.cjs detect-changes --scope compare --base-ref "main" --repo .
  ```

- **MUST warn on HIGH/CRITICAL `risk` pre-edit.** Never use `riskSharedAxes` to waive a HIGH/CRITICAL `risk` warning. Compare File/symbol: MCP File omits axes; Graph-RAG expands File.
- **MUST treat `risk: UNKNOWN` as unresolved, not as low.** An empty caller set is not evidence the symbol is unused — it can also mean callers are not resolvable by the index (plain-object property access, dynamic dispatch, cross-language calls). `impact` pairs `UNKNOWN` with a `riskNote` saying so. Confirm with a text search before treating the symbol as safe to change or delete; do not proceed on the strength of a zero.
- **MUST use graph tools for read-only exploration.**
  - `query({search_query: "concept"})` for concepts/flows.
  - `context({name: "symbolName"})` for a named symbol.
  - `impact` for blast radius on callers, dependencies, imports, or execution flow.
  - Graph first; text search only for empty/`UNKNOWN`/literals.
- For security review, `explain({target: "fileOrSymbol"})` lists taint findings (source→sink flows; needs `analyze --pdg`).

### Never do

- NEVER edit a function, class, or method before MCP/CLI impact analysis.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis.
- NEVER read `UNKNOWN` as an all-clear; it means the walk could not answer and requires confirmation by other means.
- NEVER rename symbols with find-and-replace — use `rename`, which understands the call graph.
- NEVER commit before MCP/CLI graph change analysis.

### Resources

| Resource | Use for |
| --- | --- |
| `gitnexus://repo/langfuse-demo2/context` | Codebase overview, check index freshness |
| `gitnexus://repo/langfuse-demo2/clusters` | All functional areas |
| `gitnexus://repo/langfuse-demo2/processes` | All execution flows |
| `gitnexus://repo/langfuse-demo2/process/{name}` | Step-by-step execution trace |

### CLI skill files

| Task | Read this skill file |
| --- | --- |
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus-cli/SKILL.md` |
