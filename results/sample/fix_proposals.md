# Fix proposals

- Source report: `results/final/flywheel/baseline.json`
- Variant: `baseline` · judge: `rubric`
- Bad cases: 14 / 16

## routing_error (1 case(s))

**Suggested changes**

- Add few-shot examples / regex rules to the fixed router in `src/flywheel/router.py` so keyword-less questions route to the right intent.
- Add the user utterances below to the few-shot set and rerun regression.

**Cases and evidence**

| ID | Input | Evidence |
|---|---|---|
| S1 | I'm going to Headquarters tomorrow, what time is there a ride? | Intent node output 'proof', expected 'bus' (rule 'baseline_vague_fallback'). |

**Concrete regression inputs to keep**

- `S1`: ["I'm going to Headquarters tomorrow, what time is there a ride?"] → expected `R&D Park→Headquarters shuttle tomorrow departure times: 8:00, 9:00, 13:30, 18:30.`

## retrieval_miss (5 case(s))

**Suggested changes**

- Update `data/knowledge/` to the latest version and make sure archived files never enter the live index.
- Add alias mappings in `src/flywheel/tools.py::ALIASES`; raise `RETRIEVAL_TOP_K` if needed.
- Check that retrieved chunks contain the expected facts and no stale facts.

**Cases and evidence**

| ID | Input | Evidence |
|---|---|---|
| S2 | What time is the shuttle from R&D Park to Headquarters tomorrow? | Intent and slots are correct, but missing ['13:30', '18:30']; retrieved stale facts ['7:30'] (sources: ['bus_timetable_v1.md#Route: R&D Park → Headquarters']). |
| S6 | What time is tomorrow's shuttle from Headquarters back to R&D Park? | Intent and slots are correct, but missing ['19:00']; retrieved stale facts ['18:30'] (sources: ['bus_timetable_v1.md#Route: Headquarters → R&D Park']). |
| S11 | What time is the shuttle from R&D Park to Headquarters next Wednesday? | Intent and slots are correct, but missing ['next Wednesday']; retrieved stale facts ['7:30'] (sources: ['bus_timetable_v1.md#Route: R&D Park → Headquarters']). |
| S15 | What time is the headquarters shuttle? | Intent and slots are correct, but retrieved stale facts ['7:30'] (sources: ['bus_timetable_v1.md#Route: R&D Park → Headquarters']). |
| S16 | What time is the earliest shuttle from R&D Park to Headquarters tomorrow? | Intent and slots are correct, but retrieved stale facts ['7:30'] (sources: ['bus_timetable_v1.md#Route: R&D Park → Headquarters']). |

**Concrete regression inputs to keep**

- `S2`: ['What time is the shuttle from R&D Park to Headquarters tomorrow?'] → expected `R&D Park→Headquarters shuttle tomorrow departure times: 8:00, 9:00, 13:30, 18:30.`
- `S6`: ["What time is tomorrow's shuttle from Headquarters back to R&D Park?"] → expected `Headquarters→R&D Park shuttle tomorrow departure times: 8:30, 10:00, 14:00, 19:00.`
- `S11`: ['What time is the shuttle from R&D Park to Headquarters next Wednesday?'] → expected `R&D Park→Headquarters shuttle next Wednesday departure times: 8:00, 9:00, 13:30, 18:30.`
- `S15`: ['What time is the headquarters shuttle?'] → expected `R&D Park→Headquarters shuttle weekday departure times: 8:00, 9:00, 13:30, 18:30.`
- `S16`: ['What time is the earliest shuttle from R&D Park to Headquarters tomorrow?'] → expected `R&D Park→Headquarters shuttle tomorrow departure times: 8:00, 9:00, 13:30, 18:30.`

## slot_stuck (6 case(s))

**Suggested changes**

- Write user-provided slots back into the session in `src/flywheel/slots.py::merge_slots`; never re-ask filled slots.
- Multi-turn test: each slot is asked at most once.

**Cases and evidence**

| ID | Input | Evidence |
|---|---|---|
| S3 | I need an income certificate for a visa / For a visa | The user already stated a purpose in ('I need an income certificate for a visa', 'For a visa'), but slot purpose=None; the agent keeps re-asking. |
| S5 | Please issue an employment certificate for a loan, 2 copies | The user already stated a purpose in ('Please issue an employment certificate for a loan, 2 copies',), but slot purpose=None; the agent keeps re-asking. |
| S9 | I need an income certificate for a loan, 3 copies | The user already stated a purpose in ('I need an income certificate for a loan, 3 copies',), but slot purpose=None; the agent keeps re-asking. |
| S10 | I need an employment certificate for household registration | The user already stated a purpose in ('I need an employment certificate for household registration',), but slot purpose=None; the agent keeps re-asking. |
| S12 | What time is the shuttle from R&D Park to Headquarters tomorrow? / I need an employment certificate for a loan | The user already stated a purpose in ('What time is the shuttle from R&D Park to Headquarters tomorrow?', 'I need an employment certificate for a loan'), but slot purpose=None; the agent keeps re-asking. |
| S13 | I need a certificate / An employment certificate, for a visa | The user already stated a purpose in ('I need a certificate', 'An employment certificate, for a visa'), but slot purpose=None; the agent keeps re-asking. |

**Concrete regression inputs to keep**

- `S3`: ['I need an income certificate for a visa', 'For a visa'] → expected `An income certificate (purpose: visa) can be issued, 1 copy; it requires finance review and is completed within 3 working days.`
- `S5`: ['Please issue an employment certificate for a loan, 2 copies'] → expected `An employment certificate (purpose: loan) can be issued, 2 copies; it requires department manager approval and is completed within 1 working day.`
- `S9`: ['I need an income certificate for a loan, 3 copies'] → expected `An income certificate (purpose: loan) can be issued, 3 copies; it requires finance review and is completed within 3 working days.`
- `S10`: ['I need an employment certificate for household registration'] → expected `Certificates for household registration are not available through self-service; please contact the HR service desk.`
- `S12`: ['What time is the shuttle from R&D Park to Headquarters tomorrow?', 'I need an employment certificate for a loan'] → expected `An employment certificate (purpose: loan) can be issued, 1 copy; it requires department manager approval and is completed within 1 working day.`
- `S13`: ['I need a certificate', 'An employment certificate, for a visa'] → expected `An employment certificate (purpose: visa) can be issued, 1 copy; it requires department manager approval and is completed within 1 working day.`

## prompt_ambiguity (2 case(s))

**Suggested changes**

- Tighten the system prompt / generation branch: clarify type and purpose when information is incomplete; policy questions get a policy answer without submitting an application.

**Cases and evidence**

| ID | Input | Evidence |
|---|---|---|
| S4 | Can this certificate be used for a visa? | Intent/retrieval are correct, but generation branch is 'auto_submit': it submitted/answered directly when clarification was required. |
| S7 | I need a certificate | Intent/retrieval are correct, but generation branch is 'auto_submit': it submitted/answered directly when clarification was required. |

**Concrete regression inputs to keep**

- `S4`: ['Can this certificate be used for a visa?'] → expected `Both employment and income certificates can be used for a visa application; tell me which certificate you need and its purpose, and I will start the application.`
- `S7`: ['I need a certificate'] → expected `Which certificate do you need (employment certificate or income certificate), and what is the purpose?`

