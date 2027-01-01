---
description: Adapt the CodeFlow deterministic POC template to a target application or POC
argument-hint: <target repo/path, entry point, evidence scope, constraints>
---
<!-- Adopted from the pack command; external pack root: D:/dev/codeflow-demo. -->

Use the `jeff-codeflow-poc-template` skill to adapt the CodeFlow POC template for the target below.

Target inputs:
$ARGUMENTS

Follow the skill workflow exactly:
1. Locate the template pack at `D:/dev/codeflow-demo/` (or the installed `jeff-codeflow-poc-template` skill assets). Investigate the target with `jeff-explore-code-skill` before editing; identify real entry points, state/output contracts, side effects, tests, and evidence gaps.
2. Complete linked-spec Step 0 artifacts (`docs/input-requirements.md`, `docs/build-contract.md`, `docs/traceability.md`); record accepted vs out-of-scope layers (Level A gate-only or Level B with explicit approval).
3. Write/review current-state and target-state specs and a human-reviewable implementation plan.
4. Adapt the workflow/spec/quality engine, scenario adapter, gate, regression compare, tests, and evidence docs; replace sample CodeFlow domain/fixtures/docs completely.
5. Preserve deterministic offline gates, human-gate/spec-approval invariants, and evidence honesty (`NOT VERIFIED` for unexecuted items). If full multi-role live execution is selected, add an explicit live mode that routes all role nodes through the approved local model while preserving human gates/decisions/faults and the deterministic default; add a probe check, marker-live test, and standalone workflow script, and keep generated records ignored.
6. Update README, UJ/AC/test-matrix, architecture docs, and evidence with observed commands/results only.
7. Run the applicable tests, probe, gate (`== all demo gates passed ==`), regression compare, and optional live workflow checks; report exact results, commit/push/hosted status (including skipped/manual live jobs), and remaining limitations.
