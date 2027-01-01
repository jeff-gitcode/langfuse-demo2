# Framework Notes

How this POC maps to — and deviates from — the POC template pack and starter.

## Starter mapping

| Starter contract (`poc-demo-new`) | This repo |
|---|---|
| `src/poc_demo/app.py::run_target` | `src/flywheel/app.py:44` — same keyword signature plus `session`, `variant` |
| `evals/adapter.py::make_case_for` | same name; drives multi-turn `SessionState` and returns `(EvaluationCase, TargetOutput)` |
| `evals/checks.py::evaluate_case` | same exact answer + expected tools checks |
| `evals/runner.py::run_suite` | same export shape (`scenarios`, `summary`) + `variant` |
| `scripts/run_evals.sh` | same gate marker `== all demo gates passed ==`; extended with markdown check, flywheel, fix proposals, calibration, regression demo |
| `scripts/probe_target.py` | 4 checks (fixed variant) |
| `scripts/prepare_regression_demo.py`, `compare_runs.py` | same baseline/faulted/reverted semantics; fault = `retrieval_miss` |
| `docs/` evidence set | all retained and extended (calibration, system-architecture, UJ/AC/test-matrix, gap-analysis, notes, training docs 01–11) |

## Deliberate deviations (recorded in `docs/build-contract.md`)

- Package renamed `poc_demo` → `flywheel`; project name `poc-data-flywheel` with `[tool.uv.build-backend] module-name = "flywheel"`.
- Added runtime deps `langfuse==5.3.0`, `openai==3.74.1`, `python-dotenv`; `.env` is loaded with `override=False`, so explicit environment wins.
- Layer selection: backend/CLI target → UI, Playwright E2E, Allure, report, video, GIF are **not applicable** (template adoption guide §1). Optional layers added instead: Langfuse traces/scores/dataset/experiment and live LLM judge.
- `.env` copied from the sibling `langfuse-demo` for local Langfuse/OpenCode credentials; gitignored; tracing defaults to `0`.
- `docs/pack/` holds verbatim upstream pack copies whose links are relative to the pack root; `scripts/check_markdown.py` skips that directory explicitly and reports the skip count.
- `prompts/` contains the 7 adopted pack prompts; external `template/`, `prompts/`, `plugins/` references are annotated with the pack location `D:/dev/codeflow-demo/...`.

## Runtime/stack notes

- Python 3.14.4 / uv 0.11.7 / pytest 9.2.0 on WSL2; no global tools required for the offline gate.
- Deterministic retrieval is token-overlap over markdown chunks (`src/flywheel/tools.py`); no embeddings, no network.
- Tracing uses Langfuse Python SDK 5.3.0 against local Langfuse server 4.101.0 (`http://localhost:3000`); telemetry errors are swallowed (`observability.py` fail-open).
- Live judge uses OpenCode Go OpenAI-compatible endpoint (`hy4-flash`), a reasoning model: needs large `max_tokens` (3500, retry 6500) and temperature 0.
- `scripts/check_markdown.py` is stdlib-only; `codegraph` 1.6.4 was used for repository exploration (MCP `codegraph_explore` not exposed).

## Repo-exploration tooling

- `codegraph init --local-only -y .` / `codegraph sync .` (index stats in `docs/system-architecture.md`); keep `.codegraph/`/`.gitnexus/` ignored.
- `gitnexus` 1.6.12 is installed and per-repo `analyze`/`impact`/`context`/`query` are verified; wiki is partial (18 pages published, full run tracked in `docs/not-verified-fix-plan.md` NV-4).
