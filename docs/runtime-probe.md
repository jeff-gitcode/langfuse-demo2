# Runtime Probe

Observed runtime/tool probes on 2027-01-01 (WSL2, `/mnt/d/dev/langfuse-demo2`):

| Probe | Command | Observed | Status |
|---|---|---|---|
| Python | `uv run python -V` | Python 3.14.4 | OK |
| uv | `uv --version` | uv 0.11.7 | OK |
| pytest | `uv run pytest -q` | 114 passed | OK |
| Offline gate | `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh` | `== all demo gates passed ==` | OK |
| Markdown | `uv run python scripts/check_markdown.py` | 59 files checked, 3 pack copies skipped, 0 problems | OK |
| Pipeline | `uv run python scripts/pipeline.py --out-dir results/pipeline` | `== pipeline passed ==` (7 sub-steps, ~10s) | OK |
| Target probe | `uv run python scripts/probe_target.py` | 4/4 checks passed | OK |
| codegraph | `codegraph status .` | 45 files / 436 nodes / 912 edges (before P1/P2 docs) | OK |
| gitnexus | `gitnexus analyze .` / `status` | 1,301 nodes / 1,761 edges / 26 clusters / 31 flows; up-to-date | OK |
| Langfuse health | `GET http://localhost:3000/api/public/health` | `{"status":"OK","version":"4.101.0"}` | OK |
| Langfuse auth | `GET /api/public/projects` with keys | HTTP 200 | OK |
| OpenCode chat | `POST /chat/completions` model `hy4-flash` | JSON completion, reasoning tokens present | OK |
| Hosted CI | GitHub Actions | run `53125467597` on `185c885` success (`offline` job) | OK |

Notes: `codegraph_explore` MCP tool was not exposed in this harness; the CLI fallback was used (`docs/system-architecture.md`).
