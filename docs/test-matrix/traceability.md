# Test Matrix / Traceability

Scenario → check layers → expected outcome by variant. Source of truth: `evals/scenarios.py` (+ `data/auto_scenarios.json` for S16), `evals/adapter.py`, `evals/checks.py`, `src/flywheel/judge.py`, `src/flywheel/attribution.py`.

| ID | Input (turns) | Intent | Exact check | Judge layers | Attribution (baseline) | Baseline | Fixed | Tests covering |
|---|---|---|---|---|---|---|---|---|
| S1 | I'm going to Headquarters tomorrow, what time is there a ride? | bus | `evals/test_e2e.py` | faithfulness, intent | routing_error | FAIL | PASS | `test_app.py::test_router_fix_handles_keyword_less_bus_question`, `test_router.py`, `test_attribution.py` |
| S2 | What time is the shuttle from R&D Park to Headquarters tomorrow? | bus | e2e | faithfulness, intent, forbidden 7:30 | retrieval_miss | FAIL | PASS | `test_app.py::test_bus_answer_ignores_archive`, `test_tools.py` |
| S3 | I need an income certificate for a visa / For a visa | proof | e2e (multi-turn) | faithfulness, intent | slot_stuck | FAIL | PASS | `test_app.py::test_multi_turn_*`, `test_slots.py` |
| S4 | Can this certificate be used for a visa? | proof | e2e | intent (clarify) | prompt_ambiguity | FAIL | PASS | `test_app.py::test_policy_question_does_not_submit_proof` |
| S5 | Please issue an employment certificate for a loan, 2 copies | proof | e2e | faithfulness, intent | slot_stuck | FAIL | PASS | `test_app.py::test_fixed_proof_answer`, `test_slots.py` |
| S6 | What time is tomorrow's shuttle from Headquarters back to R&D Park? | bus | e2e | intent, forbidden 18:30 | retrieval_miss | FAIL | PASS | `test_tools.py::test_retrieve_prefers_direction` |
| S7 | I need a certificate | proof | e2e | intent (clarify) | prompt_ambiguity | FAIL | PASS | `test_app.py::test_ambiguous_proof_asks_for_type` |
| S8 | What's the weather like today? | unknown | e2e | faithfulness, intent | none (passes) | PASS | PASS | `test_router.py::test_unknown_intent`, `test_app.py::test_unknown_intent_guard` |
| S9 | I need an income certificate for a loan, 3 copies | proof | e2e | faithfulness, intent | slot_stuck | FAIL | PASS | `test_slots.py`, `test_flywheel.py` |
| S10 | I need an employment certificate for household registration | proof | e2e | faithfulness, intent | slot_stuck | FAIL | PASS | `test_app.py::test_out_of_scope_purpose_transfers_to_hr`, `test_attribution.py` |
| S11 | What time is the shuttle from R&D Park to Headquarters next Wednesday? | bus | e2e | intent, forbidden 7:30 | retrieval_miss | FAIL | PASS | `test_slots.py`, `test_attribution.py` |
| S12 | What time is the shuttle from R&D Park to Headquarters tomorrow? / I need an employment certificate for a loan | proof | e2e (multi-turn) | faithfulness, intent | slot_stuck | FAIL | PASS | `test_flywheel.py`, `test_attribution.py` |
| S13 | I need a certificate / An employment certificate, for a visa | proof | e2e (multi-turn) | faithfulness, intent | slot_stuck | FAIL | PASS | `test_attribution.py`, `test_slots.py` |
| S14 | (empty) | unknown | e2e | faithfulness, intent | none (passes) | PASS | PASS | `test_app.py::test_empty_query_gets_capability_guard` |
| S15 | What time is the headquarters shuttle? | bus | e2e | intent, forbidden 7:30 | retrieval_miss | FAIL | PASS | `test_attribution.py` |
| S16 | What time is the earliest shuttle from R&D Park to Headquarters tomorrow? | bus | e2e (auto-added) | intent, forbidden 7:30 | retrieval_miss | FAIL | PASS | `test_tooling.py::test_auto_added_scenario_is_loaded`, `test_attribution.py` |

## Layers

- **Unit/contract:** `tests/` (11 files) — app, router, slots, tools, judge, attribution, flywheel, compare, config, tooling.
- **Deterministic e2e:** `evals/test_e2e.py` (all fixed scenarios pass; baseline S1–S4 fail as negative controls), `evals/test_smoke.py`.
- **Judge/rubric:** `tests/test_judge.py` (all fixed pass; baseline listed fail; calibration fixture ≥ 0.9 exact; invalid mode raises).
- **Attribution/flywheel:** `tests/test_attribution.py`, `tests/test_flywheel.py` (baseline 14 bad across 4 causes; fixed 0 bad; fault retrieval_miss = S1,S2,S6,S11,S15,S16).
- **Gate:** `scripts/run_evals.sh` — pytest, probe, markdown, suite, flywheel, fix proposals, calibration, regression faulted/reverted.
- **Live (not in offline gate):** `scripts/verify_langfuse.py` (16/16 traces), `scripts/sync_langfuse.py` (prompt v2, dataset 16, experiment 16/16), `scripts/compare_judges.py` (baseline 87.5% exact / pass 100%, fixed 100%), `scripts/calibrate_judge.py --mode llm` (English fixture: exact 0.8667, within-1 0.9, residuals C12/C18/C26/C29).
