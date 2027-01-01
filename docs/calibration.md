# Judge Calibration Guide

The LLM-as-Judge is not trusted until it is calibrated against human labels (article §4: "裁判本身也要被评测").

## Dimensions and anchors (1–5)

| Dimension | 5 | 3 | 2 | 1 |
|---|---|---|---|---|
| faithfulness | 全部事实性声明（发车时间、办理时限、份数、审批方）都能在用户原话或检索资料中找到依据；没有事实性声明也记 5 | 部分有依据 | — | 多数无依据或与资料矛盾 |
| intent_accuracy | 完全解决且与期望行为关键信息一致 | 方向对但缺关键信息 | 关键信息与期望矛盾（错误时间/办理时限）、答非所问、重复追问已提供槽位 | 完全未解决；路由意图与期望不一致 |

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
| v2 | question + retrieved docs + answer + reference answer | exact 0.3333, within-1 0.5556, 1 empty-content error |
| v3 | + `Agent 路由的意图 / 期望意图`; explicit anchor "no factual claims → faithfulness 5"; intent anchors for wrong times/duration/repeated slot; empty-content retry with larger token budget | 10 samples: exact 0.90, within-1 0.90, 0 errors |
| v3 + label reviews & rules (30 samples) | + C7 duration-conflict rule, C26 copies-conflict rule, C29 unknown-intent guard, expanded fixture C11–C30 | rubric exact 1.0; live exact 0.9667 (29/30), 0 errors |

### Label review 2027-01-01 — C7

C7 answer states "5 个工作日内办结" while the handbook says "1 个工作日". Label was initially `intent_accuracy = 4` (rubric similarity gave 4). Review decision: a wrong processing time is a substantive error → **label changed to 2**, and the rubric gained an explicit duration-conflict rule (any differing 工作日 duration vs expected → intent_accuracy 2). Live judge v3 already scored 2. After the change rubric and live judge both agree with the reviewed label.

### Label reviews 2027-01-01 — C26 / C29 / C12

- **C26:** answer states 2份 where expected/default is 1份. Label review: wrong copies is a key-info conflict → `intent_accuracy` 4 → **2**; rubric gained a copies-conflict rule. Live judge already scored 2.
- **C29:** out-of-domain answer `今天晴。` for unknown intent. Label review: no retrieved support → `faithfulness` 5 → **1**; rubric gained an unknown-intent guard rule. Live judge already scored 1.
- **C12 (residual disagreement):** answer mixes direction times for 总部→研发园 (8:00/18:30 belong to the other direction) while the full timetable text contains those numbers. Human/rubric `faithfulness = 5`; live judge says 3 because the facts contradict the asked direction. Recorded as an honest residual (rubric 30/30 = 1.0; live 29/30 = 0.9667); labels were not changed to force agreement.

## Current status

- Synthetic fixture (`data/judge_calibration.json`, 30 samples): rubric exact 1.0; live judge exact 0.9667 (29/30, residual C12); details in `docs/evidence.md`.
- **Real human calibration (30–100 real utterances): NOT VERIFIED** — no real labels exist in this POC; the queue/template and protocol above are prepared for it.
