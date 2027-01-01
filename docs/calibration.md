# Judge Calibration Guide

The LLM-as-Judge is not trusted until it is calibrated against human labels (article §4: "the judge itself must be evaluated").

## Dimensions and anchors (1–5)

| Dimension | 5 | 3 | 2 | 1 |
|---|---|---|---|---|
| faithfulness | All factual claims (departure times, processing durations, copies, approving party) are supported by the user turns or retrieved material; no factual claims also scores 5 | Partially supported | — | Mostly unsupported or contradicts the material |
| intent_accuracy | Fully solves the request and matches key facts in the expected behavior | Right direction but missing key information | Key facts contradict the reference (wrong time/duration/copies), off-topic, or repeats a provided slot | Does not solve it; routed intent differs from expected intent |

Anchors are shared by the offline rubric judge (`src/flywheel/judge.py::judge_rubric`) and the live judge prompt v3 (`JUDGE_PROMPT`, `JUDGE_PROMPT_VERSION = "v3"`, also pushed to Langfuse prompt `hr-admin-judge`).

## Protocol

1. **Collect samples:** real user utterances (target 100; minimum 30) with the agent's turns, routed intent, retrieved context, and answer. For synthetic smoke calibration use `data/judge_calibration.json` (30 samples, synthetic; labels are model-authored pending real human review).
2. **Export a labeling queue** (for agent runs on the scenario set):
   ```bash
   uv run python scripts/export_labeling_queue.py --out results/human/labeling_queue.json
   ```
   The queue has empty `human_faithfulness` / `human_intent_accuracy` fields. `data/human_labeling_template.json` shows the required record shape for real utterances.
3. **Human labels:** score each sample 1–5 on both dimensions without looking at the judge output. Record `labeler`, `labeled_at`, `notes`.
4. **Calibrate** (unlabeled records are skipped and counted):
   ```bash
   uv run python scripts/calibrate_judge.py --mode rubric --fixture data/judge_calibration.json --out results/flywheel/calibration.json
   uv run python scripts/calibrate_judge.py --mode llm --fixture data/judge_calibration.json --out results/live/calibration_llm.json
   ```
5. **Gate:** exact agreement and within-1 agreement are reported. If agreement is low, revise anchors / prompt version (not labels), bump `JUDGE_PROMPT_VERSION`, push the new prompt to Langfuse, and re-measure. Labels should only change when a labeler made a documented mistake.

## Version history

| Version | Change | Calibration (synthetic fixture) |
|---|---|---|
| v2 | question + retrieved docs + answer + reference answer | 10 samples: exact 0.3333 / within-1 0.5556, 1 empty-content error |
| v3 | + routed intent / expected intent; explicit anchor "no factual claims → faithfulness 5"; intent anchors for wrong times/duration/repeated slot; empty-content retry with larger token budget | 10 samples: exact 0.90 / within-1 0.90, 0 errors |
| v3 + label reviews & rules (30 samples) | + duration-conflict rule (C7), copies-conflict rule (C26), unknown-intent guard (C29), expanded fixture C11–C30 | Chinese fixture: rubric 1.0 / live 0.9667; English fixture: rubric 1.0 / live 0.8667 exact (0.9 within-1), 0 errors — disagreements C12, C18, C26, C29 documented in `docs/evidence.md` §4 |

## Label reviews — C26 / C28 / C29 / C7 / C12

- **C7:** answer states "5 working days" vs expected 1 → label `intent_accuracy` 4 → **2**; rubric has a duration-conflict rule. Live judge already scored 2.
- **C26:** answer states 2 copies vs expected/default 1 → label `intent_accuracy` 4 → **2**; rubric has a copies-conflict rule. Live judge already scored 2.
- **C28:** stale 7:30/13:00/18:00 facts are not in the retrieved latest context → label `faithfulness` 5 → **1**.
- **C29:** out-of-domain answer for unknown intent has no retrieved support → label `faithfulness` 5 → **1**; rubric has an unknown-intent guard.
- **C12 (residual disagreement):** answer mixes direction times for Headquarters→R&D Park (8:00/18:30 belong to the other direction) while the full timetable text contains those numbers. Human/rubric `faithfulness = 5`; live judge says 3 because the facts contradict the asked direction. Recorded as an honest residual; label not changed.

## Current status

- Synthetic fixture (`data/judge_calibration.json`, 30 samples, English): rubric exact 1.0; live judge exact 0.8667 / within-1 0.9 (C12, C18, C26, C29 differences documented in `docs/evidence.md` §4; v4 anchor fix proposed for the C29 off-topic loophole).
- **Real human calibration (30–100 real utterances): NOT VERIFIED** — no real labels exist in this POC; the queue/template and protocol above are prepared for it.
