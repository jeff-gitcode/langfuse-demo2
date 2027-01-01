# System Architecture — `poc-data-flywheel` (Langfuse Data Flywheel POC)

- **Method:** `jeff-explore-code-skill` `/gap`-style investigation using the installed `codegraph` CLI fallback (the skill/MCP is not installed here): `codegraph init --local-only -y .`, `codegraph sync .`, `codegraph explore "run_target judge_output attribute_failure run_flywheel" -p .`, `codegraph explore "run_suite make_case_for evaluate_case" -p .`, `codegraph explore "propose_fix compare_judges calibrate_judge auto_add_regression" -p .`, plus file:line reads and git history.
- **Observed index:** codegraph 1.6.4 / `node:sqlite`: 45 files, 436 nodes, 912 edges; GitNexus 1.6.12: 1,301 nodes, 1,761 edges, 26 clusters, 31 flows (indexed commit `185c885`). **NOT VERIFIED:** `codegraph_explore` MCP tool exposure (see `docs/not-verified-fix-plan.md` NV-5), real human labels / production windows; PRs verified empty (`gh pr list` → `[]`), `git blame` verified, GitNexus per-repo impact/context/query verified, wiki 11 module pages published under `docs/wiki/`.
- **Evidence basis:** observed local runs recorded in `docs/evidence.md` (2027-01-01); inference is labelled as such.

## Part I — System Architecture

### Context

```mermaid
flowchart LR
    U[Employee utterance<br/>multi-turn] --> A[HR admin assistant<br/>deterministic pipeline]
    subgraph P["src/flywheel (target)"]
      A --> R[route] --> S[slots] --> K[retrieve] --> G[generate]
    end
    K --> KB[(data/knowledge<br/>hr_handbook.md, bus_timetable.md)]
    K -. archive excluded by fixed variant .-> AR[(data/archive<br/>bus_timetable_v1.md)]
    A --> T[TraceStep list]
    T -->|LANGFUSE_TRACING_ENABLED=1| LF[(Langfuse 4.101.0<br/>traces + scores)]
    T --> F[evals/flywheel.py<br/>run_flywheel]
    F --> J[judge.py<br/>faithfulness / intent_accuracy]
    J --> AT[attribution.py<br/>4 root causes]
    AT --> P2[propose_fix.py<br/>fix proposals]
    AT --> REG[regression set<br/>S1-S16 + auto_scenarios.json]
    LF --> DS[(dataset hr-admin-flywheel<br/>experiment run)]
    J -. optional live judge .-> OC[OpenCode Go hy4-flash]
```

### Component inventory (observed)

| Component | File:line | Responsibility |
|---|---|---|
| Target pipeline | `src/flywheel/app.py:44` (`run_target`) | One turn: route → slots → retrieve → generate; records `TraceStep`s; emits Langfuse spans when enabled |
| Intent router | `src/flywheel/router.py:21` (`classify`) | certificates / shuttle lookup / unknown; fixed adds keyword-less location+time rule |
| Slot filling / state | `src/flywheel/slots.py:62` (`extract_slots`), `:79` (`merge_slots`) | proof_type/purpose/copies; direction/date; fixed writes slots back into session |
| Retrieval | `src/flywheel/tools.py:46` (`load_chunks`), `:77` (`retrieve`), `:11` (`ALIASES`) | Deterministic token-overlap retrieval; excludes archive for fixed; stale archive ranking bug for baseline |
| Contracts | `src/flywheel/run_context.py:10,21,35` (`TraceStep`, `TargetOutput`, `SessionState`) | Shared output/trace/session shapes |
| Config | `src/flywheel/config.py:34,62,94` (`Settings`, `get_settings`, `resolve_fixes`) | Env settings, variant/fix resolution, `.env` load |
| Faults | `src/flywheel/faults.py:5` (`FAULTS`) | Negative controls and regression faults |
| Judge | `src/flywheel/judge.py:169` (`judge_rubric`), `:207` (`judge_llm`), `:267` (`judge_output`) | 1–5 scores with reasons; rubric offline, live opt-in; prompt version `v3` (`:13`) |
| Attribution | `src/flywheel/attribution.py:50` (`attribute_failure`) | Low-score trace → routing_error / retrieval_miss / slot_stuck / prompt_ambiguity with evidence/remediation |
| Observability | `src/flywheel/observability.py:42` (`emit_turn`), `:97` (`create_scores`) | Langfuse spans + scores; fail-open |
| Eval seam | `evals/adapter.py:36` (`make_case_for`), `evals/runner.py:16` (`run_suite`), `evals/checks.py:17` (`evaluate_case`) | Scenario → target call → exact checks / export |
| Flywheel | `evals/flywheel.py:18` (`run_flywheel`) | Agent run → judge → attribution → summary/root-cause counts |
| Regression | `src/flywheel/compare.py:8` (`compare_records`) | pass-to-fail / score-drop / missing-scenario comparison |

### Key call paths (codegraph)

- Gate/suite: `scripts/run_suite.py:19` → `run_suite (evals/runner.py:16)` → `make_case_for (evals/adapter.py:36)` → `run_target (src/flywheel/app.py:44)`; checks via `evaluate_case (evals/checks.py:17)`.
- Flywheel: `scripts/run_flywheel.py:86` → `run_flywheel (evals/flywheel.py:18)` → `make_case_for` → `run_target` → `judge_output (src/flywheel/judge.py:267)` → `attribute_failure (src/flywheel/attribution.py:50)`.
- Live Langfuse: `scripts/verify_langfuse.py:47` → `make_case_for` → `judge_rubric` + `create_scores` + REST trace read; `scripts/sync_langfuse.py:154` → `push_prompt (:43)` / `push_dataset (:60)` / `run_experiment (:84)`; `scripts/compare_judges.py:114` → rubric vs `judge_llm`.
- Calibration/fix loop: `scripts/calibrate_judge.py:20` → `judge_rubric`/`judge_llm`; `scripts/propose_fix.py:41` reads flywheel report; `scripts/auto_add_regression.py:53` validates via `_judge (:38)` then appends `data/auto_scenarios.json`, loaded by `evals/scenarios.py::_load_auto_scenarios`.

## Part II — Detailed Design

### Request contract (`TargetOutput`, `src/flywheel/run_context.py:21`)

`answer`, `tools_called`, `retrieval_context`/`context`, `plan`, `run_id`, `trace_id`, `trace` (tuple of `TraceStep`), `intent`, `slots`. Trace steps: `route → slots → retrieve → generate` with input/output/metadata.

### Variants and faults (`src/flywheel/config.py:94`, `src/flywheel/faults.py:5`)

| Variant / fault | Behavior |
|---|---|
| `variant=fixed` (default) | router few-shot rule; latest KB + alias + top_k=5; slot write-back; prompt clarify boundary |
| `variant=baseline` | all four article bugs: misroute, stale archive, purpose not persisted, auto-submit |
| `fault=router_misroute` / `retrieval_miss` / `slot_stuck` / `prompt_ambiguity` | disables that one fix |
| `fault=wrong_answer` | canned wrong answer (negative control) |

### Configuration (env)

| Env | Default | Purpose |
|---|---|---|
| `DEMO_MODE` | `deterministic` | only supported mode; anything else raises |
| `AGENT_VARIANT` | `fixed` | `fixed` / `baseline` |
| `RESULTS_DIR` | `results` | export/report root |
| `KNOWLEDGE_DIR` | `data/knowledge` | latest docs |
| `RETRIEVAL_TOP_K` | `5` | fixed bus retrieval depth |
| `JUDGE_MODE` | `rubric` | `rubric` (offline) / `llm` (OpenCode) |
| `JUDGE_PASS_THRESHOLD` | `4` | min score for pass (both dimensions) |
| `LANGFUSE_TRACING_ENABLED` | `0` | opt-in live tracing; gate forces `0` |
| `LANGFUSE_PUBLIC_KEY` / `SECRET_KEY` / `BASE_URL` | — / — / `http://localhost:3000` | local Langfuse |
| `OPENCODE_API_KEY` / `BASE_URL` / `MODEL` / `SESSION_ID` | — / provider URL / `hy4-flash` / `langfuse-demo2` | live judge provider |

### Data contracts

- `data/knowledge/hr_handbook.md` (Chapter 3: proof types, approvals, boundaries), `data/knowledge/bus_timetable.md` (v2, 8:00…), `data/archive/bus_timetable_v1.md` (stale 7:30…).
- `data/judge_calibration.json` — 10 synthetic labeled samples (C7 label reviewed).
- `data/observed_bad_cases.json` → `data/auto_scenarios.json` (S16) via validated intake.
- Results artifacts (gitignored): `results/<dir>/run_export.json`, `flywheel/{baseline,fixed}.json`, `report.md`, `fix_proposals.md`, `regression_candidates.json`, `calibration.json`, `regression-demo/*.json`; live: `results/live/{langfuse_verify,judge_comparison,calibration_llm,langfuse_sync}.json`. Committed snapshots: `results/sample/`.

## Part III — User Journeys & Acceptance Criteria

- Journeys: `docs/user-journeys/README.md` (UJ-01 proof request, UJ-02 bus lookup incl. keyword-less & directions, UJ-03 consult/guard/out-of-scope).
- Acceptance criteria: `docs/acceptance-criteria/README.md` (AC-01…AC-06 mapped to FR-01…FR-22 and scenarios).
- Scenario/test matrix: `docs/test-matrix/traceability.md` (S1–S16 × tests × gate steps × baseline/fixed expectation).

## Part IV — Verification Tooling Inventory

| Tool | File:line | Role in gate/live |
|---|---|---|
| Gate | `scripts/run_evals.sh:1` | pytest → probe → markdown → suite → flywheel → fix proposals → calibration → regression demo; prints exact marker |
| Probe | `scripts/probe_target.py:15,43` | 4 readiness checks (fixed variant) |
| Suite/checks | `evals/runner.py:16`, `evals/checks.py:17`, `scripts/run_suite.py:19` | exact answer/tool checks, run export |
| Flywheel | `evals/flywheel.py:18`, `scripts/run_flywheel.py:86` | judge + attribution + report |
| Fix proposals | `scripts/propose_fix.py:41` | markdown proposals + regression candidates |
| Calibration | `scripts/calibrate_judge.py:20` | rubric/live agreement vs labeled fixture |
| Judge comparison | `scripts/compare_judges.py:114` | rubric vs live judge on all scenarios |
| Regression demo | `scripts/prepare_regression_demo.py:17` (`--judge-mode rubric\|llm`), `scripts/compare_runs.py:18`, `src/flywheel/compare.py:8` | exact (gate) or judge-driven; faulted exits 1 / reverted exits 0 |
| Auto regression | `scripts/auto_add_regression.py:53`, `evals/scenarios.py::_load_auto_scenarios` | validate baseline-fail/fixed-pass then append |
| Markdown check | `scripts/check_markdown.py:55` | link/fence validation in gate (skips `docs/pack/` upstream copies) |
| Pipeline | `scripts/pipeline.py:23` | single entry: suite → flywheel → fixes → calibration → regression (`--judge-mode llm` opt-in) |
| Live Langfuse | `scripts/verify_langfuse.py:47`, `scripts/sync_langfuse.py:154` | trace/score + prompt/dataset/experiment verification |
| CI | `.github/workflows/ci.yml` | offline pytest + probe + gate; hosted runs `53125467597`, `53126872624`, `53129458947` verified |
| Tests | `tests/` (10 files), `evals/test_smoke.py`, `evals/test_e2e.py` | offline unit/contract tests |

### Git / evidence context

- Commits: `7074328` initial build, `4fe2f94` 15 scenarios + live judge v3, `1525b25` Langfuse dataset/experiment + auto regression, `da04f58` gap analysis, P0–P2 git commits, `252e41a` live regression/30-sample calibration, `c233280` partial wiki + checker, `v0.1.0`/`v0.2.0` tags. Remote: `github.com/jeff-gitcode/langfuse-demo2`; hosted CI verified.
- Observed local state: 112 tests passed; 16 scenarios (baseline 2/16, fixed 16/16); regression faulted 10/16 (6 regressed); live Langfuse 16/16 traces + experiment 16/16; calibration rubric 1.0 / live v3 0.8667 exact (0.9 within-1; 30 synthetic English samples; residuals C12/C18/C26/C29); rubric-vs-LLM baseline 87.5% exact/100% pass, fixed 100%; live-LLM regression verified (baseline 16/16, faulted 10/16, reverted 16/16). Hosted CI run `53125467597` on `185c885` success.

### Gaps, risks, limits (see `docs/gap-analysis.md`)

- **NOT VERIFIED:** real 30–100 human labels / 300 real utterances; production two-week windows; GitNexus wiki publication and PR/blame; `codegraph_explore` MCP.
- Accepted scope omissions: UI/dashboard, Playwright E2E/Allure, video/GIF, Promptfoo/MCP (backend/CLI target).
- Known documentation gaps remaining after P0: training docs 01–11, prompt library adoption, skills/README wiki, reflective docs, remote/hosted CI, optional pipeline CLI.
- Risk: live judge is stricter than rubric on edge wording; calibration fixture is synthetic — real labels may change anchors; keep prompt versioning + label-review discipline.
