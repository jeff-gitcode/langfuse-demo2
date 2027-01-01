# 08 — Configuration

All variables are read in `src/flywheel/config.py` (`.env` loaded with `override=False`).

| Variable | Default | Effect |
|---|---|---|
| `DEMO_MODE` | `deterministic` | Only supported mode; other values raise |
| `AGENT_VARIANT` | `fixed` | `fixed` or `baseline` |
| `RESULTS_DIR` | `results` | Export/report root |
| `KNOWLEDGE_DIR` | `data/knowledge` | Latest markdown docs to retrieve |
| `RETRIEVAL_TOP_K` | `5` | Fixed bus retrieval depth |
| `JUDGE_MODE` | `rubric` | `rubric` (offline) / `llm` (live OpenCode) |
| `JUDGE_PASS_THRESHOLD` | `4` | Minimum score on both dimensions to pass |
| `LANGFUSE_TRACING_ENABLED` | `0` | Opt-in tracing/scores (gate forces `0`) |
| `LANGFUSE_BASE_URL` | `http://localhost:3000` | Local Langfuse |
| `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` | unset | Project keys |
| `OPENCODE_BASE_URL` | `https://opencode.ai/inference/go/openai/v1` | OpenAI-compatible endpoint |
| `OPENCODE_API_KEY` | unset | Live judge key |
| `OPENCODE_MODEL` | `hy4-flash` | Live judge model (reasoning model) |
| `OPENCODE_SESSION_ID` | `langfuse-demo2` | Session header for provider |
| `FIX_ROUTER` / `FIX_RETRIEVAL` / `FIX_SLOTS` / `FIX_PROMPT` | per variant | Per-fix overrides when no explicit variant/fault is passed |

Judge prompt version: `JUDGE_PROMPT_VERSION = "v3"` (`src/flywheel/judge.py:13`). Calibration thresholds/anchors: [calibration.md](calibration.md).
