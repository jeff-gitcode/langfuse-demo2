# Acceptance Criteria

| AC | Criterion | Requirements | Scenarios | Pass condition |
|---|---|---|---|---|
| AC-01 | Keyword-less location+time questions route to bus and return latest timetable | FR-01, FR-02 | S1, S2, S15, S16 | exact output check + judge faithfulness/intent ≥ 4 |
| AC-02 | Bus answers use latest v2 times only (never archived v1 7:30 / 18:30) | FR-02, FR-06 | S2, S6, S11, S15, S16 | exact output + forbidden facts absent + judge ≥ 4 |
| AC-03 | Multi-turn proof requests keep provided slots and never re-ask | FR-03, FR-09, FR-13 | S3, S5, S9, S12, S13 | exact output + judge ≥ 4 on final turn |
| AC-04 | Ambiguous/consultative proof inputs clarify or answer policy without submitting | FR-04, FR-07 | S4, S7 | exact output (clarify behavior) + judge ≥ 4 |
| AC-05 | Out-of-scope proof purposes (household registration/guarantee) transfer to HR | FR-16 | S10 | exact output + judge ≥ 4 |
| AC-06 | Unknown/empty input returns capability guard | FR-08, FR-20 | S8, S14 | exact output + judge ≥ 4 |
| AC-07 | Every turn records 4 trace steps; live Langfuse trace + scores verified | FR-10 | all | `test_trace_contains_four_stages`; `verify_langfuse.py` 16/16 |
| AC-08 | Low-score baseline cases attributed to four root causes; fixed clears all; regression gate behaves | FR-11, FR-12, FR-14, FR-22 | all | flywheel baseline 2/16 → fixed 16/16; faulted exits 1; reverted exits 0 |

All ACs are deterministic and offline-verifiable; live layers (Langfuse, live LLM judge) are additional evidence recorded separately and never required for the offline gate.
