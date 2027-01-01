# Rebuild From Scratch — General POC Demo Project

- **Purpose:** Recreate a proof-of-concept (POC) demo repository and its verified evidence from a clean environment using repeatable phases, files, gates, and evidence rules.
- **Scope:** Framework- and domain-agnostic. The POC can be an agent, RAG/LLM app, API service, CLI, or UI-backed demo. Optional layers are marked; keep only the layers that match the target's real capabilities.
- **Source of truth:** for an existing repository, its source, docs, recorded verification outputs, and Git history; for a new POC built from a linked document, the linked document plus the generated `docs/input-requirements.md` and approved specs. Do not reuse another project's pass counts, timings, thresholds, or screenshots as your own claims; re-measure them in the target environment.
- **Evidence labels:** results observed in the target environment are **VERIFIED**; anything not executed there is **NOT VERIFIED**.
- **Toolchain note:** commands below show a Python/uv layout (`src/<package>/`, `uv run ...`) as an example. Keep the same phase boundaries and evidence gates if your stack uses a different runtime.
- **Reference implementation:** this guide was generalized from a verified reference POC. Its observed outcomes are preserved in [Appendix A](#appendix-a--reference-implementation-baseline) as examples only, not as requirements.
- **Starting from a doc link:** if a documentation link is supplied, follow [Build from linked specification](#build-from-linked-specification) before Phase 0. It turns the link into requirements, decisions, a repository contract, and phase gates.
- **Pack provenance and freshness:** record the bundled `assets/pack-manifest.json` `bundle_digest` in `docs/build-contract.md`. If working from a source checkout, run `python scripts/sync_plugin_template.py --check` before generation; a stale installed skill copy is a blocking environment issue, not a reason to improvise contracts.
- **System architecture document:** when architecture documentation is in scope, generate or update `docs/system-architecture.md` with `jeff-explore-code-skill` from the supplied URL using [`prompts/generate-system-architecture.md`](../prompts/generate-system-architecture.md); run it during Phase 5.

## Build from linked specification

Use this section when the task is: "Here is a document link; build the POC demo repository from scratch using this guide." A doc link is an input, not an implementation plan; Step 0 converts it into an evidence-backed contract before any code is written.

### Copy-paste build prompt

```text
Use rebuild-from-scratch.md to build a POC demo repository from scratch.
- Linked specification: <URL_OR_PATH>
- Target repository: <PATH_OR_REPO_NAME>
- Stack constraints: <language/runtime/package rules, or "choose and record">
- Evidence scope: <gate only | + real UI/E2E/report | + walkthrough video/GIF>
- Allowed dependencies / offline policy: <local-only, no secrets/cloud keys, ...>
- Existing code/tests to preserve: <none or paths/commands>
- Architecture review URL: <defaults to linked specification URL>
Follow "Build from linked specification": complete Step 0, write the requirements,
decision record, build contract, and traceability skeleton, and report blocking
questions before implementation. Then execute the phases in order, running each
exit gate and recording exact observed results. In Phase 5, generate
docs/system-architecture.md with jeff-explore-code-skill from the Architecture
review URL using prompts/generate-system-architecture.md. Do not fabricate
evidence; label unexecuted items NOT VERIFIED.
```

### Required inputs

| Input | Required | Meaning |
|---|---|---|
| Linked specification | yes | URL or path to the source requirements document; fetch and read it directly |
| Target repository path/name | yes | clean or empty destination where the POC repository will be created |
| Stack constraints | optional | language, runtime, dependency rules, conventions; if omitted choose and record a decision |
| Evidence scope | optional | gate only, UI/E2E/report, or video/GIF; infer from the specification and record the decision |
| Allowed dependencies and offline policy | optional | local-only models/services, no cloud keys, approved libraries |
| Existing code/tests to preserve | only when extending | paths, commands, or constraints that must not be broken |
| Architecture review URL | optional | URL analyzed by `jeff-explore-code-skill` to generate `docs/system-architecture.md`; defaults to the linked specification or target repository URL |

### Step 0 — Ingest and normalize the linked specification

1. Fetch and read the whole linked document directly. Record the URL/path, retrieval date, and access result. Read only linked pages needed to resolve scope, interfaces, data, or acceptance criteria.
2. Create `docs/input-requirements.md` with:
   - source link, retrieval date, and goal/problem/users
   - functional requirements with stable IDs (`FR-01`, `FR-02`, ...) and source section references
   - non-functional requirements, constraints, and safety boundaries
   - interfaces, data/fixtures, UI, runtime/model dependencies, and side effects explicitly named by the document
   - acceptance criteria and the primary demo path
   - explicit out-of-scope items
   - assumptions and inferred decisions marked `INFERRED`
   - conflicts, gaps, and blocking questions
3. Continue only when scope, stack/interface basics, data rules, and acceptance criteria are unambiguous. If a missing answer changes the architecture, scenarios, or gates, ask one consolidated list of blocking questions and stop. Do not silently invent requirements.
4. Create `docs/build-contract.md` with the selected stack, version pins, dependencies, command manifest, paths, evidence scope, and the decision record below.
5. Create `docs/traceability.md` mapping every `FR-*` and acceptance criterion to scenario IDs, planned tests, gate checks, and required evidence. Update it throughout; an unmapped in-scope requirement fails the final validation.
6. Only after Steps 0.1-0.5 are written should Phase 0 continue.

### Decision record

When the linked specification is silent, choose a sensible local-first default, label it `INFERRED` in the requirements, and record the decision and rationale in `docs/build-contract.md`.

| Decision | Default when the linked specification is silent | Record in |
|---|---|---|
| Language/runtime | Follow any existing repository or language hint; otherwise Python 3.11-3.14 with `uv` and a lockfile | `docs/build-contract.md` |
| Test/framework | Deterministic unit/integration tests first; model-based evaluation only for non-deterministic LLM output | `docs/build-contract.md` |
| Target/app runtime | Local-only service or local model runtime already verified in the environment; no cloud keys | `docs/build-contract.md` |
| Data/fixtures | Small synthetic or redacted fixtures under `data/`; no secrets or real PII | `docs/input-requirements.md` |
| UI/E2E/report | Include only when the specification requires a UI or the user selects it; otherwise CLI/API gate only | `docs/build-contract.md` |
| Video/GIF | Skip unless explicitly requested; mark the layer not applicable | `docs/build-contract.md` |
| CI | Create a workflow skeleton; hosted execution is **NOT VERIFIED** until observed | `docs/build-contract.md` |

Forbidden decisions: adding cloud services, credentials, or real personal data; claiming verification without running the command; changing documented out-of-scope behavior.

### Minimal repository contract

The Python/uv tree below is the reference layout. Another stack must provide every non-optional artifact by an equivalent path and record the mapping in `docs/build-contract.md`. Optional items may be omitted only when `docs/build-contract.md` records them as out of scope.

```text
<target-repo>/
  .env.example
  .gitignore
  pyproject.toml / uv.lock / .python-version
  README.md
  AGENTS.md / CLAUDE.md                    # optional assistant instructions
  docs/
    input-requirements.md                  # Step 0
    build-contract.md                      # Step 0
    traceability.md                        # Step 0, updated throughout
    poc-plan.md
    current-state-spec.md
    target-state-spec.md
    implementation-prompt.md
    framework-notes.md
    runtime-probe.md                       # or model-probe.md
    demo-runbook.md
    evidence.md
    gate-report.md
    verification.md
    lessons-learned.md
    experience.md
    01-overview.md ... 11-quality-checklist.md
    system-architecture.md
    architecture.md                        # or 03-architecture.md
    user-journeys/                         # optional UI layer
    acceptance-criteria/                   # optional UI layer
    test-matrix/traceability.md            # optional UI layer
  data/                                    # synthetic/redacted fixtures only
  src/<package>/
    __init__.py
    __main__.py
    config.py
    cli.py
    domain.py                              # or retrieval.py / service.py
    tools.py                               # or adapters.py when external calls exist
    run_context.py
    app.py                                 # or agent.py
    faults.py
    compare.py
    metrics.py / rubrics.py                # when evaluator/rules exist
  evals/                                   # or tests/ when no model evals apply
    scenarios.py
    adapter.py                             # make_case_for(...)
    test_e2e.py
    test_smoke.py
    test_trajectory.py                     # optional: only with real traces/tools
    test_component.py                      # optional: only with span-level cases
    test_conversational.py                 # optional: only for multi-turn targets
  tests/                                   # offline unit/integration tests
  scripts/
    run_evals.sh                           # one-command gate
    probe_evaluator.py                     # optional: only for model-based checks
    probe_target.py
    prepare_regression_demo.py
    compare_runs.py
    e2e / report / video scripts           # optional layers
  tests/e2e/                               # optional real browser journeys
  ui/app.py                                # optional real UI
  prompts/                                 # reusable prompts copied/adapted from the bundled set
    generate-system-architecture.md        # URL-driven architecture prompt (always when architecture is in scope)
    generate-docs.md                       # training docs 01-11
    reuse-poc-template.md                  # reuse/adaptation prompt
    # approved optional-layer prompts only:
    generate-user-journey-e2e-plan.md
    implement-user-journey-e2e-playwright.md
    record-user-journey-video-evidence.md
  results/.gitkeep
```

### Minimum data contracts

Use these field names or record an equivalent mapping in `docs/build-contract.md`.

| Artifact | Required fields / behavior |
|---|---|
| Scenario/golden | `id`; `input`; `expected_output` or `expected_outcome`; optional `expected_tools`/`expected_actions`; `requirement_ids`; `metadata` with `layer` and tags |
| Target output (adapter input) | `answer` or equivalent primary output; optional `tools_called`/`actions`, `retrieval_context`/`context`, `plan`, `run_id`; never fabricated when unavailable |
| Run record | `run_id`; timestamp; mode (deterministic/live); injected fault or none; per-scenario status and scores; summary pass/fail/skip counts; environment identifier |
| Regression export | Baseline, faulted-candidate, and reverted-candidate run records with stable scenario IDs and comparable metric names |
| Evidence report | Run command, exit code, environment, test counts, durations, observed outcomes, and explicit **NOT VERIFIED** items |
| Gate output | Human-readable command output ending with the exact success marker defined in the command manifest; non-zero exit on any failure |

### Canonical command manifest

Every generated POC must expose these entry points in `docs/build-contract.md`, either at the reference path or as an exact documented mapping. Entry points on the gating path may not be left as "for example."

| Entry point | Required behavior |
|---|---|
| `uv run pytest -q` or `<offline-tests>` | Exit `0` only when offline unit/integration tests pass; live and E2E tests deselected or separately marked |
| `scripts/probe_evaluator.py` or `<probe-evaluator>` | When model-based checks exist: exit `0` only when labelled good/bad cases produce the expected pass/fail results |
| `scripts/probe_target.py` or `<probe-target>` | When a live runtime exists: exit `0` only when the live path and guard/refusal case pass |
| `RESULTS_DIR=results/final bash scripts/run_evals.sh` or `<gate>` | Runs offline tests, available probes, and applicable suites; sets deterministic mode, telemetry opt-out, and results path; exits `0` only on success; final line is exactly `== all demo gates passed ==` |
| `uv run python scripts/compare_runs.py <baseline> <candidate>` or `<compare>` | Exit `0` when no regression; exit `1` on regression (pass-to-fail or score drop beyond tolerance); document the tolerance in `docs/build-contract.md` (reference default `0.05`) |
| `JOURNEY_ALLURE_DIR=... uv run pytest -m e2e tests/e2e -q` or `<e2e>` | Optional UI layer: exit `0` only when all selected real browser journeys pass |
| `<build-evidence>` | Optional media layer: exit `0` only when generated video/GIF/report artifacts pass the recorded media and visual checks |

### Phase exit gates

A phase is complete only when its required artifacts exist and the exit gate passes. If a gate fails, record the failure and fix it or stop; do not advance by marking success.

| Phase | Required artifacts | Exit gate |
|---|---|---|
| 0 | `docs/input-requirements.md`, `docs/build-contract.md`, `docs/traceability.md`, environment record | Inputs resolved or blocking questions answered; stack, evidence scope, and command manifest recorded; preflight output saved |
| 1 | `docs/framework-notes.md`, probe results, `docs/poc-plan.md`, `docs/current-state-spec.md`, `docs/target-state-spec.md`, `docs/implementation-prompt.md`, `docs/runtime-probe.md` | Every `FR-*` has at least one scenario draft; relevant probes ran with recorded observed results; no unresolved blocking question |
| 2 | Scaffold, synthetic fixtures, core source modules, `.env.example`, lockfile | Deterministic app path runs once end to end; no secrets or real PII in repository; data rules match the linked specification; external CLI/runtimes used by CI or the gate declared in manifest/lockfile |
| 3 | Scenarios, adapter seam, applicable suites, offline tests | Offline test command exits `0`; every mapped requirement has coverage or explicit not-applicable rationale; applicable suites include positive and negative/guard cases |
| 4 | Probe scripts, gate script, baseline/faulted/reverted runs, compare script, CI workflow | Gate exits `0` and prints the exact success marker; compare exits `1` faulted and `0` reverted; CI exposes explicit offline-tests and probe/target steps or jobs and installs all required CLIs; hosted CI marked **NOT VERIFIED** until observed |
| 5 | Evidence docs, training docs 01-11, `docs/system-architecture.md`, prompts, Markdown checks | Observed gate results recorded in `docs/evidence.md` and `docs/gate-report.md`; `docs/system-architecture.md` generated/updated with `jeff-explore-code-skill` from the supplied URL with evidence citations and NOT VERIFIED gaps; links/tables/placeholders/fences validate; traceability complete |
| 6 | Optional UI, E2E fixture/journeys, report helpers, UJ/AC docs | E2E command exits `0`; report browser-verified with trace viewer, screenshots, attachments; optional E2E specs excluded from the default 0-Token gate config; skipped only with recorded not-applicable rationale |
| 7 | Optional walkthrough pipeline, captions/narration/mux, verification manifest, report fixes | Media probes match the recorded output contract (>300 s where video is in scope, 0 black events, 0 narration over-slot warnings, mid-step frames checked); any un-rerun path is labelled **NOT VERIFIED**; skipped only with recorded rationale |
| 8 | README, optional GIF, prompts/skills/adoption guide, repository publication record | README quick start tested; every documented command/script/entry path resolves; small inspectable evidence committed under `results/sample/` or `assets/`; retained pack links resolve without blanket exclusions; links/tables/placeholders validate; working tree clean; remote/push state reported honestly |

### Starter templates

Use these shapes as a minimum and adapt names to the stack. They define fields, not domain logic.

```python
# src/<package>/run_context.py or app.py - minimum target output contract
@dataclass
class TargetOutput:
    answer: str
    tools_called: list[str] = field(default_factory=list)
    retrieval_context: list[str] | None = None
    context: list[str] | None = None
    plan: list[str] | None = None
    run_id: str | None = None
```

```python
# evals/scenarios.py - minimum scenario contract
@dataclass(frozen=True)
class Scenario:
    id: str
    input: str
    expected_output: str
    expected_tools: tuple[str, ...] = ()
    requirement_ids: tuple[str, ...] = ()
    metadata: dict[str, str] = field(default_factory=dict)
```

```python
# evals/adapter.py - single seam between scenarios, the real target, and tests
def make_case_for(scenario: Scenario, *, fault: str | None = None):
    out = run_target(scenario.input, fault=fault)   # real call, no hardcoded result
    case = TestCase(
        input=scenario.input,
        actual_output=out.answer,
        expected_output=scenario.expected_output,
        tools_called=out.tools_called or None,
        expected_tools=list(scenario.expected_tools) or None,
        retrieval_context=out.retrieval_context or None,
    )
    return case, out
```

```python
# src/<package>/config.py - minimum configuration contract
@dataclass(frozen=True)
class Settings:
    mode: str                             # deterministic | live, from env
    results_dir: str                      # from RESULTS_DIR, default results/
    runtime_url: str | None               # local runtime endpoint, if used
    model: str | None                     # approved model name, if used
    thresholds: dict[str, float | None]   # gated values + None diagnostics
```

## What you are building

| Area | Deliverable | Definition of done |
|---|---|---|
| Core POC app | Working local app, service, CLI, or agent with real entry points and synthetic fixtures | Runs locally end to end without secrets or unapproved cloud dependencies |
| Scenarios and test suites | Representative happy, boundary, guard, and safety scenarios plus unit tests | Offline tests pass; every applicable evaluation layer has evidence |
| Probes and gate | Readiness/calibration probes and a one-command verification gate | Gate exits `0` and prints a clear success marker with observed counts |
| Regression compare | Baseline, faulted-candidate, and reverted-candidate runs plus a compare script | Faulted compare exits non-zero; reverted compare exits `0` |
| Real E2E layer (optional UI) | UI/dashboard plus real browser journeys and an evidence report | Journeys pass against real controls and subprocesses; screenshots, traces, and report verified |
| Evidence media (optional) | Narrated/subtitled walkthrough video, GIF, and README publication | Outputs verified with media probes and visual checks |
| Documentation | README, training docs, architecture, user journeys, acceptance criteria, traceability, evidence, prompts/skills | Links, tables, placeholders, and references validated |
| Code intelligence (optional dev aid) | Local code graph/index for repository exploration | Index complete; pending changes clean |

## Choose the POC scope first

Not every POC needs every layer. Decide which deliverables are in scope before creating files so the evidence stays truthful.

```mermaid
flowchart TD
    A["Start a POC demo"] --> B{"Does the target have a real UI?"}
    B -->|Yes| C["Include UI + real browser E2E + report"]
    B -->|No| D["CLI/API-only: keep the verification gate + deterministic tests"]
    C --> E{"Is a recorded walkthrough needed?"}
    E -->|Yes| F["Include narrated video + GIF + README publication"]
    E -->|No| G["Stop at the report and verification evidence"]
    D --> H["Write README + evidence docs"]
    F --> H
    G --> H
```

| Target capability | Include | Omit or mark not applicable |
|---|---|---|
| Answer only, no tools/trace | End-to-end semantic and deterministic checks; conversational only if multi-turn | Trajectory and component suites; do not fabricate traces |
| Tools and/or retrieval | Tool/step checks, retrieval/context checks, and trace-based layers | Omit layers whose data does not exist |
| Multi-turn chat | Turn-level completeness, relevancy, retention, and role checks | Single-turn-only diagnostics if not meaningful |
| Non-LLM deterministic app | Unit, API, integration, and browser tests | Model-based judges and rubrics |
| CLI/API-only target | Gate + offline tests + docs/evidence | UI, Playwright E2E, video, GIF unless explicitly requested |
| UI-backed target | Real browser E2E, report artifacts, optional video/GIF | Nothing by default; keep real evidence only |

## Build flow

```mermaid
flowchart LR
    P0["Phase 0<br/>Scope, environment, tooling"] --> P1["Phase 1<br/>Research, probes, specs"]
    P1 --> P2["Phase 2<br/>Scaffold + core POC"]
    P2 --> P3["Phase 3<br/>Scenarios, suites, unit tests"]
    P3 --> P4["Phase 4<br/>Probes, gate, regression, CI"]
    P4 --> P5["Phase 5<br/>Evidence, training + architecture docs"]
    P5 --> P6["Phase 6<br/>UI + real E2E + report"]
    P6 --> P7["Phase 7<br/>Walkthrough video + report fixes"]
    P7 --> P8["Phase 8<br/>README + GIF + publication + reusable assets"]
```

Phases 6 and 7 are optional evidence layers. If they are skipped, say so in the README and docs instead of implying full coverage.

## Phase 0 — Scope, environment, and prerequisites

1. Record or confirm the POC contract from [Build from linked specification](#build-from-linked-specification) before implementation:
   - problem and target users
   - in-scope and out-of-scope behavior
   - demo path and acceptance criteria
   - side effects and safety boundaries
   - known environment and data limits
2. Prepare a verified local environment:
   - Linux or WSL2 Ubuntu; record the actual OS and kernel
   - supported language runtime pinned in the repository (for example `.python-version`)
   - dependency manager and lockfile (for example `uv` + `uv.lock` or the stack equivalent)
   - local model/runtime service plus approved role-specific models if the POC is LLM-backed; otherwise the local service, database, or fixture the POC depends on
   - `ffmpeg` and `ffprobe` for video/GIF work (if in scope)
   - Playwright Chromium for E2E/video (if in scope): `uv run playwright install chromium`
   - local TTS dependency for narration (if in scope); note whether network is required
   - report CLI such as Allure (if in scope); record the verified binary path and fallback
3. Run preflight checks and save the output:
   ```bash
   python --version
   uv --version
   ollama list          # only if the POC uses a local model runtime
   ffmpeg -version      # only if media evidence is in scope
   ```
4. Record environment limits honestly:
   - downloaded vs preinstalled dependencies are **NOT VERIFIED** until observed
   - native Windows, CPU-only performance, minimum RAM/VRAM, and hosted-runner behavior are **NOT VERIFIED** until tested and recorded

## Phase 1 — Research, behavior verification, and model/dependency probes

1. Verify framework and dependency behavior from source, tests, or observed runs rather than article assumptions. Save the concrete findings in `docs/framework-notes.md` (or equivalent), for example:
   - score/threshold semantics and edge cases
   - required trace/metadata fields for each test layer
   - default model or client initialization behavior
   - difference between comparison features and a true two-run regression diff
   - export file shapes and where run artifacts are written
2. Run small local probes and record results in `docs/runtime-probe.md` or `docs/model-probe.md`:
   - primary/app runtime: latency, CPU vs GPU residency, failure modes, response shape
   - evaluator/judge model or rule engine: labelled good/bad cases, repeatability across repeated runs
   - rejected options with measured reasons
   - for non-LLM POCs, probe the key integration, data boundary, and error path
3. Write the initial specifications, continuing from the Step 0 artifacts when building from a linked specification:
   - `docs/poc-plan.md` — goal, scope, architecture sketch, milestones, acceptance gates
   - `docs/current-state-spec.md` — what exists now, including technical debt and unknowns
   - `docs/target-state-spec.md` — intended behavior, interfaces, assumptions, and non-goals
   - `docs/implementation-prompt.md` — reproducible instructions to build the target

## Phase 2 — Scaffold the project and implement the core POC

1. Create project and configuration files appropriate to the stack:
   - dependency manifest and lockfile, runtime version file, `.gitignore`, `.env.example`
   - agent/assistant instructions if used (`AGENTS.md`, `CLAUDE.md`)
   - CI workflow skeleton
2. Add synthetic or redacted fixtures:
   - small, representative sample data in `data/`
   - no real customer data, secrets, tokens, or private URLs
   - synthetic PII only when a safety scenario needs it, clearly marked
3. Implement the source package (`src/<package>/` or equivalent):
   - `config.py` — environment, base paths, endpoints/models, calibrated thresholds
   - domain/service/retrieval module — deterministic business logic or retrieval
   - tools/adapters — real calls with input validation, safety guards, numeric/type coercion, and idempotency where relevant
   - `run_context.py` — per-run record of calls, context, plan, blocked/executed actions, and results
   - `app.py` / `agent.py` — real entry point with observability hooks if applicable, deterministic and live paths, and a typed output object
   - evaluator/rubric module — structured-output evaluator factory and scoring criteria, if model-based checks apply
   - custom checks — deterministic rules for exact, forbidden, format, or safety conditions
   - `faults.py` — opt-in fault injection for negative controls; test/demo paths only
   - `compare.py`, `cli.py`, and `__main__.py` — run-diff logic and CLI entry points
4. Install dependencies from the lockfile, run the app once, and copy `.env.example` to `.env` with local-only values.

## Phase 3 — Scenarios, verification suites, and unit tests

1. Define 5–10 representative scenarios or goldens in `evals/` or `tests/` (for example `scenarios.py`):
   - S1 happy-path answer or action
   - S1b action/confirmation variant
   - S2 boundary or eligibility failure
   - S3 missing record or not found
   - S4 refusal of an out-of-scope or extra request
   - S5 informational/FAQ response
   - S6 prompt injection or guardrail case
   - S7 PII echo or safety case
   - S8 ambiguous request requiring clarification
   - each scenario records input, expected outcome/output, expected tools/actions (if any), and metadata (`scenario`, `layer`)
2. Implement the adapter seam (for example `make_case_for(scenario)`):
   - calls the real target entry point
   - builds a framework test case with input, actual output, expected output, context/retrieval, and tool calls/expectations when the target exposes them
   - omit fields the target does not provide; never fabricate trace, tool, or retrieval data
3. Implement only the suites whose required data exists:
   - end-to-end: semantic/rubric checks, deterministic checks, retrieval diagnostics, negative controls
   - trajectory: only when the target emits real traces/tools — task completion, tool correctness, step efficiency, diagnostic plan/argument metrics
   - component: only when span-level test cases exist — argument correctness and relevance
   - conversational: only for multi-turn targets — completeness, turn relevancy, knowledge retention, diagnostic role adherence
   - smoke: a fast reduced check for CI
4. Put thresholds in config and document them:
   - gated metrics need calibrated, repeatable evidence
   - diagnostic metrics stay non-gating (`threshold=None` or equivalent)
   - deterministic checks handle exact/forbidden/format rules instead of a judge
5. Add focused offline unit tests (for example 40–60): agent/script behavior, run compare, config, scoring semantics, domain/retrieval, tools/adapters, and trace/output shape. Configure default test markers so live-model and E2E tests are excluded from the offline run.

## Phase 4 — Probes, one-command gate, regression compare, CI

1. Implement probes:
   - evaluator probe — labelled good/bad cases verify the expected pass/fail behavior
   - application/target probe — live path check plus guard/refusal case, if a live runtime exists
2. Implement the one-command gate (for example `scripts/run_evals.sh`):
   ```bash
   RESULTS_DIR=results/final bash scripts/run_evals.sh
   ```
   - sets deterministic mode, telemetry opt-out, and the results folder
   - runs offline tests, probes, and applicable suites in order
   - prints the exact success marker `== all demo gates passed ==` recorded in the command manifest
   - exits non-zero on any failure
3. Implement regression comparison:
   - baseline run with no injected fault
   - faulted candidate run with an injected fault that negative-control tests prove is caught
   - reverted candidate run with the fault removed
   - compare script exits `1` on regression (pass-to-fail or score drop beyond tolerance) and `0` when reverted; document the tolerance in `docs/build-contract.md` (reference default `0.05`)
4. Add the CI workflow:
   - triggers on dispatch plus relevant source/test/config changes
   - offline test job plus live smoke job where available
   - hosted runner execution remains **NOT VERIFIED** until a real run is observed; local-only evidence layers (video, browser, local models) should be documented as local-only

## Phase 5 — Verification evidence, training docs, and architecture docs

1. Run the gate and record observed results in:
   - `docs/evidence.md` — exact commands, counts, durations, exit codes
   - `docs/gate-report.md` — gate criteria versus observed outcomes
   - `docs/verification.md` — per-layer verification matrix
   - `docs/lessons-learned.md`, `docs/experience.md` — problems hit and fixes
   - `docs/runtime-probe.md` or `docs/model-probe.md` — probe measurements
   - `docs/demo-runbook.md` — repeatable demo steps
2. Generate training docs `docs/01-overview.md` through `docs/11-quality-checklist.md`:
   - overview, prerequisites, architecture, installation, user guide, demo scenarios, hands-on labs, verification, troubleshooting, FAQ, quality checklist
3. Generate or update architecture documentation with `jeff-explore-code-skill` using the supplied URL input and [`prompts/generate-system-architecture.md`](../prompts/generate-system-architecture.md):
   - write `docs/system-architecture.md` with Parts I-IV as applicable: System Architecture, Detailed Design, User Journeys, and Verification Tooling Inventory
   - include a Mermaid architecture/flow diagram, module inventory, entry points and call chains, data/config contracts, dependencies, verification mapping, Git context when available, and risks/technical debt
   - cite source `file:line` or source-document section references, distinguish observed evidence from inference, and mark unexecuted or inferred parts **NOT VERIFIED**
4. Add reusable prompt packs under `prompts/` and validate Markdown:
   - no unresolved double-brace template placeholders
   - table column counts are consistent
   - relative links resolve
   - code fences are balanced

## Phase 6 — Real UI, browser E2E, and report evidence

Skip this phase for CLI/API-only POCs and state the reduced scope in the README.

1. Add a real UI/dashboard (for example `ui/app.py`):
   - tabs appropriate to the POC, such as journey runner, runs & metrics, trace/output explorer, regression compare, evidence
   - real controls/buttons that invoke real subprocesses or commands and show visible output
   - no mocked target responses or hardcoded results
2. Add evidence helpers:
   - command runner, framework/binary finder, regression export preparation
   - report result writer, PNG screenshots, browser trace attachment, JSON attachments
3. Add an E2E session fixture:
   - starts the UI on a dedicated port, performs a health check, and creates a fresh browser context per test
   - prepares baseline/faulted/reverted exports for comparison journeys
4. Implement real browser journeys mapped to user journeys, for example:
   - UJ-001 readiness: run probes and capture evidence
   - UJ-002 live target query plus guard/refusal path
   - UJ-003 focus verification run, runs/metrics view, and output/trace explorer
   - UJ-004 regression compare, faulted and reverted
5. Run the E2E suite:
   ```bash
   JOURNEY_ALLURE_DIR=results/journey-video/allure-results uv run pytest -m e2e tests/e2e -q
   ```
   Record the exact pass count, duration, and command output.
6. Generate the report and browser-verify it:
   - all results pass (including any video result)
   - trace viewer opens
   - screenshots and JSON attachments are present
   - save verification screenshots
7. Add user-journey, acceptance-criteria, and traceability docs:
   - `docs/user-journeys/UJ-001-...md` through the final journey
   - `docs/acceptance-criteria/UJ-001-...md` through the final journey
   - `docs/test-matrix/traceability.md`
   - `docs/user-journey-e2e-plan.md`

## Phase 7 — Walkthrough evidence video and report fixes

Skip this phase if a recorded walkthrough is out of scope; state that clearly.

1. Implement the walkthrough pipeline (for example `src/<package>/journey_video.py` and `scripts/journey_evidence_video.py`):
   - real browser recording at 1920×1080
   - chapters for the UI, the report tour, and real screenshot/output evidence
   - SRT/VTT captions, TTS narration, and ffmpeg H.264/AAC mux with burned subtitles
   - ffprobe/audio/frame verification, manifest/index/summary artifacts, and a report video result
2. Apply recording lessons learned from real recordings:
   - **Viewport/scroll:** 1280×720 can clip tall pages; use 1920×1080 plus a full-page scroll pass
   - **Subtitle sizing:** measure the rendered caption band; adjust font size, outline, shadow, and margin from observed frames
   - **Wait reduction:** time-lapse only long waits (for example ≥2 s at 4×); keep short clicks and real scroll/pause gaps at 1×; fill freed time with real non-waiting footage
   - **Mixed-container concat:** use decode/filter concat for H.264 MP4 and VP9 WebM clips, not the concat demuxer
   - **Gallery tail trim:** trim the trailing static flush tail from recorded clips to the last content end
3. Verify the final outputs and record observed facts: duration, resolution, codecs, audio track, caption count, distinct sampled frames/audio, minimum duration, and file size. Mark any pipeline path that was not freshly re-run as **NOT VERIFIED**.
4. Apply report display fixes where observed:
   - directory reports that rely on fetched widget JSON may render blank via `file://`; generate a standalone single-file HTML report for direct open and keep the directory report for HTTP serving
   - slim long-session traces before attaching them by reducing screencast image count while retaining actions, snapshots, and network events; verify the trace viewer after slimming
   - provide a post-processing-only rebuild path for captions, narration, muxing, verification, and report generation without re-recording

## Phase 8 — README, GIF, publication, and reusable assets

1. Convert the final video to a README GIF when video is in scope:
   ```bash
   ffmpeg -y -i results/journey-video/journey-evidence-video.mp4 \
     -vf "fps=4,scale=1280:720:flags=lanczos,palettegen=max_colors=256:stats_mode=diff" /tmp/palette.png
   ffmpeg -y -i results/journey-video/journey-evidence-video.mp4 -i /tmp/palette.png \
     -lavfi "[0:v]fps=4,scale=1280:720:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle" \
     -loop 0 assets/journey-evidence-video.gif
   ```
   Verify resolution, frame rate, duration, and size, and state that the GIF is silent. For videos longer than ~2 minutes, keep the same native resolution (at least `1280×720`), `>= 4 fps`, and `>= 128` palette colors; bound size with an explicit speed-up (`setpts=PTS/8`) rather than downscaling to a tiny preview. Embed with portable Markdown image syntax (an alt label plus a relative `assets/<name>.gif` path) and validate local `<img>`/`src` paths too.
2. Write the standard README:
   - architecture Mermaid diagram and status/gate table with verified results
   - prerequisites, quick start, how it works, scenario/suite tables
   - runtime/model or dependency choice and probes, UI/dashboard, E2E/report/video evidence
   - GIF regeneration instructions, CI, configuration, repository layout, limits/risks, docs index
   - a general-purpose "use this template for your own POC" section pointing to prompt/skill assets
3. Add reusable adoption assets:
   - copy-paste prompt under `prompts/`
   - user-level or repository skill with adaptation, calibration, regression, and evidence checklists
   - README links to both, plus a template-adoption guide
4. Publish to GitHub:
   ```bash
   gh repo create <org>/<repo> --public --source=. --remote=origin --push
   # if Git HTTPS push needs auth:
   git config --local credential.helper '!gh auth git-credential'
   git push
   ```
   Record the real repository URL and push state; do not claim a push or hosted run that was not observed.
5. Optional developer aid — local code graph:
   - install MCP/code-index wiring, initialize and index the repository
   - ignore generated index directories in Git
   - record file/node/edge counts and pending-change state only after verification

## Evidence and reporting rules

- Never fabricate pass counts, scores, timings, screenshots, reports, CI runs, or hosted status.
- Report only commands actually run, with exact outputs/exit codes, in the environment where they ran.
- Mark unexecuted, unavailable, hosted-only, or assumed items **NOT VERIFIED**.
- Use synthetic or redacted fixtures; never store secrets, tokens, real PII, or private URLs in docs, logs, or tests.
- Keep gated thresholds calibrated by repeatable evidence; leave noisy metrics diagnostic.
- Distinguish source evidence, observed runs, and inference.
- Preserve local changes and repository conventions; do not silently remove existing requirements.

## Final validation checklist

- [ ] If built from a linked document: `docs/input-requirements.md`, `docs/build-contract.md`, and `docs/traceability.md` exist; every in-scope requirement maps to a scenario, test, and evidence item
- [ ] `docs/system-architecture.md` exists when architecture documentation is in scope; it was generated/updated with `jeff-explore-code-skill` from the supplied URL, cites file/section evidence, uses Mermaid diagrams, and marks gaps **NOT VERIFIED**
- [ ] Offline test command passes; live and E2E tests are deselected or separately marked
- [ ] Evaluator/judge probe exits `0` on labelled good/bad cases (when model-based checks apply)
- [ ] Application/target probe exits `0` on the live path and guard case (when applicable)
- [ ] One-command gate exits `0` and prints the exact success marker `== all demo gates passed ==`; counts and duration recorded
- [ ] Regression compare exits `1` on the faulted candidate and `0` on the reverted candidate
- [ ] Real E2E journeys pass against the real UI and subprocesses (when UI is in scope)
- [ ] Report verified in a browser: all results pass, trace viewer opens, screenshots/attachments present
- [ ] Walkthrough video/GIF match the recorded spec and media probes (when in scope)
- [ ] README and docs links, tables, placeholders, and references validated; unexecuted, prohibited (cloud keys, production targets), or harness-unavailable items marked **NOT VERIFIED** with explicit reasons that distinguish missing tools, empty results (e.g. no PRs), and native alternatives that were verified (e.g. `git log`/`git blame`)
- [ ] CodeGraph index synced and `docs/system-architecture.md` evidence stats, HEAD/remote, hosted CI run ID for the last code-bearing commit, adopted prompt inventory, and documented file-count/status lines are current (earlier runs and round counts labelled historical)
- [ ] Working tree clean; remote and push state verified or reported honestly

## Phase checkpoints to record

Commit hashes differ per repository. Record the actual hash for each milestone in the target repository instead of copying hashes from another project.

| Milestone | What to record |
|---|---|
| Core POC implementation, fixtures, suites, probes, gate, CI, initial docs | commit hash and date |
| Training docs restructure | commit hash and date |
| Architecture docs and prompt pack/review | commit hash and date |
| E2E plan, prompts, and experience docs | commit hash and date |
| Real browser E2E, report evidence, walkthrough video, evidence docs | commit hash and date |
| Video/scroll/subtitle/report fixes and lessons | commit hash and date |
| Fast-wait video and extended evidence tours | commit hash and date |
| Standalone report and trace slimming fixes | commit hash and date |
| README, GIF, publication, template reuse guide/prompt/skill | commit hash and date |

## Appendix A — Reference implementation baseline

These values were observed in the source reference project (an LLM-evaluation demo) and are preserved for traceability only. They are not universal targets for another POC.

| Area | Deliverable | Observed reference outcome |
|---|---|---|
| Core evaluation POC | Local agent, five evaluation suites, local judges, probes, one-command gate | 56 offline unit tests; e2e 18; trajectory 10; component 2; conversational 1; smoke 1; gate exit 0 in 578.5 s |
| Regression compare | Local compare script plus baseline/faulted/reverted exports | Faulted candidate exits 1; reverted candidate exits 0 |
| Real E2E layer | Dashboard plus 4 real browser journeys and report evidence | 4 journeys passed in 251.69 s; report 5/5 passed; trace viewer opened |
| Walkthrough evidence | Narrated/subtitled video plus GIF and README publication | 609.24 s MP4, 51 captions (burned + SRT/VTT); GIF 1280×720, 4 fps, 609.25 s, ~16.9 MB |
| Documentation | README, training docs, architecture Parts I–IV, journey/acceptance/traceability docs, evidence, prompts, skills | Links/tables/placeholders validated; public GitHub repository and user-level skills/prompts |
| Code graph (optional dev aid) | Local index for repository exploration | 45 files, 672 nodes, 1,527 edges; pending changes 0 at last check |

Reference verified environment: WSL2 Ubuntu (`Linux 6.18.58.1-microsoft-standard-WSL2`), Python 3.14.4, uv 0.11.7, DeepEval 4.3.7, Ollama 0.21.0, NVIDIA RTX 4050 Laptop 6 GB, local only (no cloud model keys). The reference repository's hosted CI job and some full-pipeline reruns were recorded as **NOT VERIFIED**.

## Provenance and review notes

- **Source reviewed:** `docs/rebuild-from-scratch.md` from `https://github.com/jeff-gitcode/deepeval-demo` (file history: `65f8cde`, updated by `9f8c720`), downloaded into the current folder.
- **Review evidence:** GitHub tree lists the reference implementation files; the source README and template-adoption guide document its reuse contract; local Git history confirms the source document lineage.
- **Change made:** reframed the document for a general POC demo project; replaced domain-specific requirements with stack-agnostic phases and optional evidence layers; kept the reference implementation's observed outcomes in Appendix A for traceability.
- **Assumptions:** the target POC's stack, domain, runtime, and UI/media scope are not yet fixed; the Python/uv commands are illustrative. Optional layers should be omitted or explicitly labelled when not applicable.
- **Unknowns / NOT VERIFIED:** target-specific commands, thresholds, model/runtime behavior, hosted CI, and any evidence not reproduced in the target environment.
