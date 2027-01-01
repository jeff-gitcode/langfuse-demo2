# 02 — Prerequisites

## Required (offline gate)
- WSL2/Linux shell with `bash`
- Python 3.12+ and `uv` (observed Python 3.14.4, uv 0.11.7)
- Repository at `/mnt/d/dev/langfuse-demo2` (or any path; commands are relative)

## Optional live layers
- Local Langfuse server reachable at `http://localhost:3000` (observed 4.101.0) plus project public/secret keys.
- OpenCode Go-compatible OpenAI endpoint (`OPENCODE_BASE_URL`, `OPENCODE_API_KEY`, model `hy4-flash`) for `JUDGE_MODE=llm`.
- Local `.env` (gitignored) with `LANGFUSE_*` and `OPENCODE_*` values; `.env.example` documents every variable.

## Not required
- No cloud keys, no embeddings service, no browser, no global binaries beyond `uv`/`bash`.
- Synthetic data only: `data/knowledge/`, `data/archive/`, `data/judge_calibration.json`.

Verify installation with [04-installation.md](04-installation.md).
