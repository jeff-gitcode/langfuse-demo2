# Project Guidance, Packaging, and CLI Configuration

## Purpose and scope

This module is the repository’s entry, guidance, packaging, and configuration surface for `poc-data-flywheel`. It defines:

- Contributor and agent guidance in `AGENTS.md` and `CLAUDE.md` (identical repository instructions).
- User-facing overview, commands, architecture, and observed verification in `README.md`.
- Package metadata, dependency pins, build backend, and pytest configuration in `pyproject.toml`.
- The `python -m flywheel` CLI in `src/flywheel/__main__.py` and `src/flywheel/cli.py`.
- Environment-driven settings and variant/fix resolution in `src/flywheel/config.py`.
- Opt-in fault names and root-cause mappings in `src/flywheel/faults.py`.
- Configuration unit tests in `tests/test_config.py`.

The target itself is a deterministic HR admin assistant in `src/flywheel` with a four-stage pipeline: `route → slots → retrieve → generate`. Around that pipeline, the repo implements an LLM-as-Judge, root-cause attribution, a regression flywheel, and optional live Langfuse/OpenCode layers.

## Repository guidance and invariants

`AGENTS.md` and `CLAUDE.md` are the authoritative contributor instructions. Key rules:

- **Offline-first default:** `uv run pytest -q` is the offline test gate and forces `LANGFUSE_TRACING_ENABLED=0`.
- **One-command demo gate:** `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh` must exit `0` and print `== all demo gates passed ==`.
- **Variants:** `variant="fixed"` is the default and enables all four remediations. `variant="baseline"` disables them to reproduce the article’s four bugs.
- **Faults:** `faults.py` defines `wrong_answer`, `router_misroute`, `retrieval_miss`, `slot_stuck`, and `prompt_ambiguity`.
- **Requirements mapping:** FR-01…FR-22 map to scenarios in `evals/scenarios.py` plus auto cases in `data/auto_scenarios.json`. Update `docs/traceability.md` and `docs/test-matrix/traceability.md` when adding scenarios.
- **Adding a scenario requires:**
  - deterministic exact check in `evals/checks.py`
  - judge dimensions in `src/flywheel/judge.py`
  - attribution expectation in `tests/test_attribution.py`
  - flywheel counts in `tests/test_flywheel.py`
- **Knowledge separation:** latest knowledge lives in `data/knowledge/`; stale/archived knowledge lives in `data/archive/` and is never indexed by the fixed variant.
- **Starter contract must remain intact:** `run_target`, `evals/adapter.py::make_case_for`, `evals/checks.py::evaluate_case`, `evals/runner.py::run_suite`, and `scripts/run_evals.sh`.
- **Evidence discipline:** report only observed results in docs; mark unexecuted/hosted/production claims **NOT VERIFIED**.
- **Secrets and generated artifacts:** never commit `.env`, `.venv`, or generated `results/`.

### Live layers

Live layers are opt-in and fail-open:

- `.env` is loaded via `python-dotenv` from `REPO_ROOT / ".env"` with `override=False`, so process environment variables win over `.env`.
- `LANGFUSE_TRACING_ENABLED=1` plus `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `LANGFUSE_BASE_URL` enables Langfuse trace/score emission.
- `JUDGE_MODE=llm` plus `OPENCODE_*` enables the OpenCode live judge. The offline gate always uses `JUDGE_MODE=rubric`.
- Telemetry/judge failures must not change the answer contract; `observability.py` fails open.

Live checks listed in the repo instructions:

- `scripts/verify_langfuse.py`
- `scripts/sync_langfuse.py` (prompt + dataset + experiment)
- `scripts/compare_judges.py`

### Common commands

| Purpose | Command |
|---|---|
| Install/sync environment | `uv sync` |
| Offline tests | `uv run pytest -q` |
| One-command gate | `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh` |
| Single CLI query | `uv run python -m flywheel "What time is the shuttle from R&D Park to Headquarters tomorrow?"` |
| Probe | `uv run python scripts/probe_target.py` |
| Suite | `uv run python scripts/run_suite.py --variant fixed` |
| Flywheel report | `uv run python scripts/run_flywheel.py --out-dir results/flywheel` |
| Fix proposals | `uv run python scripts/propose_fix.py --report results/final/flywheel/baseline.json` |
| Auto regression intake | `uv run python scripts/auto_add_regression.py` |
| Judge calibration | `uv run python scripts/calibrate_judge.py [--mode rubric\|llm] [--fixture data/judge_calibration.json]` |
| Regression demo | `prepare_regression_demo.py`, then `compare_runs.py baseline faulted` (exit `1`) / `baseline reverted` (exit `0`) |
| Docs links | `uv run python scripts/check_markdown.py` |
| Single-entry pipeline | `uv run python scripts/pipeline.py --out-dir results/pipeline` |
| Batch evaluation | `uv run python scripts/run_batch_eval.py --input data/utterances.jsonl --judge-mode rubric --workers 4 --out results/batch/eval.json` |
| Recurrence report | `uv run python scripts/recurrence_report.py --from-export results/final/flywheel/baseline.json results/final/flywheel/fixed.json --out results/recurrence/report.json` |

`scripts/check_markdown.py` skips verbatim upstream copies in `docs/pack/`.

## Packaging and test configuration

`pyproject.toml` defines the package as `poc-data-flywheel` version `0.1.0`, requiring Python `>=3.12`.

| Area | Configuration |
|---|---|
| Build backend | `uv_build>=0.11.7,<0.12.0` with `build-backend = "uv_build"` |
| Module name | `[tool.uv.build-backend] module-name = "flywheel"` |
| Runtime dependencies | `langfuse==5.3.0`, `openai==3.74.1`, `python-dotenv>=1.0` |
| Dev dependencies | `pytest>=8.0` |
| Pytest test paths | `["tests", "evals"]` |
| Pytest pythonpath | `["src", "."]` |
| Default pytest filter | `-m 'not e2e and not live'` |
| Markers | `e2e`, `live` |

There is no `console_scripts` entry point. The supported CLI invocation is module execution via `python -m flywheel`.

### Package exports and entry points

`src/flywheel/__init__.py` exposes the starter API surface:

```python
__all__ = ["run_target", "TargetOutput", "TraceStep"]

from .app import run_target
from .run_context import TargetOutput, TraceStep
```

`src/flywheel/__main__.py` imports `main` from `.cli` and calls `raise SystemExit(main())`. `src/flywheel/cli.py` also has a module guard that calls `raise SystemExit(main())`.

## CLI execution flow

```mermaid
flowchart LR
    CLI["python -m flywheel<br/>src/flywheel/__main__.py"] --> Main["cli.main"]
    Main --> Run["app.run_target"]
    Main --> Session["run_context.SessionState"]
    Run --> Settings["config.get_settings() -> Settings"]
    Run --> Fixes["config.resolve_fixes() -> Fixes"]
    Run --> Faults["faults.validate_fault()"]
    Settings --> Flag["config._flag()"]
    Fixes --> Flag
    Settings -. "also read by" .-> Consumers["observability.py / judge.py / tools.py"]
```

`cli.main(argv: list[str] | None = None) -> int` parses arguments with `argparse`, creates one `SessionState`, and calls `run_target` once per turn:

```python
turns = [t.strip() for t in args.turns.split("||")] if args.turns else [args.query or ""]
session = SessionState()
outputs = [run_target(turn, fault=args.fault, session=session, variant=args.variant) for turn in turns]
output = outputs[-1]
```

Only the final `TargetOutput` is printed, but earlier turns share the same `SessionState`, which is how multi-turn slot behavior is demonstrated.

### CLI arguments

| Argument | Type | Default | Behavior |
|---|---|---|---|
| `query` | optional positional | `""` | Query text, for example `"What time is the shuttle from R&D Park to Headquarters tomorrow?"` |
| `--turns` | string | `None` | Multiple turns separated by `"||"`; each turn is stripped |
| `--variant` | `fixed` or `baseline` | `None` | Passed to `run_target(..., variant=...)`; when `None`, `Settings.variant` is used |
| `--fault` | string | `None` | Passed to `run_target(..., fault=...)`; validated by `faults.validate_fault` |
| `--json` | flag | `False` | Prints the full trace as JSON |

`main` returns `0`.

### CLI output

Without `--json`, `cli.main` prints:

```json
{
  "answer": "...",
  "tools_called": [],
  "run_id": "..."
}
```

With `--json`, it prints the same fields plus `intent`, `slots`, `trace_id`, and a `trace` array. Each trace entry contains `name`, `input`, `output`, and `metadata`. Output is serialized with `ensure_ascii=False, indent=2`.

README examples of baseline vs fixed behavior:

```bash
uv run python -m flywheel "I'm going to Headquarters tomorrow, what time is there a ride?" --variant baseline
# -> Your employment certificate application has been submitted.

uv run python -m flywheel "I'm going to Headquarters tomorrow, what time is there a ride?"
# -> 8:00、9:00、13:30、18:30

uv run python -m flywheel --turns "I need an income certificate for a visa||For a visa" --variant baseline
uv run python -m flywheel --turns "I need an income certificate for a visa||For a visa"
```

## Configuration and fix resolution

`src/flywheel/config.py` centralizes environment-driven settings.

### `Settings`

`get_settings()` is decorated with `@lru_cache(maxsize=1)` and returns a frozen `Settings` dataclass. Tests call `clear_settings_cache()` after changing environment variables with `monkeypatch`.

| Field | Environment variable | Default | Notes |
|---|---|---|---|
| `mode` | `DEMO_MODE` | `"deterministic"` | POC mode label |
| `results_dir` | `RESULTS_DIR` | `REPO_ROOT / "results"` | Output root |
| `knowledge_dir` | `KNOWLEDGE_DIR` | `REPO_ROOT / "data" / "knowledge"` | Latest knowledge indexed by fixed variant |
| `archive_dir` | `POC_DATA` | `REPO_ROOT / "data" / "archive"` when `POC_DATA` is unset; otherwise `Path(POC_DATA)` | Stale/archived data |
| `variant` | `AGENT_VARIANT` | `"fixed"` | Default variant for `resolve_fixes` |
| `top_k` | `RETRIEVAL_TOP_K` | `5` | Retrieval depth |
| `thresholds` | — | `{"faithfulness": 4.0, "intent_accuracy": 4.0}` | Judge thresholds |
| `judge_mode` | `JUDGE_MODE` | `"rubric"` | `"rubric"` or `"llm"` |
| `judge_pass_threshold` | `JUDGE_PASS_THRESHOLD` | `4` | Judge pass threshold |
| `trace_enabled` | `LANGFUSE_TRACING_ENABLED` | `False` | Parsed by `_flag` |
| `langfuse_public_key` | `LANGFUSE_PUBLIC_KEY` | `None` | Empty string becomes `None` |
| `langfuse_secret_key` | `LANGFUSE_SECRET_KEY` | `None` | Empty string becomes `None` |
| `langfuse_base_url` | `LANGFUSE_BASE_URL` | `"http://localhost:3000"` | Langfuse server URL |
| `opencode_api_key` | `OPENCODE_API_KEY` | `None` | Empty string becomes `None` |
| `opencode_base_url` | `OPENCODE_BASE_URL` | `"https://opencode.ai/inference/go/openai/v1"` | OpenCode-compatible endpoint |
| `opencode_model` | `OPENCODE_MODEL` | `"hy4-flash"` | Live judge model |
| `opencode_session_id` | `OPENCODE_SESSION_ID` | `"langfuse-demo2"` | OpenCode session identifier |

`_flag(name: str, default: bool) -> bool` treats stripped, lowercased values in `{"1", "true", "yes", "on"}` as `True`; any other set value is `False`. If the variable is unset, it returns `default`.

### `Fixes` and `resolve_fixes`

`Fixes` is a frozen dataclass with four booleans: `router`, `retrieval`, `slots`, and `prompt`. These represent active remediations. `fixed` enables all four; `baseline` disables all four.

`resolve_fixes(settings, *, variant=None, fault=None) -> Fixes` applies precedence in this order:

1. `active = (variant or settings.variant).strip().lower()`; unsupported values raise `ValueError("Unsupported variant ...; expected 'fixed' or 'baseline'")`.
2. Initialize all four flags to `active == "fixed"`.
3. Only when both `variant is None` and `fault is None`, apply `FIX_ROUTER`, `FIX_RETRIEVAL`, `FIX_SLOTS`, and `FIX_PROMPT` via `_flag`.
4. If `fault` is in `FAULT_TO_FIX`, disable the corresponding fix.

`FAULT_TO_FIX` maps:

| Fault | Disabled `Fixes` field |
|---|---|
| `router_misroute` | `router` |
| `retrieval_miss` | `retrieval` |
| `slot_stuck` | `slots` |
| `prompt_ambiguity` | `prompt` |

`wrong_answer` is accepted by `faults.validate_fault` but is not in `FAULT_TO_FIX`, so it does not disable a remediation through `resolve_fixes`.

### Fault registry

`src/flywheel/faults.py` defines:

```python
FAULTS = ("wrong_answer", "router_misroute", "retrieval_miss", "slot_stuck", "prompt_ambiguity")
```

`FAULT_ROOT_CAUSE` maps the four root-cause faults to attribution labels:

| Fault | Root cause |
|---|---|
| `router_misroute` | `routing_error` |
| `retrieval_miss` | `retrieval_miss` |
| `slot_stuck` | `slot_stuck` |
| `prompt_ambiguity` | `prompt_ambiguity` |

`validate_fault(fault: str | None) -> None` raises `ValueError("Unknown fault ...; expected one of ...")` for unknown fault names. `run_target` calls `validate_fault` before executing the pipeline.

## How this connects to the rest of the codebase

`config.get_settings()` is a shared dependency across the target, retrieval, judging, and observability layers:

- `app.run_target` calls `get_settings`, `resolve_fixes`, and `faults.validate_fault`.
- `tools.load_chunks` reads `Settings` for knowledge location and retrieval depth.
- `judge.judge_rubric`, `judge.judge_llm`, and `judge.judge_output` read `Settings`; the live judge path flows through `judge_output → judge_llm → get_settings → _flag`.
- `observability._get_client` reads `Settings`; `create_scores`, `emit_turn`, `fetch_trace`, and `flush` reach `_flag` through `_get_client → get_settings → _flag`.
- `cli.main` is the thin user-facing wrapper around `run_target`; it does not implement pipeline logic itself.

Because `get_settings` and `_flag` are widely consumed, changes to environment parsing or `Settings` fields can affect retrieval, judging, tracing, and scoring. Run impact analysis before editing them.

## GitNexus workflow for contributors

The repo is indexed by GitNexus as `wiki-en` (`579 symbols`, `954 relationships`, `31 execution flows`). `AGENTS.md` and `CLAUDE.md` require graph-first analysis for edits and commits.

Always do:

- Run impact before editing:
  - MCP: `impact({target: "symbolName", direction: "upstream"})`
  - CLI: `node .gitnexus/run.cjs impact "symbolName" --direction upstream --repo .`
- Report callers, processes, and risk. Do not substitute grep for graph analysis.
- Warn on HIGH/CRITICAL `risk` pre-edit. Never use `riskSharedAxes` to waive HIGH/CRITICAL risk.
- Treat `risk: UNKNOWN` as unresolved, not low. An empty caller set is not evidence that a symbol is unused; confirm with a text search before treating it as safe to change or delete.
- Use `query({search_query: "concept"})` for concepts/flows, `context({name: "symbolName"})` for named symbols, and `impact` for blast radius. Use text search only for empty/`UNKNOWN`/literals.
- Analyze graph changes before committing:
  - MCP: `detect_changes({scope: "all"})`
  - CLI: `node .gitnexus/run.cjs detect-changes --scope all --repo .`
  - For regression review: `detect_changes({scope: "compare", base_ref: "main"})` or `node .gitnexus/run.cjs detect-changes --scope compare --base-ref "main" --repo .`
- Re-run change analysis if `partial: true` or `truncated: true`; a zero in an incomplete check means unseen, not unaffected.
- Compare File/symbol carefully: MCP File omits axes; Graph-RAG expands File.
- For security review, `explain({target: "fileOrSymbol"})` lists taint findings; it needs `analyze --pdg`.

Never do:

- Never edit a function, class, or method before MCP/CLI impact analysis.
- Never ignore HIGH or CRITICAL risk warnings.
- Never rename symbols with find-and-replace; use `rename`, which understands the call graph.
- Never commit before MCP/CLI graph change analysis.

If the index is stale, run `node .gitnexus/run.cjs analyze --index-only` from the project root; it auto-selects an available runner. If `.gitnexus/run.cjs` does not exist yet, bootstrap with `npx`, `bunx`, or `pnpm dlx`, for example `bunx gitnexus@latest analyze` (`npm 11 npx` crash; `#1939`).

GitNexus resources:

- `gitnexus://repo/wiki-en/context`
- `gitnexus://repo/wiki-en/clusters`
- `gitnexus://repo/wiki-en/processes`
- `gitnexus://repo/wiki-en/process/{name}`

Skill files:

- `.claude/skills/gitnexus-exploring/SKILL.md`
- `.claude/skills/gitnexus-impact-analysis/SKILL.md`
- `.claude/skills/gitnexus-debugging/SKILL.md`
- `.claude/skills/gitnexus-refactoring/SKILL.md`
- `.claude/skills/gitnexus-guide/SKILL.md`
- `.claude/skills/gitnexus-cli/SKILL.md`

## Tests for configuration

`tests/test_config.py` covers the configuration contract:

- `test_default_settings`: deletes `DEMO_MODE`, `RESULTS_DIR`, `KNOWLEDGE_DIR`, `AGENT_VARIANT`, and `RETRIEVAL_TOP_K`, clears the cache, and asserts `mode == "deterministic"`, thresholds `{"faithfulness": 4.0, "intent_accuracy": 4.0}`, `knowledge_dir.name == "knowledge"`, `variant == "fixed"`, and `top_k == 5`.
- `test_environment_overrides`: sets `DEMO_MODE`, `RESULTS_DIR`, `KNOWLEDGE_DIR`, `AGENT_VARIANT="baseline"`, and `RETRIEVAL_TOP_K="7"`, then asserts the resulting `Settings`.
- `test_resolve_fixes_variants`: asserts `fixed` enables all four fixes and `baseline` disables all four.
- `test_fault_disables_matching_fix_only`: `resolve_fixes(settings, variant="fixed", fault="retrieval_miss")` disables only `retrieval`.
- `test_unsupported_variant_raises`: `resolve_fixes(settings, variant="turbo")` raises `ValueError` containing `"Unsupported variant"`.

Pytest excludes `e2e` and `live` markers by default via `addopts = "-m 'not e2e and not live'"`.

## Documentation map and observed verification

`README.md` links the source requirements (`docs/input-requirements.md`), build contract (`docs/build-contract.md`), traceability (`docs/traceability.md`), evidence (`docs/evidence.md`, `docs/gate-report.md`, `docs/verification.md`), runbook (`docs/demo-runbook.md`), calibration (`docs/calibration.md`), gap analysis (`docs/gap-analysis.md`), training docs `01`–`11`, reusable prompts in `prompts/`, and upstream pack copies in `docs/pack/`.

README reports the following observed local verification on Linux/WSL2, Python 3.14.4, uv 0.11.7, pytest 9.2.0, Langfuse server 4.101.0 at `http://localhost:3000`:

- `uv run pytest -q`: `114 passed`; exit `0`.
- `uv run python scripts/probe_target.py`: `target probe: 4/4 checks passed`; exit `0`.
- `RESULTS_DIR=results/final bash scripts/run_evals.sh`: exit `0`; `== all demo gates passed ==`; suite `16/16`.
- Flywheel baseline → fixed: baseline `2/16` passed, `14` bad cases (`routing 1`, `retrieval 5`, `slot 6`, `prompt 2`); fixed `16/16` passed.
- Judge calibration on 30 synthetic labeled samples: rubric exact `1.0`; live judge v3 exact `0.9667` (`29/30`), `0` errors.
- Compare baseline vs faulted (`retrieval_miss`): exit `1`; `6 scenario(s) regressed`.
- Compare baseline vs reverted: exit `0`; `OK: no regression`.
- Live Langfuse verify: `16/16` traces confirmed (`4` spans + `3` scores each).
- Langfuse prompt/dataset/experiment: prompt `hr-admin-judge` v1, dataset `hr-admin-flywheel` `16` items, experiment `16/16` passed.
- Pipeline: `== pipeline passed ==`.
- Markdown check: `71` files checked, `3` `docs/pack/` copies skipped, `0` problems.
- Rubric vs live LLM judge: `32/32` runs exact agreement; baseline `2` vs `2` passed, fixed `16` vs `16`.

README also lists hosted CI runs; treat unexecuted hosted/production claims as **NOT VERIFIED** unless observed in the environment being documented. The article’s production definition (`100` human-annotated judge samples, `300` real utterances, two-week windows) is **NOT VERIFIED** here. This POC uses `16` synthetic scenarios (one auto-ingested observed case) and `30` synthetic calibration samples with model-authored labels pending human review; a labeling queue/template is provided for real labels. UI, browser E2E, report, video, and GIF layers are omitted and recorded as not applicable.
