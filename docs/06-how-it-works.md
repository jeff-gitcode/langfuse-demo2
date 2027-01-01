# 06 — How It Works

## Turn pipeline (`src/flywheel/app.py:44`)

1. **route** — `router.classify`: certificates (`proof`), shuttle lookup (`bus`), or `unknown`. Fixed adds a few-shot-style rule for location+time without the word shuttle.
2. **slots** — `slots.extract_slots` + `merge_slots`: proof type / purpose / copies; bus direction / date. Fixed persists provided slots in `SessionState`.
3. **retrieve** — `tools.retrieve`: token-overlap over markdown chunks. Fixed: latest timetable only, alias map (`headquarters shuttle ↔ commuter shuttle`), `top_k=5`. Baseline: stale archive ranked first, `top_k=1`.
4. **generate** — templated answers from retrieved evidence: proof approval/duration facts, timetable times, clarify questions, policy answer, out-of-scope transfer, capability guard.

Each turn records four `TraceStep`s (`route`, `slots`, `retrieve`, `generate`) and is emitted to Langfuse as nested spans only when `LANGFUSE_TRACING_ENABLED=1` (fail-open).

## Variants and faults

- `variant=fixed` (default): all four remediations on.
- `variant=baseline`: reproduces the article's four failures (misroute, stale retrieval, slot stuck, prompt ambiguity).
- Faults (`faults.py`): `wrong_answer`, `router_misroute`, `retrieval_miss`, `slot_stuck`, `prompt_ambiguity` — each disables one fix or returns a canned wrong answer.

## Judge (`src/flywheel/judge.py`)

- Dimensions `faithfulness` and `intent_accuracy`, 1–5 with reasons; pass = both ≥ `JUDGE_PASS_THRESHOLD` (default 4).
- `JUDGE_MODE=rubric` (default, offline deterministic) or `llm` (OpenCode `hy4-flash`, prompt `v3`, reference-aware, retries on empty content).
- Rubric rules: intent mismatch → 1; forbidden stale fact or conflicting duration → 2; missing key facts → similarity-based 2–4; exact/expected → 5. Faithfulness checks numeric/policy claims against user turns + retrieved context.

## Attribution (`src/flywheel/attribution.py`)

Low-score traces map to: `routing_error` (route mismatch), `slot_stuck` (purpose provided but slot missing / re-asked), `retrieval_miss` (context lacks required facts or contains stale ones), `prompt_ambiguity` (auto-submit when clarification expected), else `answer_mismatch`. Each carries evidence + remediation.

## Evolution loop

- `evals/flywheel.py::run_flywheel` → baseline/fixed reports + root-cause counts.
- `scripts/propose_fix.py` → fix proposals and regression candidates.
- `scripts/auto_add_regression.py` → accepts an observed case only when baseline fails and fixed passes, appends to `data/auto_scenarios.json` (S16).
- `scripts/prepare_regression_demo.py` + `compare_runs.py` → faulted exits 1, reverted exits 0.

## Calibration & live platform

- `docs/calibration.md` — anchors, protocol, prompt version history, label review (C7), agreement metrics.
- `scripts/sync_langfuse.py` — pushes prompt `hr-admin-judge`, dataset `hr-admin-flywheel` (16 items), runs experiment with per-item `faithfulness` / `intent_accuracy` / `pass` evaluations.
