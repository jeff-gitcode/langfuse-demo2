# Rubric judge vs live LLM judge

| Variant | Scored | Errors | Exact score agreement | Within-1 agreement | Pass agreement | Rubric passed | LLM passed |
|---|---|---|---|---|---|---|---|
| baseline | 16 | 0 | 87.5% | 100.0% | 100.0% | 2 | 2 |
| fixed | 16 | 0 | 100.0% | 100.0% | 100.0% | 16 | 16 |

## Disagreements

| Variant | ID | Rubric (F/I, pass) | LLM (F/I, pass) | LLM intent reason |
|---|---|---|---|---|
| baseline | S4 | (5, 2) / False | (5, 1) / False | It does not answer that both employment and income certificates can be used for a visa and instead submits an employment certificate application without confirming the needed certificate, purpose, or copies, contradicting the required response. |
| baseline | S7 | (5, 2) / False | (5, 1) / False | It does not solve the request because it submits an employment certificate without asking the required certificate type and purpose, directly violating the rule to ask first and not submit when information is incomplete. |

Live judge: OpenCode Go `hy4-flash` (`JUDGE_MODE=llm`), reference-aware prompt v3.
Synthetic scenarios only; production human calibration remains NOT VERIFIED.
