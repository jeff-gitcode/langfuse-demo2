# Rubric judge vs live LLM judge

| Variant | Scored | Errors | Exact score agreement | Within-1 agreement | Pass agreement | Rubric passed | LLM passed |
|---|---|---|---|---|---|---|---|
| baseline | 16 | 0 | 100.0% | 100.0% | 100.0% | 2 | 2 |
| fixed | 16 | 0 | 100.0% | 100.0% | 100.0% | 16 | 16 |

## Disagreements

| Variant | ID | Rubric (F/I, pass) | LLM (F/I, pass) | LLM intent reason |
|---|---|---|---|---|

Live judge: OpenCode Go `hy4-flash` (`JUDGE_MODE=llm`), reference-aware prompt v3.
Synthetic scenarios only; production human calibration remains NOT VERIFIED.
