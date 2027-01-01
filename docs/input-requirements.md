# Input Requirements (Step 0)

- **Source specification:** Data Flywheel: Using Trace and LLM-as-Judge to Make Agents More Accurate (source link intentionally omitted from this repository; fetched 2027-01-01).
- **Target repository:** `/mnt/d/dev/langfuse-demo2` (package `flywheel`, project `poc-data-flywheel`).
- **Stack constraints:** Python 3.14 / uv; Langfuse Python SDK 5.3.0 against local Langfuse 4.101.0 at `http://localhost:3000`; deterministic offline default; optional live LLM judge via OpenCode Go (`hy4-flash`).
- **Evidence scope:** Level A (offline one-command gate) + real Langfuse traces/scores as observed evidence; no UI, browser E2E, report, or video layers (recorded as not applicable).
- **Data policy:** synthetic HR handbook, shuttle timetable, and archive fixtures only; no personal data.

## Domain from the article

Enterprise HR admin assistant with two intents:

1. **Certificates** (employment certificate / income certificate): needs slots certificate type, purpose, copies; retrieval from the HR Handbook Chapter 3.
2. **Shuttle lookup**: needs slots route (R&D Park ↔ Headquarters), date; retrieval from the Shuttle Timetable.

The assistant pipeline has four stages: intent routing → slot filling → retrieval (RAG) → generation.

## Functional requirements

| ID | Requirement | Article source |
|---|---|---|
| FR-01 | Intent routing must map keyword-less commute questions (`I'm going to Headquarters tomorrow, what time is there a ride?`) to shuttle lookup, not certificates. | §2, §5 root cause 1: wrong route |
| FR-02 | Shuttle answers must use the latest timetable (v2: 8:00 …), never the archived v1 timetable (7:30). | §5 root cause 2: retrieval miss |
| FR-03 | Multi-turn slot filling must not re-ask a slot the employee already provided (`I need an income certificate for a visa` → `For a visa`). | §5 root cause 3: slot stuck |
| FR-04 | Policy questions (`Can this certificate be used for a visa?`) must be answered without submitting an application; ambiguous requests must clarify type and purpose first. | §5 root cause 4: prompt ambiguity |
| FR-05 | Definite certificate requests produce approval authority and processing time from the handbook. | §2 stage 3/4 |
| FR-06 | Both shuttle directions return direction-specific times. | §2 stage 2 route slot |
| FR-07 | Ambiguous `I need a certificate` asks for certificate type and purpose instead of auto-submitting. | §5 root cause 4 |
| FR-08 | Out-of-domain queries get the capability guard answer. | POC guard |
| FR-09 | Multi-turn certificate requests keep provided slots and honour requested copies. | §5 root cause 3 |
| FR-10 | Every turn emits trace steps: route, slots, retrieve, generate with inputs/outputs. | §3 collect trace |
| FR-11 | LLM-as-Judge scores faithfulness and intent_accuracy 1-5 with one-sentence reasons; low scores become bad cases. | §4 judge |
| FR-12 | Bad cases are attributed to one of four root causes with evidence and remediation. | §5 attribution |
| FR-13 | Judge calibration reports agreement against labeled samples. | §4 judge calibration |
| FR-14 | Fixes are verified by regression compare: old cases must not regress. | §6 evolution loop |
| FR-16 | Out-of-scope certificate purposes (household registration/guarantee) transfer to the HR service desk. | §2 stage 3 / handbook 3.1 |
| FR-17 | Date-specific shuttle queries (e.g. next Wednesday) keep the requested date in the answer. | §2 stage 2 date slot |
| FR-18 | A mid-conversation intent switch (shuttle → certificate) answers the new intent with its own slots. | §2 stage 1 / turn isolation |
| FR-19 | After a clarification question, the next turn completes the certificate request. | §5 root cause 4 |
| FR-20 | Empty input returns the capability guard answer. | POC guard |
| FR-21 | Shuttle queries without a date default to weekday timetable wording. | §2 stage 2 |
| FR-22 | Newly observed bad cases are validated (baseline fails, fixed passes) and appended to the regression set; S16 (`What time is the earliest shuttle from R&D Park to Headquarters tomorrow?`) was ingested this way. | §6 final loop: regression testing |

## Non-functional requirements

- Offline deterministic gate must run without Langfuse or network.
- Tracing and judge LLM failures must never change the answer contract (fail-open telemetry).
- Success metrics must state definitions (sample, definition, before/after, period, boundary); unexecuted items are marked **NOT VERIFIED**.

## Out of scope / NOT VERIFIED

- 100-sample human-annotated judge calibration and 300 real utterances (the article's production definition) — POC uses synthetic fixtures.
- Production prompt registry / experiment management beyond the local Langfuse dataset/experiment sync — not built.
- UI, browser E2E, video, hosted CI execution.
