# Gap Analysis — `langfuse-demo2` vs `D:\dev\ai-playwright-demo`

- **Date:** 2027-01-01
- **Method:** `jeff-explore-code-skill` workflow applied with the installed `codegraph` CLI fallback (the skill itself is not installed in this environment; its `/gap` + `/plan` method is defined in `docs/pack/poc-build-prompt.md` and `docs/pack/template-adoption-guide.md`).
  - `codegraph init --local-only -y .` + `codegraph sync .` in `langfuse-demo2`; `codegraph explore "run_target judge_output attribute_failure run_flywheel" -p .` → call path `run_flywheel (evals/flywheel.py:18) → make_case_for (evals/adapter.py:36) → run_target (src/flywheel/app.py:44)`; second query found 19 symbols across 4 files (note: shell script `run_evals` is not a code symbol).
  - `codegraph status .` in `ai-playwright-demo` → 52 files / 463 nodes / 987 edges; `codegraph explore "runSuite makeCaseFor runHumanGateJourney" -p .` → `runSuite (evals/runner.mjs:12) → makeCaseFor (evals/adapter.mjs:6) → runHumanGateJourney (src/cli-runner.mjs:189)`.
  - Static file reads + `git ls-files` counts + git history. Follow-up observations: `gh pr list` → `[]` (verified empty), `git blame` verified, GitNexus per-repo impact/context/query verified, hosted CI verified; still open: `codegraph_explore` MCP exposure and GitNexus wiki (see `docs/not-verified-fix-plan.md`).
- **Reference:** `/mnt/d/dev/ai-playwright-demo` HEAD `d6b653e`, 2026-12-31, remote `github.com/jeff-gitcode/ai-playwright-demo`.
- **Current:** `/mnt/d/dev/langfuse-demo2` HEAD `1525b25`, 2027-01-01, no remote, 3 local commits.

## Current state (observed)

| Metric | `langfuse-demo2` | `ai-playwright-demo` |
|---|---|---|
| Tracked files | 130 (+ codegraph/gitnexus indexes, ignored) | 164 |
| Commits | 8 + v0.2.0 batch | 24 |
| Stack | Python 3.14 / uv / pytest / Langfuse 5.3 SDK / OpenCode | Node ESM / Playwright / TypeScript / node:test / Ollama / Promptfoo |
| `src` files | 14 (`flywheel`: router, slots, app, judge, attribution, observability, …) | 10 (`cli-runner`, `mcp-runner`, `live-agent`, `report`, …) |
| `scripts` | 13 | 17 |
| Tests | 9 files (107 tests) | 11 files (+ `tests/e2e`) |
| Docs (`docs/`) | 10 md + `pack/` (3 copied pack docs) | 66 files incl. training docs 01–11, UJ/AC/test-matrix, wiki, system-architecture, gap-analysis |
| `prompts/` | absent | 7 prompt files |
| Skills / commands / plugin | absent (AGENTS.md + CLAUDE.md only, 9 lines) | `.claude/skills` (7), `.claude/commands`, `.opencode/commands`, `skills/` (2) |
| Target UI / dashboard | none (CLI only) | `target_app/server.mjs` + `dashboard.mjs` + `/api/*` |
| Browser E2E / Allure / video | none | Playwright specs + E2E config + Allure + >300s video + GIF |
| Live model / MCP / Promptfoo | live LLM judge + Langfuse traces/dataset/experiment | Ollama live agent + Promptfoo + Playwright MCP |
| Evidence scope | Level A gate + live Langfuse layer (`docs/input-requirements.md:6`, `docs/build-contract.md:50-57`) | Level A + Level B UI/E2E/Allure + video + live/Promptfoo/MCP (`docs/build-contract.md:4,18-21`) |
| Remote / hosted CI | origin `github.com/jeff-gitcode/langfuse-demo2`; hosted CI runs including `53142076396` verified | origin + hosted CI verified |

Reference gap analysis: `ai-playwright-demo/docs/gap-analysis.md` (10 rounds, G-1…G-19).

## Gap table

| ID | Gap | Evidence | Classification | Closure if parity is wanted |
|---|---|---|---|---|
| G-1 | Missing Level B UI/E2E/Allure, walkthrough video/GIF, live-model/Promptfoo/MCP layers | Our `docs/build-contract.md:50-57`, `docs/input-requirements.md:6`, `README.md:132`; ref `docs/build-contract.md:4,18-21` | **Accepted scope omission (not a defect)** — backend-only POC per adoption-guide layer matrix | Add only if the demo must show browser/video evidence; for a Langfuse data-flywheel story the live Langfuse traces/dataset/experiment are the equivalent evidence and already exist |
| G-2 | No `docs/system-architecture.md`; repo was not explored with `jeff-explore-code-skill` before this pass | `docs/` has no architecture doc; ref has `docs/system-architecture.md` generated via codegraph | **CLOSED (P0, 2027-01-01)** — `docs/system-architecture.md` written with codegraph CLI evidence (45 files / 436 nodes / 912 edges; 3 explore queries), mermaid diagrams, file:line inventory, NOT VERIFIED list |
| G-3 | Training docs 01–11 missing | ref `docs/01-overview.md` … `11-quality-checklist.md`; ours has README + 10 topical docs | **CLOSED (P1, 2027-01-01)** — `docs/01-overview.md` … `docs/11-quality-checklist.md` written and linked from README |
| G-4 | No user-journeys / acceptance-criteria / test-matrix docs | ref `docs/user-journeys/`, `docs/acceptance-criteria/`, `docs/test-matrix/`; ours only FR traceability (`docs/traceability.md`) | **CLOSED (P0, 2027-01-01)** — `docs/user-journeys/README.md`, `docs/acceptance-criteria/README.md`, `docs/test-matrix/traceability.md` added |
| G-5 | Reusable prompt library not adopted | ref `prompts/` (7 files incl. E2E/video/docs/template-reuse); ours only `docs/pack/` copies | **CLOSED (P1, 2027-01-01)** — 7 prompts adopted under `prompts/` (6 pack prompts + `build-poc-from-scratch.md`), external pack links annotated, README linked |
| G-6 | No skills/commands/plugin bundle | ref `.claude/skills/*`, `.claude/commands/build-poc-from-scratch.md`, `.opencode/commands`, `skills/` | **CLOSED (P2, 2027-01-01)** — `.claude/commands/` + `.opencode/commands/` (`build-poc-from-scratch.md`, `reuse-poc-template.md`) adopted with explicit pack location; `skills/data-flywheel/SKILL.md` repo-local skill added |
| G-7 | No target UI / dashboard | ref `target_app/server.mjs`, `dashboard.mjs`; ours CLI + JSON only | **Scope-driven omission** | Add a thin Streamlit/FastAPI view over `results/` + Langfuse if demo needs UI |
| G-8 | No Playwright E2E / Allure / video artifacts | ref `tests/login.spec.ts`, `tests/e2e/`, `playwright*.config.ts`, `assets/user-journey.gif` | **Scope-driven omission** | Not natural for a backend/CLI target; skip or replace with Langfuse UI screenshots |
| G-9 | No Promptfoo / MCP / local-agent equivalents | ref `evals/promptfoo/`, `scripts/probe_mcp.mjs`, `run_local_agent.mjs`, `probe_live_model.mjs` | **Different-domain equivalent (not a defect)** — ours has `scripts/calibrate_judge.py --mode llm`, `compare_judges.py`, `sync_langfuse.py` (dataset + experiment) | Optional: add Promptfoo-style multi-model judge comparison if needed |
| G-10 | No wiki / GitNexus graph docs | ref `docs/wiki/` (~many pages), `.gitnexus/` indexes; ours none | **CLOSED (P4, 2027-01-01; English regen v0.4.0)** — GitNexus analysis refreshed (1,301 nodes / 1,761 edges / 26 clusters / 31 flows); `docs/wiki/` holds **10 English module pages + overview + curated index** (2 pages translated from pre-localization pages after the English module run failed them); markdown 0 problems | — |
| G-11 | No Markdown link validator | ref `scripts/check_markdown.mjs`; our gate does not check docs links | **CLOSED (P0, 2027-01-01)** — `scripts/check_markdown.py` added and wired into `scripts/run_evals.sh`; observed `10 file(s) checked, 3 pack copy(ies) skipped, 0 problem(s)` |
| G-12 | No remote / published hosted CI | `git remote -v` empty; ours 3 local commits; ref has origin + hosted run IDs | **CLOSED (P3, 2027-01-01)** — public repo `jeff-gitcode/langfuse-demo2`; hosted CI runs `53125467597`, `53126872624`, `53129458947`, `53133867976` success (`185c885`, `252e41a`, `c233280`, `c651fa0`) | — |
| G-13 | Thin AGENTS.md / CLAUDE.md | ours 9 lines; ref 5.8 KB / 4.6 KB with commands, conventions, tooling rules | **CLOSED (P0, 2027-01-01)** — `AGENTS.md` / `CLAUDE.md` expanded with commands, live-layer rules, conventions, map |
| G-14 | Reflective/process docs missing | ref has `current-state-spec`, `target-state-spec`, `lessons-learned`, `experience`, `framework-notes`, `poc-plan`, `implementation-prompt`, `runtime-probe`, `live-model-probe`; ours has evidence/gate/verification/runbook/calibration | **CLOSED (P1+P2, 2027-01-01)** — `framework-notes.md`, `lessons-learned.md`, `experience.md`, `poc-plan.md`, `current-state-spec.md`, `target-state-spec.md`, `implementation-prompt.md`, `runtime-probe.md`, `live-model-probe.md` added |
| G-15 | Layout deviations from starter | Ours: package `src/flywheel` (renamed from `poc_demo`), `docs/pack/` copies, `langfuse`/`openai`/`python-dotenv` deps, `results/sample` snapshots only | **Documented deviation (not a defect)** — `docs/build-contract.md` mapping table; reference documents its Node-stack deviation the same way | None |
| G-16 | No single-command `pipeline` entry equivalent | ref `npm run pipeline` (`src/cli.mjs`) solidifies cases → tests; ours has `scripts/run_evals.sh` gate + `run_flywheel.py` | **CLOSED (P2, 2027-01-01)** — `scripts/pipeline.py` runs suite → flywheel → fixes → calibration → regression; observed `== pipeline passed ==` |

## P0 closure (2027-01-01)

Closed after this analysis: **G-2** (`docs/system-architecture.md` via codegraph CLI), **G-4** (`docs/user-journeys/`, `docs/acceptance-criteria/`, `docs/test-matrix/traceability.md`), **G-11** (`scripts/check_markdown.py` in the gate; skips verbatim `docs/pack/` upstream copies), **G-13** (expanded `AGENTS.md`/`CLAUDE.md`). Re-ran offline gate after closure: see `docs/gate-report.md` for current observed counts.

Still open: G-3 training docs 01–11, G-5 prompt library, G-6 skills/commands bundle, G-10 wiki, G-14 reflective docs, G-16 pipeline entry; G-12 remote/hosted CI; scope-driven G-1/G-7/G-8/G-9 remain recorded omissions; G-15 is a documented deviation.

## P1 closure (2027-01-01)

Closed after P0: **G-3** (training docs 01–11), **G-5** (7 reusable prompts adopted under `prompts/`), **G-14 partial** (`docs/framework-notes.md`, `docs/lessons-learned.md`). Added 17 markdown files (prompts/notes/training docs); markdown check now covers them. Remaining open: G-6 skills/commands bundle (optional), G-10 gitnexus wiki (optional), G-14 residual specs, G-16 pipeline entry; G-12 remote/hosted CI; scope-driven G-1/G-7/G-8/G-9 remain recorded omissions; G-15 documented deviation.

## P2 closure (2027-01-01)

Closed: **G-6** commands + repo-local skill, **G-14** residual specs/probes, **G-16** `scripts/pipeline.py`. Markdown checker extended to `prompts/`, `skills/`, `.claude/commands/`, `.opencode/commands/` (45 md files checked, 0 problems). Observed pipeline run: `== pipeline passed ==` (suite, flywheel, fixes, calibration, regression; ~10s). Remaining open: G-10 gitnexus wiki (optional), G-12 remote/hosted CI (authorization), real human calibration (needs real labels), live-LLM regression gate (optional); scope-driven G-1/G-7/G-8/G-9 are recorded omissions; G-15 is a documented deviation. Tagged `v0.1.0`.

## P3 closure (2027-01-01)

Closed: **G-12** hosted CI verified (`53133867976` on `c651fa0`, `53129458947` on `c233280`, `53126872624` on `252e41a`; earlier `53125467597` on `185c885`); **live-LLM regression gate** (opt-in `--judge-mode llm`; baseline 16/16, faulted 10/16 → compare exit 1, reverted 16/16 → exit 0); **calibration depth** expanded 10 → 30 synthetic labeled samples with label reviews (rubric 1.0; live 0.9667 on the Chinese fixture, 0.8667 exact / 0.9 within-1 after English localization — residuals C12/C18/C26/C29 documented). **G-10** was completed in P4 and regenerated in English for v0.4.0: 10 module pages + overview + curated index under `docs/wiki/` (see `docs/wiki/README.md`). Real human labels remain the only substantive **NOT VERIFIED** item requiring external input.

## P4 progress (2027-01-01, NOT VERIFIED fix plan)

- **NV-4 closed (G-10):** `scripts/opencode_proxy.py` committed; `gitnexus analyze` + `gitnexus wiki --concurrency 4` run in a git-initialised docs-free temp copy (576 nodes / 951 edges / 26 clusters / 31 flows) → 11 module pages incl. `observability-and-langfuse-integration.md`; merged with 13 Other pages into `docs/wiki/` + curated `docs/wiki/README.md`; markdown check 0 problems.
- **NV-2/NV-3 tooling done:** `scripts/run_batch_eval.py` and `scripts/recurrence_report.py` implemented + offline fixture tests; sample recurrence report `results/sample/recurrence_flywheel.json` (2 snapshots, 14 failed, recurrence 0.0). Final NV-2/NV-3 close still requires real utterances / production deployment (see `docs/not-verified-fix-plan.md`).
- **NV-5 still open** (needs editor/harness MCP install + restart).
- **NV-1 still open** (needs real 30–100 human-labeled utterances).

## Why there are "so many gaps" vs `ai-playwright-demo`

1. **Different requested evidence scope.** `ai-playwright-demo` was built and then expanded to **Level B** (real dashboard UI, Playwright E2E, Allure, >300s video + GIF, live Ollama/Promptfoo/MCP). Our brief was "a langfuse based demo" for the data-flywheel article: the adoption guide says keep only layers the target supports and record the rest — done in `docs/build-contract.md:50-57` and `docs/input-requirements.md:6`. UI/E2E/video omissions are scope decisions, not unfinished work.
2. **Different maturity stage.** The reference has **24 commits and 10 gap-closure rounds** (its `docs/gap-analysis.md` runs G-1…G-19, hosted CI and remote included). Ours has **3 commits** from a single build session; this is its first gap-analysis pass. Most of the file-count difference (`164` vs `82`) is documentation/wiki/prompts/skills/assets, not core code.
3. **Different domain artifacts.** The Playwright demo *is* a UI automation showcase, so its target app, E2E specs, Allure and video are core product. The data-flywheel demo's equivalent depth is **Langfuse traces, judge calibration, root-cause attribution, dataset + experiment, auto-regression** — layers the reference repo does not have. Our `src/` is actually larger (14 vs 10 modules).
4. **Pack phases 5–8 were not run here.** Training docs, UJ/AC/test-matrix, prompt-library adoption, wiki, architecture doc via `jeff-explore-code-skill`, publication and reusable assets were not executed in this session (some are optional per the adoption guide, some like `docs/system-architecture.md` are real checklist gaps G-2…G-6).
5. **Code, gate and contract parity is much closer than raw file counts suggest:** both repos follow the same starter contract (`evals/adapter` seam, scenarios/checks/runner, one-command gate, regression compare, evidence docs, `results/sample` snapshots, `.github/workflows/ci.yml`), and our gate is currently green (107 tests, 16 scenarios, baseline 2/16 → fixed 16/16, live Langfuse 16/16).

## Recommended closure plan (`/plan`)

**P0 — cheap, no scope change**
1. G-2: write `docs/system-architecture.md` from the codegraph index (call paths + mermaid + file:line).
2. G-13: expand `AGENTS.md` / `CLAUDE.md` with repo conventions and tool commands.
3. G-11: add `scripts/check_markdown.py` to the gate; validate all docs links (including `docs/pack/` copies).
4. G-4/G-3 (minimal): add `docs/user-journeys.md`, `docs/acceptance-criteria.md`, `docs/test-matrix.md`, and a `docs/01-…11-…` training-doc set or a `docs/training/` index.

**P1 — reuse/publish depth**
5. G-5/G-6: adopt the 7 pack prompts under `prompts/` and link from README; optional plugin/skills bundle.
6. G-10: run gitnexus and publish `docs/wiki/` if external readers need it.
7. G-14: add `docs/framework-notes.md` + `docs/lessons-learned.md`.

**P2 — only if the demo needs UI/publication**
8. G-12: add remote + verify hosted CI run.
9. G-7/G-8: add a lightweight streamlit/static results dashboard and, if really required, Playwright E2E/report/video around it.
10. G-16: add `scripts/pipeline.py` orchestration entry.

## NOT VERIFIED in this analysis

- `codegraph_explore` MCP tool (not exposed in this harness); only `codegraph` CLI was used.
- GitNexus cross-repo queries / PR / blame evidence (not run).
- Reference `ai-playwright-demo` hosted CI and Ollama/video layers were read from its docs, not re-executed.
