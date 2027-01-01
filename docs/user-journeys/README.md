# User Journeys

Synthetic employee journeys for the HR admin assistant POC (source article §2). Each journey maps to requirements, acceptance criteria, scenarios, and verification layers.

```mermaid
flowchart LR
    UJ1[UJ-01 Certificates] --> R[route: proof]
    R --> S[slots: type / purpose / copies]
    S -->|missing| Q[clarify or ask purpose]
    Q --> S
    S -->|complete| K[retrieve HR handbook]
    K --> G[answer with approval + duration]
    UJ2[UJ-02 Shuttle lookup] --> R2[route: bus]
    R2 --> S2[slots: direction / date]
    S2 --> K2[retrieve latest timetable]
    K2 --> G2[answer times]
    UJ3[UJ-03 Consult / boundary] --> R3[route: proof / unknown]
    R3 --> G3[policy answer / clarify / guard]
```

## UJ-01 — Request an employment/income certificate (including multi-turn slots)

- **Actor:** employee; **Preconditions:** synthetic handbook `data/knowledge/hr_handbook.md`.
- **Happy path:** `Please issue an employment certificate for a loan, 2 copies` → employment certificate / loan / 2 copies → answer `An employment certificate (purpose: loan) can be issued, 2 copies; it requires department manager approval and is completed within 1 working day.`
- **Multi-turn:** `I need an income certificate for a visa` then `For a visa` → the same complete answer on both turns (fixed); baseline repeats "What is the purpose?" (slot bug).
- **Ambiguity:** `I need a certificate` → asks type + purpose (fixed); baseline auto-submits.
- **Out of scope:** `I need an employment certificate for household registration` → `Certificates for household registration are not available through self-service; please contact the HR service desk.`
- **Scenarios:** S3, S5, S7, S9, S10, S12, S13.

## UJ-02 — Look up shuttle times (including keyword-less questions)

- **Happy path:** `What time is the shuttle from R&D Park to Headquarters tomorrow?` → `R&D Park→Headquarters shuttle tomorrow departure times: 8:00, 9:00, 13:30, 18:30.`
- **Keyword-less:** `I'm going to Headquarters tomorrow, what time is there a ride?` must route to shuttle lookup (fixed) instead of certificates (baseline).
- **Direction & date:** `What time is tomorrow's shuttle from Headquarters back to R&D Park?` → Headquarters→R&D Park times; `next Wednesday…` keeps `next Wednesday`; `What time is the headquarters shuttle?` uses weekday wording.
- **Scenarios:** S1, S2, S6, S11, S15, S16.

## UJ-03 — Consult, boundary, and unknown input

- **Policy question:** `Can this certificate be used for a visa?` → explains that both employment and income certificates can be used for a visa application and asks type/purpose; does not submit.
- **Unknown / empty:** `What's the weather like today?`, empty input → capability guard answer.
- **Scenarios:** S4, S8, S14.
