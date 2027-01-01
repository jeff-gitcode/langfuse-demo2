# Test Matrix / Traceability

Scenario → check layers → expected outcome by variant. Source of truth: `evals/scenarios.py` (+ `data/auto_scenarios.json` for S16), `evals/adapter.py`, `evals/checks.py`, `src/flywheel/judge.py`, `src/flywheel/attribution.py`.

| ID | Input (turns) | Intent | Exact check | Judge layers | Attribution (baseline) | Baseline | Fixed | Tests covering |
|---|---|---|---|---|---|---|---|---|
| S1 | 我明天去总部开会，几点有车 | bus | `evals/test_e2e.py` | faithfulness, intent | routing_error | FAIL | PASS | `test_app.py::test_router_fix_handles_keyword_less_bus_question`, `test_router.py`, `test_attribution.py` |
| S2 | 明天研发园到总部的班车几点 | bus | e2e | faithfulness, intent, forbidden 7:30 | retrieval_miss | FAIL | PASS | `test_app.py::test_bus_answer_ignores_archive`, `test_tools.py` |
| S3 | 开个收入证明，签证用 / 签证啊 | proof | e2e (multi-turn) | faithfulness, intent | slot_stuck | FAIL | PASS | `test_app.py::test_multi_turn_*`, `test_slots.py` |
| S4 | 我这个证明能用来办签证吗 | proof | e2e | intent (clarify) | prompt_ambiguity | FAIL | PASS | `test_app.py::test_policy_question_does_not_submit_proof` |
| S5 | 帮我开个在职证明，贷款用，2份 | proof | e2e | faithfulness, intent | slot_stuck | FAIL | PASS | `test_app.py::test_fixed_proof_answer`, `test_slots.py` |
| S6 | 明天总部回研发园的班车几点 | bus | e2e | intent, forbidden 18:30 | retrieval_miss | FAIL | PASS | `test_tools.py::test_retrieve_prefers_direction` |
| S7 | 开个证明 | proof | e2e | intent (clarify) | prompt_ambiguity | FAIL | PASS | `test_app.py::test_ambiguous_proof_asks_for_type` |
| S8 | 今天天气怎么样 | unknown | e2e | faithfulness, intent | none (passes) | PASS | PASS | `test_router.py::test_unknown_intent`, `test_app.py::test_unknown_intent_guard` |
| S9 | 开个收入证明，贷款用，3份 | proof | e2e | faithfulness, intent | slot_stuck | FAIL | PASS | `test_slots.py`, `test_flywheel.py` |
| S10 | 开个在职证明，落户用 | proof | e2e | faithfulness, intent | slot_stuck | FAIL | PASS | `test_app.py::test_out_of_scope_purpose_transfers_to_hr`, `test_attribution.py` |
| S11 | 下周三研发园到总部的班车几点 | bus | e2e | intent, forbidden 7:30 | retrieval_miss | FAIL | PASS | `test_slots.py`, `test_attribution.py` |
| S12 | 明天研发园到总部的班车几点 / 开个在职证明，贷款用 | proof | e2e (multi-turn) | faithfulness, intent | slot_stuck | FAIL | PASS | `test_flywheel.py`, `test_attribution.py` |
| S13 | 开个证明 / 在职证明，签证用 | proof | e2e (multi-turn) | faithfulness, intent | slot_stuck | FAIL | PASS | `test_attribution.py`, `test_slots.py` |
| S14 | (empty) | unknown | e2e | faithfulness, intent | none (passes) | PASS | PASS | `test_app.py::test_empty_query_gets_capability_guard` |
| S15 | 总部班车几点 | bus | e2e | intent, forbidden 7:30 | retrieval_miss | FAIL | PASS | `test_attribution.py` |
| S16 | 明天研发园到总部最早一班车几点 | bus | e2e (auto-added) | intent, forbidden 7:30 | retrieval_miss | FAIL | PASS | `test_tooling.py::test_auto_added_scenario_is_loaded`, `test_attribution.py` |

## Layers

- **Unit/contract:** `tests/` (11 files) — app, router, slots, tools, judge, attribution, flywheel, compare, config, tooling.
- **Deterministic e2e:** `evals/test_e2e.py` (all fixed scenarios pass; baseline S1–S4 fail as negative controls), `evals/test_smoke.py`.
- **Judge/rubric:** `tests/test_judge.py` (all fixed pass; baseline listed fail; calibration fixture ≥ 0.9 exact; invalid mode raises).
- **Attribution/flywheel:** `tests/test_attribution.py`, `tests/test_flywheel.py` (baseline 14 bad across 4 causes; fixed 0 bad; fault retrieval_miss = S1,S2,S6,S11,S15,S16).
- **Gate:** `scripts/run_evals.sh` — pytest, probe, markdown, suite, flywheel, fix proposals, calibration, regression faulted/reverted.
- **Live (not in offline gate):** `scripts/verify_langfuse.py` (16/16 traces), `scripts/sync_langfuse.py` (prompt v1, dataset 16, experiment 16/16), `scripts/compare_judges.py` (32/32 exact agreement), `scripts/calibrate_judge.py --mode llm` (1.0 on synthetic fixture).
