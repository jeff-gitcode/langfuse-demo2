# Traceability Matrix

| Requirement | Scenario(s) | Checks / Judge | Code | Article root cause |
|---|---|---|---|---|
| FR-01 keyword-less bus question | S1 | exact + judge | `router.py::classify` (`few_shot_location_time_rule`) | routing_error |
| FR-02 latest timetable / no stale archive | S2, S6 | exact + judge (forbidden `7:30`, `18:30`) | `tools.py::retrieve`, `app.py` retrieval flags | retrieval_miss |
| FR-03 no repeated purpose question | S3 | exact + judge | `slots.py::extract_slots/_extract_purpose`, `merge_slots` | slot_stuck |
| FR-04 policy question / clarify boundary | S4, S7 | exact + judge (`expected_behavior=clarify`) | `app.py` proof branch | prompt_ambiguity |
| FR-05 proof approval facts | S5, S9 | exact + judge (required facts) | `app.py::_proof_answer`, `data/knowledge/hr_handbook.md` | — |
| FR-06 both bus directions | S6 | exact + judge | `slots.py::_extract_direction`, `data/knowledge/bus_timetable.md` | retrieval_miss |
| FR-07 ambiguous proof asks type | S7 | exact + judge | `app.py` (`clarify_type`) | prompt_ambiguity |
| FR-08 out-of-domain guard | S8 | exact + judge | `app.py` unknown branch | — |
| FR-09 multi-turn slots and copies | S3, S5, S9 | exact + judge | `slots.py::_extract_copies`, `merge_slots` | slot_stuck |
| FR-10 trace steps | all | `tests/test_app.py::test_trace_contains_four_stages`, live Langfuse verify | `observability.py`, `app.py` | §3 |
| FR-11 judge dimensions | S1–S16 | `flywheel/judge.py`, flywheel runner | `judge.py` | §4 |
| FR-12 root-cause attribution | baseline failures | `tests/test_attribution.py`, flywheel report | `attribution.py` | §5 |
| FR-13 judge calibration | calibration fixture | `scripts/calibrate_judge.py`, `tests/test_judge.py::test_calibration_fixture_agrees` | `judge.py` | §4 |
| FR-14 regression gate | baseline/faulted/reverted | `scripts/prepare_regression_demo.py`, `compare_runs.py` | `compare.py` | §6, §8 |
