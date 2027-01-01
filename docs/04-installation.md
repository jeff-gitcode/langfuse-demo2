# 04 — Installation

```bash
cd /mnt/d/dev/langfuse-demo2
uv sync
```

Optional live configuration (offline gate does not need it):

```bash
cp .env.example .env   # then fill real Langfuse/OpenCode values; never commit .env
```

Verify:

```bash
uv run pytest -q                                      # observed: 108 passed
uv run python scripts/probe_target.py                 # observed: 4/4 checks passed
uv run python scripts/check_markdown.py               # observed: 59 files checked, 3 pack copies skipped, 0 problems
RESULTS_DIR=results/final bash scripts/run_evals.sh   # observed: == all demo gates passed ==
```

## Troubleshooting
- `uv sync` tries to build module matching project name → `pyproject.toml` sets `[tool.uv.build-backend] module-name = "flywheel"`.
- Pytest temp dir locked on shared Windows temp → gate sets `PYTEST_ADDOPTS=--basetemp=.pytest-tmp`.
- `.env` with CRLF breaks shell sourcing → config loads via `python-dotenv`; write LF.
- Live Langfuse read right after emit can 404 (async ingestion) → `verify_langfuse.py` retries.

More: [lessons-learned.md](lessons-learned.md) · [demo-runbook.md](demo-runbook.md).
