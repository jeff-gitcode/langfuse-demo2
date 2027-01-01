# Implementation Prompt (extend or rebuild this POC)

Use with an agent that has access to this repo and the template pack (`D:/dev/codeflow-demo/`):

```text
Use jeff-explore-code-skill to inspect this repository (codegraph fallback if MCP is unavailable:
codegraph init --local-only -y . && codegraph sync . && codegraph explore "<symbols>" -p .).
Read docs/input-requirements.md, docs/build-contract.md, docs/gap-analysis.md, docs/calibration.md,
docs/test-matrix/traceability.md, and prompts/generate-docs.md.

Goal: extend the data-flywheel POC without weakening the deterministic offline contract.

Constraints:
- Keep LANGFUSE_TRACING_ENABLED=0 and JUDGE_MODE=rubric in the offline gate; live layers remain opt-in and fail-open.
- Keep the four trace steps and TargetOutput/SessionState contracts; keep evals/adapter/checks/runner seam.
- Add/update scenarios with requirement IDs, exact checks, judge expectations, attribution expectations, and test counts.
- Calibrate the judge before trusting it; bump JUDGE_PROMPT_VERSION and record label reviews in docs/calibration.md.
- Auto-regression accepts a case only when baseline fails and fixed passes.
- Report only observed results; mark unexecuted/hosted/production claims NOT VERIFIED.

Deliverables:
1. Code + tests + data changes.
2. Updated docs (traceability, test-matrix, evidence, gate-report, verification, gap-analysis).
3. Gate run: LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh
   (exact marker == all demo gates passed ==) and markdown check.
4. Commit hash and remaining NOT VERIFIED items.
```
