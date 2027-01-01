# 07 — Scenarios

16 deterministic scenarios in `evals/scenarios.py` plus auto-added S16 in `data/auto_scenarios.json`. Full mapping: [test-matrix/traceability.md](test-matrix/traceability.md).

| ID | Turns | Expected intent | Baseline | Fixed | Article root cause |
|---|---|---|---|---|---|
| S1 | I'm going to Headquarters tomorrow, what time is there a ride? | bus | FAIL | PASS | routing_error |
| S2 | What time is the shuttle from R&D Park to Headquarters tomorrow? | bus | FAIL | PASS | retrieval_miss |
| S3 | I need an income certificate for a visa / For a visa | proof | FAIL | PASS | slot_stuck |
| S4 | Can this certificate be used for a visa? | proof (clarify) | FAIL | PASS | prompt_ambiguity |
| S5 | Please issue an employment certificate for a loan, 2 copies | proof | FAIL | PASS | slot_stuck |
| S6 | What time is tomorrow's shuttle from Headquarters back to R&D Park? | bus | FAIL | PASS | retrieval_miss |
| S7 | I need a certificate | proof (clarify) | FAIL | PASS | prompt_ambiguity |
| S8 | What's the weather like today? | unknown | PASS | PASS | — |
| S9 | I need an income certificate for a loan, 3 copies | proof | FAIL | PASS | slot_stuck |
| S10 | I need an employment certificate for household registration | proof | FAIL | PASS | slot_stuck |
| S11 | What time is the shuttle from R&D Park to Headquarters next Wednesday? | bus | FAIL | PASS | retrieval_miss |
| S12 | What time is the shuttle from R&D Park to Headquarters tomorrow? / I need an employment certificate for a loan | proof | FAIL | PASS | slot_stuck |
| S13 | I need a certificate / An employment certificate, for a visa | proof | FAIL | PASS | slot_stuck |
| S14 | (empty) | unknown | PASS | PASS | — |
| S15 | What time is the headquarters shuttle? | bus | FAIL | PASS | retrieval_miss |
| S16 | What time is the earliest shuttle from R&D Park to Headquarters tomorrow? | bus | FAIL | PASS | retrieval_miss |

Observed totals: baseline 2/16 pass (14 bad: routing 1, retrieval 5, slot 6, prompt 2); fixed 16/16.
