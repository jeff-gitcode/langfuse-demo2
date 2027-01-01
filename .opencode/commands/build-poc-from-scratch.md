---
description: Build a new POC demo repository from scratch from a linked specification
argument-hint: <linked spec URL/path, target repository, stack, evidence scope>
---
<!-- Adopted from the pack command; external pack root: D:/dev/codeflow-demo. -->

Use the `jeff-poc-from-scratch` skill to build a new POC demo repository from scratch for the target below.

Target inputs:
$ARGUMENTS

Follow the skill workflow:
1. Read `template/poc-build-prompt.md`, `template/rebuild-from-scratch.md`, `template/template-adoption-guide.md`, `prompts/generate-system-architecture.md`, and `template/starter/` from the installed `jeff-poc-from-scratch` skill's bundled `assets/` or the external template pack root (`D:/dev/codeflow-demo/`); stop if the pack is unavailable. Do not assume these pack paths exist inside the generated repository.
2. Establish repository hygiene (Git baseline, `AGENTS.md`/`CLAUDE.md`, pack isolation, starter adaptation).
3. Complete Step 0 (`docs/input-requirements.md`, `docs/build-contract.md`, `docs/traceability.md`) and the pre-code specs/plan.
4. Execute phases 0–8; select only approved evidence layers and preserve deterministic gate/human-gate/fault/spec invariants.
5. Run offline tests, probes, gate (`== all demo gates passed ==`), regression compare, applicable E2E/video/live/Promptfoo checks, and Markdown validation.
6. Report exact observed results, evidence paths, commit/push/hosted status, and remaining `NOT VERIFIED` items.
