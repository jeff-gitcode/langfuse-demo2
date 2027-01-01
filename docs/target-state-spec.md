# Target State Spec (next iterations)

## Goal state
A reusable, honest data-flywheel POC that a reader can run offline, inspect live in Langfuse, and extend with real labels/data without changing the contract.

## Target capabilities and acceptance
| Target | Acceptance | Status |
|---|---|---|
| Real judge calibration | 30–100 human-labeled utterances; exact/within-1 agreement reported with 口径; prompt version bumped if anchors change | Tooling ready (`docs/calibration.md`, `data/human_labeling_template.json`); real labels **NOT VERIFIED** |
| Live-LLM regression gate | `prepare_regression_demo.py --judge-mode llm` / opt-in gate path; offline gate stays rubric | Not implemented (**optional**) |
| Hosted CI verified | remote configured; `ci.yml` green run ID recorded | No remote (**NOT VERIFIED**) |
| Published reuse assets | prompts/commands/skill linked; pack copies and external references explicit | Done in P1/P2 |
| Optional gitnexus wiki | `docs/wiki/` generated and links validated if docs publication is wanted | Not run (**optional**) |
| Optional UI/E2E/video | real dashboard/E2E/report/video only if demo audience requires | Not in scope (recorded) |

## Non-goals
- Cloud keys, real PII, production deployment, model fine-tuning.
- Browser UI or video layers for a backend/CLI flywheel demo unless scope changes.

## Definition of done for this repo
- Offline gate green with observed numbers; no NOT VERIFIED claims disguised as verified; `docs/gap-analysis.md` statuses current; working tree clean with commit/tag.
