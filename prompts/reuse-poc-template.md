<!-- Adopted from the POC template pack (D:/dev/codeflow-demo). External `template/`, `prompts/`, and `plugins/` paths refer to the pack, not this repository. -->
# Reusable Prompt — Adapt the CodeFlow POC Template to Your Own Target

> **Scope:** This prompt is for reusing/adapting the existing CodeFlow POC template to a target repository. To build a new POC demo repository from scratch from a linked specification, use `template/poc-build-prompt.md` (`D:/dev/codeflow-demo/template/poc-build-prompt.md` in the POC template pack) with `template/rebuild-from-scratch.md` (`D:/dev/codeflow-demo/template/rebuild-from-scratch.md` in the POC template pack), or the reusable `jeff-poc-from-scratch` skill (`D:/dev/codeflow-demo/plugins/jeff-codeflow-poc-template/skills/jeff-poc-from-scratch/SKILL.md` in the POC template pack).

Pair this prompt with the template pack in this repository:

- `template/poc-build-prompt.md` (`D:/dev/codeflow-demo/template/poc-build-prompt.md` in the POC template pack) — single-entry build workflow
- `template/rebuild-from-scratch.md` (`D:/dev/codeflow-demo/template/rebuild-from-scratch.md` in the POC template pack) — phases, contracts, command manifest, exit gates
- `template/template-adoption-guide.md` (`D:/dev/codeflow-demo/template/template-adoption-guide.md` in the POC template pack) — layer selection, adapter seam, audit checklist, handoff report
- `template/starter/` (`D:/dev/codeflow-demo/template/starter/` in the POC template pack) — runnable deterministic baseline
- [`prompts/generate-system-architecture.md`](generate-system-architecture.md) — URL-driven architecture doc prompt

## Copy-paste prompt

```text
Use jeff-explore-code-skill and the CodeFlow POC template pack to adapt this POC
for the target below. Ground every change in the actual target repository and this
template; do not invent commands, outputs, thresholds, scores, reports, or evidence.

TARGET INPUTS
- Target repo/path: <TARGET_REPO_PATH_OR_URL>
- Target entry point / invocation: <CLI_COMMAND | FUNCTION | HTTP_API | LOCAL_UI | JOB>
- Target type: <deterministic app | workflow/orchestration POC | LLM app | RAG | tool agent | other>
- Evaluation/evidence goal: <what behavior or failure modes to demonstrate>
- Existing inputs/outputs/state: <answer/final state | artifacts | events | specs | trace>
- Constraints: <local-only / approved runtime / resource limits / no network / repo conventions>
- Evidence scope: <gate only (Level A) | + real UI/E2E/report | + video/GIF | + live model/eval layers (including optional full multi-role local live workflow)>
- Fixtures/data rules: <synthetic/redacted only; no secrets or real PII>
- Side effects to guard: <read-only | sandbox | temporary state | none>
- Existing code/tests/docs to preserve: <paths/commands>

WORKFLOW
1. Investigate the target first with jeff-explore-code-skill: entry points, state
   machine/domain behavior, output schemas, side effects, runtime dependencies,
   existing tests/evidence. Record evidence, assumptions, and NOT VERIFIED gaps.
2. Complete Step 0 from template/rebuild-from-scratch.md: write/update
   docs/input-requirements.md, docs/build-contract.md, docs/traceability.md.
   Record accepted vs out-of-scope layers explicitly (Level A vs Level B).
3. Write/review current-state and target-state specs (docs/current-state-spec.md,
   docs/target-state-spec.md) and a human-reviewable implementation plan before code.
4. Reuse/adapt the template's seams: workflow/role/spec/quality engine, scenario
   adapter and exact checks, one-command gate, regression compare, and evidence
   docs. Copy/adapt template/starter/ into the target root and replace the sample
   CodeFlow domain, fixtures, scenarios, checks, and docs. Do not leave sample
   domain strings behind.
5. Match layers to the target's real capabilities; omit unsupported layers and
   record why. Keep human gates, spec approval, missing-evidence handling, and
   deterministic behavior as invariants when applicable.
6. Add target-specific scenarios, negative controls/faults, regression exports,
   tests, probe, and gate updates. Keep default tests deterministic/offline unless
   a live layer is explicitly in scope.
7. Update README, docs/user-journeys/, docs/acceptance-criteria/,
   docs/test-matrix/traceability.md, docs/system-architecture.md (use
   jeff-explore-code-skill + prompts/generate-system-architecture.md), and evidence
   docs with observed results only.
8. Run the exact commands and report: offline tests, probes, full gate (final line
   == all demo gates passed ==), regression compare exits, optional E2E/report/video
   results, commit/push/hosted status, and remaining NOT VERIFIED items.

RULES
- Real target calls only; no mocked target outputs in gated tests.
- Synthetic/redacted fixtures only; no secrets, tokens, real PII, or private URLs.
- Never fabricate pass counts, scores, screenshots, reports, CI runs, or hosted status.
- Preserve existing code/tests/docs; ask one concise question only for genuinely
  blocking ambiguity. If a linked doc is inaccessible, report it rather than guessing.
```
