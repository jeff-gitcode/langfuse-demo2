# Other — acceptance-criteria

## Purpose

`docs/acceptance-criteria/README.md` defines the acceptance contract for the system’s offline-verifiable behaviors. It is a documentation/specification module, not executable code: it maps acceptance criteria (`AC-01` through `AC-08`) to requirement IDs (`FR-*`), scenario IDs (`S1`–`S16`), and concrete pass conditions.

Use this module to determine whether a change is acceptable, which scenarios must be checked, and which behaviors must remain deterministic.

## Runtime surface

This module declares no functions, classes, APIs, or executable entry points.

- Internal calls: None
- Outgoing calls: None
- Incoming calls: None
- Execution flows: None detected

Its connections to the rest of the codebase are through requirement IDs, scenario IDs, and named verification artifacts rather than imports or function calls.

## How it works

Each row in the acceptance criteria table defines one contract:

1. **AC identifier** — stable reference such as `AC-01` or `AC-07`.
2. **Criterion** — the behavior that must hold.
3. **Requirements** — the `FR-*` requirements covered by the criterion.
4. **Scenarios** — the `S*` scenarios used to exercise the criterion.
5. **Pass condition** — the check or evidence required to accept the behavior.

The module separates the **offline gate** from **live evidence**:

- All ACs are deterministic and offline-verifiable.
- Live layers, specifically Langfuse and the live LLM judge, are additional evidence recorded separately and are never required for the offline gate.

```mermaid
flowchart LR
  AC["AC-01..AC-08"] --> FR["Referenced FR IDs"]
  AC --> SC["Scenarios S1-S16"]
  AC --> PASS["Pass conditions"]
  PASS --> OFF["Offline gate<br/>exact output, forbidden facts,<br/>trace-stage test, flywheel gate"]
  PASS --> LIVE["Additional live evidence<br/>Langfuse, live LLM judge"]
```

## Acceptance criteria

| AC | Criterion | Requirements | Scenarios | Pass condition |
|---|---|---|---|---|
| AC-01 | Keyword-less location+time questions route to bus and return latest timetable | FR-01, FR-02 | S1, S2, S15, S16 | exact output check + judge faithfulness/intent ≥ 4 |
| AC-02 | Bus answers use latest v2 times only (never archived v1 7:30 / 18:30) | FR-02, FR-06 | S2, S6, S11, S15, S16 | exact output + forbidden facts absent + judge ≥ 4 |
| AC-03 | Multi-turn proof requests keep provided slots and never re-ask | FR-03, FR-09, FR-13 | S3, S5, S9, S12, S13 | exact output + judge ≥ 4 on final turn |
| AC-04 | Ambiguous/consultative proof inputs clarify or answer policy without submitting | FR-04, FR-07 | S4, S7 | exact output (clarify behavior) + judge ≥ 4 |
| AC-05 | Out-of-scope proof purposes (落户/担保) transfer to HR | FR-16 | S10 | exact output + judge ≥ 4 |
| AC-06 | Unknown/empty input returns capability guard | FR-08, FR-20 | S8, S14 | exact output + judge ≥ 4 |
| AC-07 | Every turn records 4 trace steps; live Langfuse trace + scores verified | FR-10 | all | `test_trace_contains_four_stages`; `verify_langfuse.py` 16/16 |
| AC-08 | Low-score baseline cases attributed to four root causes; fixed clears all; regression gate behaves | FR-11, FR-12, FR-14, FR-22 | all | flywheel baseline 2/16 → fixed 16/16; faulted exits 1; reverted exits 0 |

## Key components

### Acceptance criteria rows

The table is the core component of the module. Each AC row is a self-contained acceptance contract. Contributors should treat the criterion text and pass condition together; neither is sufficient alone.

For example:

- `AC-01` covers routing and latest timetable behavior for keyword-less location+time questions.
- `AC-02` narrows bus behavior to latest v2 times only and explicitly forbids archived v1 `7:30` / `18:30`.
- `AC-03` through `AC-05` cover proof-request behavior, including slot retention, clarification without submission, and HR transfer for out-of-scope purposes.
- `AC-06` covers capability guarding for unknown or empty input.
- `AC-07` covers trace completeness and live Langfuse evidence.
- `AC-08` covers the flywheel regression gate and its expected behavior across baseline, fixed, faulted, and reverted states.

### Requirement and scenario traceability

Referenced requirement IDs:

- `FR-01`, `FR-02`, `FR-03`, `FR-04`, `FR-06`, `FR-07`, `FR-08`, `FR-09`, `FR-10`, `FR-11`, `FR-12`, `FR-13`, `FR-14`, `FR-16`, `FR-20`, `FR-22`

Scenario coverage:

- `S1`–`S16` are referenced across the AC table.
- `AC-07` and `AC-08` apply to all scenarios.

Only the `FR-*` IDs listed in the table are claimed by this module.

### Pass condition vocabulary

| Pass condition element | Meaning in this module |
|---|---|
| `exact output check` / `exact output` | Deterministic comparison against the expected output for the scenario. |
| `forbidden facts absent` | Bus answers must not contain archived v1 `7:30` / `18:30` facts. |
| `judge faithfulness/intent ≥ 4` | Judge evidence threshold recorded for `AC-01`. |
| `judge ≥ 4` / `judge ≥ 4 on final turn` | Judge evidence threshold recorded for proof, transfer, and capability-guard criteria. |
| `test_trace_contains_four_stages` | Named verification for the requirement that every turn records 4 trace steps. |
| `verify_langfuse.py` 16/16 | Live Langfuse evidence for `AC-07`. |
| `flywheel baseline 2/16 → fixed 16/16; faulted exits 1; reverted exits 0` | Regression gate expectation for `AC-08`. |

## Offline gate vs live evidence

The module explicitly states that all ACs are deterministic and offline-verifiable. Live layers are recorded separately and do not gate the offline acceptance check.

Offline verification should rely on the deterministic parts of the pass conditions:

- Exact output checks
- Forbidden fact absence
- `test_trace_contains_four_stages`
- Flywheel regression behavior: baseline `2/16`, fixed `16/16`, faulted exits `1`, reverted exits `0`

Live evidence is recorded separately:

- Live Langfuse trace and scores, checked with `verify_langfuse.py` 16/16
- Live LLM judge scores where the table records `judge ≥ 4` or `judge faithfulness/intent ≥ 4`

## Connections to the rest of the codebase

This module has no call graph edges. It connects to the rest of the codebase as an acceptance specification:

- **Bus/timetable behavior** — `AC-01`, `AC-02` define expected routing to bus, latest timetable output, and exclusion of archived v1 times.
- **Proof workflow behavior** — `AC-03`, `AC-04`, `AC-05` define slot retention, clarification/policy behavior without submission, and HR transfer for `落户`/`担保`.
- **Capability guarding** — `AC-06` defines the expected response for unknown or empty input.
- **Tracing** — `AC-07` references `test_trace_contains_four_stages` and `verify_langfuse.py`.
- **Flywheel/regression gate** — `AC-08` defines the expected baseline, fixed, faulted, and reverted outcomes.

Named verification artifacts referenced by this module:

- `test_trace_contains_four_stages`
- `verify_langfuse.py`

## Contributor guidance

When changing behavior covered by this module:

- Preserve exact outputs for the listed scenarios unless the acceptance contract itself is intentionally updated.
- For bus answers, ensure latest v2 times are used and archived v1 `7:30` / `18:30` facts never appear.
- For multi-turn proof requests, keep provided slots and never re-ask for them.
- For ambiguous or consultative proof inputs, clarify or answer policy without submitting.
- For out-of-scope proof purposes `落户`/`担保`, transfer to HR.
- For unknown or empty input, return the capability guard.
- Keep every turn recording 4 trace steps.
- Keep the flywheel regression gate behaving as specified: baseline `2/16`, fixed `16/16`, faulted exits `1`, reverted exits `0`.
- Do not make live Langfuse or live LLM judge mandatory for the offline gate; record them as separate evidence.

## Common failure modes

- Bus response includes archived v1 `7:30` / `18:30` times.
- Keyword-less location+time question fails to route to bus or returns stale timetable data.
- Multi-turn proof flow re-asks for slots already provided.
- Ambiguous or consultative proof input is submitted instead of clarified or answered as policy.
- Out-of-scope proof purpose `落户` or `担保` is not transferred to HR.
- Unknown or empty input does not return the capability guard.
- A turn records fewer or more than 4 trace steps.
- Flywheel regression gate does not produce the expected baseline, fixed, faulted, and reverted outcomes.
