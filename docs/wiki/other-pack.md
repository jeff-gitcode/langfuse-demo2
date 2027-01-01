# Other — pack

## Purpose

The **Other — pack** module is a documentation and prompt bundle under `docs/pack/` for building, rebuilding, and adapting POC demo repositories from scratch. It is not executable code. Its purpose is to give developers and coding agents a single-entry workflow that turns a linked specification into an evidence-backed POC repository with deterministic gates, traceability, optional evidence layers, and honest verification reporting.

The pack is framework- and domain-agnostic. Commands and file layouts use a Python/uv reference layout (`src/<package>/`, `uv run ...`) as an example; another stack must preserve the same phase boundaries, evidence gates, and command contracts while recording the mapping in `docs/build-contract.md`.

## Source files

| File | Role |
|---|---|
| `docs/pack/poc-build-prompt.md` | Single-entry builder prompt. Defines required inputs, order of operations, command contract, Phase 0–8 evidence contract, repository/evidence contract, completion checklist, and copy-paste prompt for a coding agent. |
| `docs/pack/rebuild-from-scratch.md` | General phase playbook. Defines Step 0 linked-specification intake, decision record, minimal repository and data contracts, canonical command manifest, phase exit gates, starter templates, Phases 0–8, evidence rules, final validation checklist, phase checkpoints, Appendix A reference baseline, and provenance notes. |
| `docs/pack/template-adoption-guide.md` | Adoption guide. Defines layer selection, reuse map, adapter seam, scenarios/goldens, checks/rubrics/calibration, faults and regression compare, gate/configuration/CI, optional UI/E2E/report/video layers, audit checklist, handoff report template, system architecture documentation rules, Appendix A reference baseline, and provenance notes. |

## Runtime and call graph status

This module has no runtime entry point, classes, or functions of its own.

- Internal calls: None
- Outgoing calls: None
- Incoming calls: None
- Execution flows: No execution flows detected for this module.

The relationships below are documentation and workflow references, not runtime call edges.

```mermaid
flowchart LR
    P["poc-build-prompt.md<br/>single-entry prompt"] --> R["rebuild-from-scratch.md<br/>Step 0 + phases 0-8"]
    P --> A["template-adoption-guide.md<br/>layer selection + audit"]
    P --> S["starter/<br/>deterministic baseline"]
    P --> K["plugins/...SKILL_md["/SKILL.md"]<br/>/build-poc-from-scratch"]
    P --> PR["prompts/<br/>reusable prompt set"]
    R --> G["Generated POC<br/>docs, src, evals, scripts, CI"]
    A --> G
    S --> G
    R --> SA["prompts/generate-system-architecture.md<br/>jeff-explore-code-skill"]
    SA --> D["docs/system-architecture.md"]
```

## How it works

The pack drives a contract-first build process:

1. **Single-entry intake:** `poc-build-prompt.md` is the prompt to give a coding agent with access to the pack, the linked specification, and the target repository location.
2. **Step 0 before code:** fetch and read the linked specification, then write `docs/input-requirements.md`, `docs/build-contract.md`, and `docs/traceability.md`. Label inferred decisions `INFERRED`. Stop if a genuinely blocking ambiguity changes scope, stack/interface, data rules, or acceptance criteria.
3. **Plan and specs:** produce `docs/poc-plan.md`, `docs/current-state-spec.md`, `docs/target-state-spec.md`, `docs/implementation-prompt.md`, and relevant framework/probe notes.
4. **Phases 0–8:** implement deterministic core behavior first, then applicable probes, one-command gate, regression compare, CI, evidence docs, architecture docs, and optional UI/E2E/video/live-model layers.
5. **Final verification from the final tree:** rerun every applicable layer, record exact commands, counts, durations, exit codes, and artifacts in `evidence/verification`, refresh README/architecture status, commit cleanly, and report commit hash, remote/push state, and hosted CI status honestly.
6. **Audit and handoff:** finish with the audit checklist and handoff report from `template-adoption-guide.md`.

If comparing against a reference repository, `poc-build-prompt.md` requires using `jeff-explore-code-skill` `/gap` + `/plan` first and recording accepted vs implemented scope before coding.

## Key components

### `poc-build-prompt.md`

Provides the single copy-paste prompt and the top-level build contract. It links to:

- `rebuild-from-scratch.md` — phases, Step 0 intake, repository and data contracts, command manifest, and phase exit gates.
- `template-adoption-guide.md` — layer selection, adapter seam, checks/calibration, optional evidence layers, audit checklist, and handoff report.
- `starter/` — runnable deterministic baseline with app, scenarios, adapter, tests, gate, regression compare, CI skeleton, and docs.
- `../prompts/generate-system-architecture.md` — URL-driven prompt that uses `jeff-explore-code-skill` to generate or update `docs/system-architecture.md`.
- `../plugins/jeff-codeflow-poc-template/skills/jeff-poc-from-scratch/SKILL.md` — the same from-scratch workflow packaged as an invocable skill and `/build-poc-from-scratch` command.

It also identifies the bundled reusable prompt set in `prompts/` in the pack and `assets/prompts/` in the skill:

- `generate-system-architecture.md`
- `generate-docs.md`
- `generate-user-journey-e2e-plan.md`
- `implement-user-journey-e2e-playwright.md`
- `record-user-journey-video-evidence.md`
- `reuse-poc-template.md`

Only prompts for approved layers should be adopted or copied. Optional layer prompts do not make those layers in scope.

### Required inputs

| Input | Required | Meaning |
|---|---|---|
| Linked specification | yes | URL or path to the source requirements document |
| Target repository | yes | Clean destination path or repository name for the POC |
| Stack constraints | optional | Language, runtime, package manager, conventions, or `choose and record` |
| Evidence scope | optional | Level A `gate only`; Level B `+ real UI/E2E/Allure`; optionally `+ walkthrough video/GIF` and `+ live model/eval layers` including optional full multi-role local live workflow |
| Allowed dependencies / offline policy | optional | Local-only services/models, no cloud keys, approved libraries |
| Existing code/tests to preserve | only when extending | Paths, commands, or constraints that must not be broken |
| Architecture review URL | optional | URL passed to `jeff-explore-code-skill` to generate `docs/system-architecture.md`; defaults to the linked specification URL |
| Evidence artifact retention | optional | What small results/screenshots/exports to retain; default policy must be recorded in `docs/build-contract.md` |

### `rebuild-from-scratch.md`

Defines the general rebuild playbook:

- **Source of truth:** for an existing repository, source, docs, recorded verification outputs, and Git history; for a new POC built from a linked document, the linked document plus generated `docs/input-requirements.md` and approved specs.
- **Evidence labels:** results observed in the target environment are **VERIFIED**; anything not executed there is **NOT VERIFIED**.
- **Pack provenance and freshness:** record `assets/pack-manifest.json` `bundle_digest` in `docs/build-contract.md`. When working from a source checkout, run `python scripts/sync_plugin_template.py --check` before generation; a stale installed skill copy is a blocking environment issue.
- **System architecture document:** when architecture documentation is in scope, generate or update `docs/system-architecture.md` with `jeff-explore-code-skill` from the supplied URL using `prompts/generate-system-architecture.md` during Phase 5.

#### Step 0 — linked specification intake

Step 0 converts a document link into an evidence-backed contract before code:

1. Fetch and read the whole linked document directly. Record URL/path, retrieval date, and access result.
2. Write `docs/input-requirements.md` with source link, retrieval date, goal/problem/users, stable functional requirement IDs (`FR-01`, `FR-02`, ...), non-functional requirements, constraints, safety boundaries, interfaces, data/fixtures, UI/runtime/model dependencies, side effects, acceptance criteria, primary demo path, explicit out-of-scope items, `INFERRED` assumptions, conflicts/gaps, and blocking questions.
3. Continue only when scope, stack/interface basics, data rules, and acceptance criteria are unambiguous. Ask one consolidated list of blocking questions and stop if a missing answer changes architecture, scenarios, or gates.
4. Write `docs/build-contract.md` with selected stack, version pins, dependencies, command manifest, paths, evidence scope, and decision record.
5. Write `docs/traceability.md` mapping every `FR-*` and acceptance criterion to scenario IDs, planned tests, gate checks, and required evidence. An unmapped in-scope requirement fails final validation.

#### Decision record defaults

When the linked specification is silent, `rebuild-from-scratch.md` recommends local-first defaults recorded as `INFERRED` in `docs/input-requirements.md` and `docs/build-contract.md`:

| Decision | Default |
|---|---|
| Language/runtime | Follow existing repository or language hint; otherwise Python 3.11–3.14 with `uv` and a lockfile |
| Test/framework | Deterministic unit/integration tests first; model-based evaluation only for non-deterministic LLM output |
| Target/app runtime | Local-only service or local model runtime already verified in the environment; no cloud keys |
| Data/fixtures | Small synthetic or redacted fixtures under `data/`; no secrets or real PII |
| UI/E2E/report | Include only when the specification requires a UI or the user selects it; otherwise CLI/API gate only |
| Video/GIF | Skip unless explicitly requested; mark the layer not applicable |
| CI | Create a workflow skeleton; hosted execution is **NOT VERIFIED** until observed |

Forbidden decisions include adding cloud services, credentials, or real personal data; claiming verification without running the command; and changing documented out-of-scope behavior.

### `template-adoption-guide.md`

Explains how to adapt the template to a different target application, service, agent, or POC. It defines:

- **Adoption flow:** linked spec or target repo → inspect real entry points and outputs → choose applicable layers → write specs + build contract → implement adapter seam → add scenarios and applicable checks → probes/gate/regression/CI → optional UI/E2E/report/video → audit and handoff with observed evidence.
- **Layer selection:** keep only layers supported by real target behavior; omit or mark the rest not applicable.
- **Reuse map:** what to keep vs replace across core app, tools/adapters, fixtures, adapter seam, scenarios, rubrics, evaluator registry, suites, faults, gate scripts, UI/E2E/video, docs, README, and prompts.
- **Adapter contract:** the central change when adopting the template.
- **Checks, rubrics, and evaluator calibration:** how to choose deterministic, semantic, binary, trajectory, component, and conversational checks.
- **Faults, negative controls, and regression compare:** how to prove gated checks fail under injected faults and pass when reverted.
- **Gate, configuration, and CI:** how to keep offline tests green, declare external CLIs, expose explicit CI steps, and report hosted execution honestly.
- **Optional UI/E2E/report/video evidence:** how to implement real browser journeys and media evidence only when selected.
- **Audit checklist and handoff report template:** final review and reporting structure.
- **System architecture documentation:** rules for generating or updating `docs/system-architecture.md`.

## Connections to the rest of the codebase

The pack is not imported by runtime code. It connects through documented paths, prompts, skills, and generated artifacts.

| Connected area | Relationship |
|---|---|
| `../prompts/generate-system-architecture.md` | URL-driven architecture prompt used in Phase 5 with `jeff-explore-code-skill` to generate or update `docs/system-architecture.md`. |
| `prompts/` in the pack and `assets/prompts/`
