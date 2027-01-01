# POC Plan

## Goal
Build a Langfuse-backed data-flywheel POC from the source article: Trace → LLM-as-Judge → root-cause attribution → fix → regression on a deterministic HR admin assistant (certificates / shuttle lookup).

## Scope decisions (recorded before/while building)
- Evidence scope: **Level A offline gate** + optional live Langfuse layer (traces, scores, prompt version, dataset, experiment). UI/E2E/Allure/video/Promptfoo/MCP explicitly not applicable for a backend/CLI target (`docs/build-contract.md`).
- Stack: Python 3.14 / uv / pytest; Langfuse SDK 5.3.0 against local server 4.101.0; optional OpenCode `hy4-flash` live judge.
- Determinism: rule-based target and retrieval; live judge/tracing opt-in, default off, fail-open.
- Data: synthetic HR handbook, bus timetable, archived stale timetable, calibration fixture.

## Phases executed
1. **Step 0 / scaffold** — copied `poc-demo-new` starter, renamed package to `flywheel`, wrote requirements/build contract/traceability.
2. **Target + scenarios** — 4-stage pipeline, 9 initial scenarios (article failures + guards), adapter seam, checks, gate, regression demo, CI skeleton.
3. **Judge + attribution + flywheel** — rubric/live judge with reference-aware prompt, four root causes, baseline/fixed variants, flywheel report.
4. **Live Langfuse** — trace/score verification, prompt v2→v3 support, learnings recorded.
5. **Expansion** — 15 scenarios (boundary/date/intent-switch/clarify/empty), live-judge calibration iteration (0.33 → 0.90), label review C7, rubric vs live comparison.
6. **Automation** — auto regression intake (S16), fix proposals, calibration labeling queue/template, Langfuse dataset + versioned prompt + experiment.
7. **Gap closure** — `docs/gap-analysis.md` P0 (architecture, UJ/AC/test matrix, markdown gate, AGENTS) and P1 (prompts, framework notes, lessons learned, training docs 01–11); now P2 (pipeline entry, commands/skill, residual specs/probes, v0.1.0 tag).

## Open items (after P3)
See `docs/gap-analysis.md`: G-10 GitNexus wiki publication (index done, wiki attempts blocked), real human calibration (needs real labels; residual C12), scope omissions G-1/G-7/G-8/G-9. Closed in P3: G-12 hosted CI (`53125467597`), live-LLM regression gate, 30-sample calibration expansion.
