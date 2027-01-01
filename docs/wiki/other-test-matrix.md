# Other — test-matrix

`docs/test-matrix/traceability.md` is the traceability contract for the evaluation suite. It maps each scenario ID (`S1`–`S16`) to its input turns, intent, exact check, judge layers, baseline attribution, baseline/fixed outcome, and regression tests.

Source of truth: `evals/scenarios.py` (+ `data/auto_scenarios.json` for S16), `evals/adapter.py`, `evals/checks.py`, `src/flywheel/judge.py`, `src/flywheel/attribution.py`.

## Purpose

The test matrix answers three questions for contributors:

1. **What is being tested?** Each row defines a concrete user scenario, including multi-turn inputs and auto-added scenarios.
2. **How is it checked?** Each row names the exact check layer (`evals/test_e2e.py`, `e2e`, `e2e (multi-turn)`, `e2e (auto-added)`) and the judge layers that must pass.
3. **Why did baseline fail, and what does fixed behavior prove?** Baseline outcomes and attribution identify the original defect class; fixed outcomes define the expected passing state.

The matrix is documentation/specification, not executable code. It connects the scenario definitions, evaluation harness, judge, attribution/flywheel logic, unit tests, offline gate, and live verification scripts.

## How it works

Each scenario row records:

- **ID**: stable scenario identifier (`S1`–`S16`).
- **Input (turns)**: one or more user turns; `/` separates turns in multi-turn scenarios.
- **Intent**: `bus`, `proof`, or `unknown`.
- **Exact check**: the deterministic check used for the scenario.
- **Judge layers**: rubric dimensions such as `faithfulness`, `intent`, `forbidden 7:30`, `forbidden 18:30`, and `intent (clarify)`.
- **Attribution (baseline)**: baseline failure cause, or `none (passes)`.
- **Baseline / Fixed**: expected outcome for the pre-fix and fixed implementations.
- **Tests covering**: unit/contract tests that protect the behavior.

Expected variant outcomes:

- **Fixed**: `PASS` for all 16 scenarios.
- **Baseline**: `PASS` only for `S8` and `S14`; the other 14 scenarios fail and are attributed to one of four causes.

`S16` is auto-added from `data/auto_scenarios.json` and is specifically covered by `test_tooling.py::test_auto_added_scenario_is_loaded`.

## Conceptual layer map

This diagram shows traceability relationships, not a runtime call graph.

```mermaid
flowchart LR
  A["docs/test-matrix/<br/>traceability.md"] --> B["Scenario sources<br/>evals/scenarios.py<br/>data/auto_scenarios.json (S16)"]
  B --> C["Adapters/checks<br/>evals/adapter.py<br/>evals/checks.py"]
  C --> D["Deterministic e2e<br/>evals/test_e2e.py<br/>evals/test_smoke.py"]
  C --> E["Judge<br/>src/flywheel/judge.py"]
  C --> F["Attribution<br/>src/flywheel/attribution.py"]

  subgraph Offline["Offline validation"]
    D --> G["Offline gate<br/>scripts/run_evals.sh"]
    E --> G
    F --> G
  end

  subgraph Live["Live checks (not in offline gate)"]
    H["verify_langfuse.py, sync_langfuse.py,<br/>compare_judges.py, calibrate_judge.py"]
  end
```

## Scenario matrix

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

## Intent and judge layer semantics

### Intent taxonomy

| Intent | Scenarios | Behavior under test |
|---|---|---|
| `bus` | S1, S2, S6, S11, S15, S16 | Shuttle schedule routing, direction-specific retrieval, date/weekday handling, and forbidden archive times. |
| `proof` | S3, S4, S5, S7, S9, S10, S12, S13 | Proof/certificate type, purpose, copy count, multi-turn slot handling, clarification, policy questions, and out-of-scope purpose transfer to HR. |
| `unknown` | S8, S14 | Capability guard for out-of-scope or empty input; passes in both baseline and fixed. |

### Judge layers

| Judge layer | Used by | Meaning |
|---|---|---|
| `faithfulness` | S1, S2, S3, S5, S8, S9, S10, S12, S13, S14 | Answer is faithful to the expected source/behavior and does not rely on archived or unsupported content. |
| `intent` | All scenarios | Correct intent classification, routing, clarification, or guard behavior. |
| `forbidden 7:30` | S2, S11, S15, S16 | The 7:30 time must not appear for 研发园 → 总部 scenarios. |
| `forbidden 18:30` | S6 | The 18:30 time must not appear for 总部 → 研发园 scenarios. |
| `intent (clarify)` | S4, S7 | Ambiguous proof requests must ask for clarification rather than submit a proof request. |

## Check layers

| Layer | Location | Responsibility | Expected state |
|---|---|---|---|
| Unit/contract | `tests/` (11 files) — app, router, slots, tools, judge, attribution, flywheel, compare, config, tooling | Protect individual behaviors referenced in the matrix. | Fixed behavior passes; baseline failures are covered by targeted tests. |
| Deterministic e2e | `evals/test_e2e.py`, `evals/test_smoke.py` | Run scenarios through the deterministic evaluation path. | All fixed scenarios pass; baseline S1–S4 fail as negative controls. |
| Judge/rubric | `tests/test_judge.py`, `src/flywheel/judge.py` | Apply faithfulness, intent, forbidden-time, and clarification rubric layers. | All fixed pass; baseline listed fail; calibration fixture ≥ 0.9 exact; invalid mode raises. |
| Attribution/flywheel | `tests/test_attribution.py`, `tests/test_flywheel.py`, `src/flywheel/attribution.py` | Classify failures and validate flywheel behavior. | Baseline 14 bad across 4 causes; fixed 0 bad; fault retrieval_miss = S1,S2,S6,S11,S15,S16. |
| Gate | `scripts/run_evals.sh` | Offline gate: pytest, probe, markdown, suite, flywheel, fix proposals, calibration, regression faulted/reverted. | Enforces the matrix before changes are accepted. |
| Live | `scripts/verify_langfuse.py`, `scripts/sync_langfuse.py`, `scripts/compare_judges.py`, `scripts/calibrate_judge.py --mode llm` | Langfuse traces/dataset/experiment checks, judge agreement, and LLM calibration. | Not in offline gate: 16/16 traces; prompt v1, dataset 16, experiment 16/16; 32/32 exact agreement; 1.0 on synthetic fixture. |

## Attribution and fault expectations

Baseline attribution groups the 14 failing scenarios into four causes:

| Baseline cause | Scenarios | Notes |
|---|---|---|
| `routing_error` | S1 | Keyword-less bus question was routed incorrectly. |
| `retrieval_miss` | S2, S6, S11, S15, S16 | Wrong direction/archive or forbidden schedule times (`7:30`, `18:30`). |
| `slot_stuck` | S3, S5, S9, S10, S12, S13 | Proof slots fail to update or persist across turns/purposes. |
| `prompt_ambiguity` | S4, S7 | Ambiguous proof prompts require clarification instead of submission. |
| `none (passes)` | S8, S14 | Unknown/empty input guard already passes at baseline. |

Fault injection is tracked separately from baseline attribution:

- `fault retrieval_miss = S1,S2,S6,S11,S15,S16`
- `S1` is `routing_error` at baseline but is included in the `retrieval_miss` fault set.
- Fixed behavior has `0 bad` in attribution/flywheel checks.

## Gate and live verification

`scripts/run_evals.sh` is the offline gate. It runs:

- pytest
- probe
- markdown
- suite
- flywheel
- fix proposals
- calibration
- regression faulted/reverted

Live checks are separate from the offline gate:

- `scripts/verify_langfuse.py`: 16/16 traces.
- `scripts/sync_langfuse.py`: prompt v1, dataset 16, experiment 16/16.
- `scripts/compare_judges.py`: 32/32 exact agreement.
- `scripts/calibrate_judge.py --mode llm`: 1.0 on synthetic fixture.

## Maintenance

When changing scenario behavior:

1. Update the canonical scenario source: `evals/scenarios.py`, or `data/auto_scenarios.json` for auto-added `S16`.
2. Keep `evals/adapter.py` and `evals/checks.py` aligned with the scenario inputs and exact checks.
3. Update judge expectations in `src/flywheel/judge.py` and attribution expectations in `src/flywheel/attribution.py`.
4. Update the matrix row with the new input, intent, exact check, judge layers, attribution, baseline/fixed outcome, and tests covering.
5. Add or update tests in `tests/` for the affected behavior.
6. Run `scripts/run_evals.sh`.
7. If the scenario count changes, update live expectations used by `scripts/verify_langfuse.py`, `scripts/sync_langfuse.py`, and `scripts/compare_judges.py`.

Keep direction-specific forbidden times aligned with the bus scenarios: `forbidden 7:30` for 研发园 → 总部 and `forbidden 18:30` for 总部 → 研发园. Keep proof clarification and out-of-scope purpose behavior aligned with `test_app.py::test_ambiguous_proof_asks_for_type`, `test_app.py::test_policy_question_does_not_submit_proof`, and `test_app.py::test_out_of_scope_purpose_transfers_to_hr`.

## Call graph and execution flow

- Internal calls: None
- Outgoing calls: None
- Incoming calls: None
- Execution flows: No execution flows detected for this module.

This module is a documentation/specification artifact. The conceptual layer map above describes traceability relationships, not runtime calls.
