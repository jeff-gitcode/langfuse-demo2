# POC Template Adoption Guide — Use the POC Demo Template for Your Own Project

- **Audience:** developers, QA engineers, and AI engineers adapting the POC demo template or its reference implementation to a different target application, service, agent, or POC.
- **Companion assets:** [`rebuild-from-scratch.md`](rebuild-from-scratch.md) — the phase playbook, build contract, repository contract, command manifest, and phase exit gates for creating or rebuilding a POC demo repository; the reusable prompt set under [`prompts/`](../prompts/) — architecture, training docs, UJ/AC/E2E planning, Playwright E2E implementation, walkthrough video/GIF, and template reuse; the bundled skill records its prompt inventory and digest in `assets/pack-manifest.json`.
- **Scope:** framework- and domain-agnostic. The target may be a deterministic app, CLI/API, LLM app, RAG assistant, tool-using agent, multi-turn chat target, or UI-backed POC. Keep only the layers the target's real behavior supports; omit the rest and document why.
- **Grounding:** file names, symbols, and commands below show the reference Python/uv layout from the template as examples. Adapt them to the target stack and record the mapping in `docs/build-contract.md`; do not assume target behavior without inspecting or running it.
- **Evidence standard:** report only observed commands, results, and artifacts; mark unexecuted, unavailable, hosted-only, or inferred items **NOT VERIFIED**.
- **Starting point:** if a linked specification drives the work, complete the Step 0 requirements, build-contract, and traceability artifacts from [`rebuild-from-scratch.md`](rebuild-from-scratch.md) before applying this adoption guide.

## Adoption flow

```mermaid
flowchart LR
    A["Linked spec or target repo"] --> B["Inspect real entry points and outputs"]
    B --> C["Choose applicable layers"]
    C --> D["Write specs + build contract"]
    D --> E["Implement the adapter seam"]
    E --> F["Add scenarios and applicable checks"]
    F --> G["Probes, gate, regression, CI"]
    G --> H["Optional UI, E2E, report, video"]
    H --> I["Audit and handoff with observed evidence"]
```

## 1. Choose what applies to your target

```mermaid
flowchart TD
    A["What does your target expose?"] --> B{"Is the output non-deterministic or model-driven?"}
    B -->|No| C["Deterministic app: unit, API, integration, and browser tests; no model-based evaluator layers"]
    B -->|Yes| D{"Are real tools and/or traces available?"}
    D -->|No| E["End-to-end semantic and deterministic checks; conversational only if multi-turn"]
    D -->|Yes| F["Keep trajectory and component layers only for real trace, tool, and span data"]
    C --> G{"Need browser or UI evidence?"}
    E --> G
    F --> G
    G -->|Yes| H["Add real UI + browser E2E + report; optional video/GIF"]
    G -->|No| I["Verification gate + local regression + docs/evidence only"]
```

| Target type | Layers to keep | Layers to remove or mark not applicable |
|---|---|---|
| Deterministic non-LLM app | Unit, API, integration, and browser tests | Model-based semantic checks, rubric/judge calibration, synthetic model layers |
| Plain LLM app (answer only) | End-to-end semantic checks, deterministic rule checks, optional conversational checks if multi-turn | Trajectory and tool-based component layers; do not fabricate traces or tool calls |
| RAG/LLM assistant | End-to-end semantic checks, groundedness/relevance where retrieval context exists, deterministic checks, optional conversational | Trajectory/component unless real trace/tool data exists |
| Tool-using agent | End-to-end checks, trajectory checks, span/component checks, optional conversational | Only layers whose traces, tools, and span test cases are real |
| Classification/extraction app | Deterministic accuracy/schema checks plus semantic checks for edge cases | Trajectory/component/conversational unless actually applicable |
| Non-LLM CLI/API-only POC | Verification gate, offline tests, docs/evidence | UI, browser E2E, video, GIF unless explicitly requested |
| Multi-turn chat target | End-to-end plus conversational completeness/relevancy/retention/role checks | Single-turn-only diagnostics that add no signal |

## 2. Reuse map — what to keep vs replace

| Template area | Action for your target |
|---|---|
| Core app/agent module (`src/<package>/app.py` or `agent.py`) | Replace the target call and domain logic; keep a typed output object (`answer`, optional `tools_called`/`actions`, `retrieval_context`/`context`, `plan`, `run_id`) and real observability wiring only when the target actually emits traces |
| `tools.py`/`adapters.py`, domain/retrieval module, `data/` | Replace tools, retrieval/domain logic, and fixtures with the target's real behavior or deterministic test doubles declared as such; use synthetic/redacted data only |
| `evals/adapter.py::make_case_for` (or `helpers.py`) | **Main adapter seam:** call the real target and return `(test_case, output)` using the target's real output fields |
| `evals/scenarios.py` / goldens | Replace scenarios with the target's happy-path, boundary, guard/refusal, ambiguity, and safety cases; include requirement IDs |
| Domain rule/evaluator modules (`metrics.py`, `rubrics.py`, rule config) | Replace rubric steps/bands, binary criteria, and deterministic rules with target-domain checks; pin wording and thresholds |
| Evaluator/judge registry, `config.py`, `.env.example` | Keep role separation and approved-runtime registry; calibrate models/checks per role and record routing; never reuse another project's calibration blindly |
| Custom deterministic checks | Add rule checks for exact, forbidden, PII, format, or safety conditions when a model-based evaluator should not decide |
| `evals/test_*.py` or suites under `tests/` | Keep suite structure only for applicable layers; remove or clearly mark layers lacking real target data |
| `faults.py`, negative-control tests | Add target-specific opt-in faults and tests that prove the intended check fails when the fault is present |
| `scripts/run_evals.sh`, probes, `compare_runs.py` | Keep one-command gate, readiness/calibration probes, and local regression compare with the contracts in the command manifest |
| `ui/app.py`, `tests/e2e/`, video scripts | Optional real evidence layer; replace with the target's real controls/journeys or skip for CLI/API-only targets and record the reduced scope |
| `docs/`, `README.md`, `prompts/` | Update evidence, requirements traceability, user journeys/acceptance criteria, configuration, limits, adoption guide, and README using only observed results; generate or update `docs/system-architecture.md` with `jeff-explore-code-skill` from the supplied URL using `prompts/generate-system-architecture.md` when architecture documentation is in scope |

## 3. Adapter contract (the central change)

The template's call path, in generic form:

```text
evals/adapter.py::make_case_for(scenario)
  -> run_target(scenario.input, expected_tools=..., expected_output=..., fault=...)
  -> target app/agent with real observability spans/metadata when available
  -> TargetOutput(answer, tools_called, retrieval_context, context, plan, ...)
  -> framework test case / evaluation record (...)
  -> applicable checks / assertions / evaluator(...)
```

### Option A — replace the target in place

Keep the existing entry-point shape, for example
`run_target(query, *, expected_tools=None, expected_output=None, fault=None, mode=None, span_metrics=None) -> TargetOutput`,
and replace its body with the real target call. Keep every output field used by checks/tests meaningful; set unavailable fields to `None` rather than inventing values.

### Option B — wrap an existing app in the adapter

```python
# evals/adapter.py
from dataclasses import dataclass

@dataclass(frozen=True)
class TargetOutput:
    answer: str
    tools_called: tuple[str, ...] = ()
    retrieval_context: tuple[str, ...] | None = None
    context: tuple[str, ...] | None = None
    plan: tuple[str, ...] | None = None
    run_id: str | None = None

def make_case_for(scenario, *, fault=None):
    out = call_my_target(scenario.input, fault=fault)  # real call; returns an object with these attributes
    case = TestCase(
        input=scenario.input,
        actual_output=out.answer,
        expected_output=scenario.expected_output,
        context=out.context or None,
        retrieval_context=out.retrieval_context or None,
        tools_called=out.tools_called or None,
        expected_tools=scenario.expected_tools or None,
    )
    return case, out
```

If the target exposes retrieval/context/tools, populate those fields; if it does not, omit them and do not include trajectory/tool/component checks that require them.

### Option C — preserve real tracing

For trajectory/component evaluation, instrument the target with its real tracing/observability hooks only when the target genuinely produces trace, span, tool, or retrieval data:

- wrap the root operation with the framework's agent/root span (for example `@observe(type="agent", name="my_agent")` when supported)
- add spans for planner/LLM/tool/retriever steps only where those steps really exist
- attach trace metadata (`name`, `input`, `output`, `expected_output`, `tools_called`, `expected_tools`, `retrieval_context`) before returning, using the framework's actual API
- keep per-run state (`run_context.py` / `RunRecord` pattern) so trace fields, span-level test cases, and tool-call records agree
- attach component checks to a span test case only when the framework supports span-scoped metrics; otherwise keep them diagnostic or omit the layer
- never emulate, infer, or hardcode trace fields to make a metric pass

```mermaid
sequenceDiagram
    participant H as evals/adapter.py
    participant A as Your target
    participant T as Trace/observability (optional)
    participant M as Check/evaluator
    H->>A: call real target (scenario.input)
    A->>T: root span + child spans + trace metadata
    A-->>H: answer + tools/retrieval/context
    H->>H: build framework test case / record
    H->>M: assert or evaluate
    M-->>H: score / reason / pass-fail
```

## 4. Scenarios and goldens

Design 5–10 initial scenarios/goldens in `evals/scenarios.py` (or the equivalent tests/data module):

```python
# evals/scenarios.py
MY_SCENARIO = Scenario(
    id="MY-1",
    input="A real user request for your target",
    expected_output="Observable expected outcome or policy-compliant answer",
    expected_tools=("my_first_tool", "my_second_tool"),  # omit if no tools
    requirement_ids=("FR-01",),
    metadata={"layer": "end-to-end"},
)
```

Rules:

- Include happy paths, boundaries, ambiguity, refusal/guard cases, and safety/PII cases where relevant.
- Prefer behavior-oriented expected outcomes; use semantic/rubric checks for fuzzy compliance and deterministic rules for exact, forbidden, format, or safety constraints.
- Use synthetic/redacted fixtures only; never store secrets, real PII, or private URLs in tests, logs, or evidence.
- Record `requirement_ids` and metadata so `docs/traceability.md` and user-journey/acceptance docs remain traceable.
- Map every in-scope `FR-*` from `docs/input-requirements.md` to at least one scenario; record explicit not-applicable rationale for anything intentionally omitted.
- Add focused smoke/end-to-end checks first, then expand only into layers whose data exists.

## 5. Checks, rubrics, and evaluator calibration

### Layer selection

| Layer | Use when | Generic template examples | Gating guidance |
|---|---|---|---|
| Deterministic rule check | Exact, forbidden, format, PII, or safety rule | Schema/format validator, PII echo check, unit/integration assertion | Always gate with deterministic tests; no evaluator needed |
| End-to-end semantic | Non-deterministic or model-generated output | Rubric-based semantic score, groundedness/relevance when context exists, deterministic custom checks | Gate domain compliance/safety after calibration; use deterministic rules for exact constraints |
| Binary policy gate | Hard policy invariant with yes/no criteria | Structured binary evaluator/rule | Validate positive and negative cases; unit-test score semantics; gate only when repeatable |
| Trajectory | Target emits real tool/plan traces | Task completion, tool correctness, step efficiency, plan/argument diagnostics | Gate only repeatably calibrated metrics; keep noisy metrics diagnostic |
| Component | A real span-level test case exists | Argument correctness, span relevance | Gate after calibration; otherwise diagnostic or omit |
| Conversational | Multi-turn chat target | Completeness, turn relevancy, knowledge retention, role adherence | Gate stable metrics; keep noisy ones diagnostic |

### Evaluator routing and calibration

- Keep evaluator roles separate (for example end-to-end semantic, binary policy gate, trajectory, smoke) in `config.py` and the evaluator registry.
- Use only runtimes/models verified to support structured output and the required output schema; record model names, roles, and fallbacks in `.env.example`, `config.py`, and `docs/build-contract.md`.
- Do not copy the reference project's model routing or thresholds into another target. Re-run calibration after any rubric, prompt, rule, model, or target change.
- Run labelled good/bad cases through probes:
  - `scripts/probe_evaluator.py` — rubric/semantic and binary checks (only when model-based checks exist)
  - `scripts/probe_target.py` — live target path and guard/refusal case (only when a live runtime exists)
- Record repeated runs, latency, resource residency (CPU/GPU), and failure modes; small local evaluators can be noisy.
- Start uncertain checks with `threshold=None` (diagnostic); set thresholds in config only after demonstrating they separate good from bad cases repeatably.
- Verify score normalization and binary verdict semantics in unit tests; add a negative control for every gated check.
- Respect memory/VRAM/CPU limits; sequence heavy evaluator and target runs when they compete for the same runtime.

### Rubric and gate checklist

- [ ] Rubric steps/bands, binary criteria, and domain rules are target-specific and pinned in source/config.
- [ ] Each gated check has at least one negative control that fails the check.
- [ ] Diagnostic checks are explicitly non-gating and documented as such.
- [ ] Threshold values live in `config.py` (or equivalent) with calibration notes and observed evidence.
- [ ] Probe results and the observed environment are recorded in docs/evidence.
- [ ] For non-model targets, model-based calibration is omitted rather than simulated.

## 6. Faults, negative controls, and regression compare

1. Add target-specific fault names to the fault registry (`faults.py` or equivalent) and implement their effect only in script/test/demo paths, never in normal production paths.
2. Add negative-control tests that assert the fault fails the intended check (for example `pytest.raises` or direct metric assertions; see the template's `test_negative_control_*` pattern).
3. Export baseline (no fault), faulted-candidate (injected fault), and reverted-candidate (fault removed) runs using the template's preparation script or equivalent.
4. Compare runs:

```bash
uv run python scripts/compare_runs.py <baseline> <faulted-candidate>
uv run python scripts/compare_runs.py <baseline> <reverted-candidate>
```

Exit `1` means pass-to-fail or a score drop beyond `--tolerance` (record the tolerance in `docs/build-contract.md`; reference default `0.05`); exit `0` means no regression. Document exact commands and observed exit codes.

## 7. Gate, configuration, and CI

Update `.env.example`, `config.py` defaults, `scripts/run_evals.sh`, tests, and docs, then run the commands that apply to the target:

```bash
uv run pytest -q                                      # keep default offline tests green
uv run python scripts/probe_evaluator.py              # only if model-based checks exist
uv run python scripts/probe_target.py                 # only if a live target/runtime exists
RESULTS_DIR=results/final bash scripts/run_evals.sh   # one-command gate
uv run pytest -m e2e tests/e2e -q                     # only if the UI evidence layer is kept
```

- Keep the default offline test command offline (reference pattern: `addopts = "-m 'not live and not e2e'"` or stack equivalent); mark live and E2E layers separately and document expected counts.
- The gate must exit `0` only on success and print the exact marker `== all demo gates passed ==` on its final line. On Windows, use a repo-local pytest basetemp (`PYTEST_ADDOPTS="--basetemp=.pytest-tmp"` and ignore `.pytest-tmp/`): the shared `%TEMP%/pytest-of-<user>` root can become locked by another process and break `tmp_path` tests (`PermissionError [WinError 5]`); keep the option relative to avoid MSYS/Git Bash drive-letter path rewriting.
- Add or update CI workflows only as requested; declare every external CLI/runtime invoked by CI or the gate in the target's manifest/lockfile and install it in CI (never rely on a machine-global binary). A declared `bin` is placed in `node_modules/.bin` but is **not** added to `PATH` for subsequent CI `run:` steps: add `$PWD/node_modules/.bin` to `$GITHUB_PATH` or invoke `./node_modules/.bin/<cli>` explicitly, and install browser binaries for every Playwright runtime used (CLI and test runner may bundle different `playwright-core` revisions). Keep explicit offline-tests and probe/target steps or jobs in addition to the one-command gate. State clearly what runs on a hosted runner versus locally. Never claim hosted CI/report/video passed unless it actually ran.
- Record commands, counts, durations, and exit codes in `docs/evidence.md` and `docs/gate-report.md`; mark unexecuted items **NOT VERIFIED**.
- Verify entry-point truth: every documented command, package script, and entry path resolves to an existing file; commit small inspectable evidence under `results/sample/` or `assets/` while ignoring regenerated outputs; ensure retained `template/` links resolve or are annotated as external-pack references without blanket validator exclusions.

## 8. Optional real UI, browser E2E, report, and video evidence

Skip any layer not selected in `docs/build-contract.md` and state the reduced scope in README/docs.

- **Own UI:** replace `ui/app.py` (or point browser tests at your real web app); every control/action must invoke real backend calls and display visible output. No mocked responses or hardcoded results.
- **Browser E2E journeys:** adapt the session fixture's startup, health check, dedicated port, and fresh browser context; write one real journey per test; capture screenshots at meaningful steps and a browser trace per test. Drive real backend calls only. Keep optional E2E specs out of the deterministic 0-Token gate config (`testIgnore: '**/e2e/**'` or stack equivalent) and clean Allure results before each E2E run so generated reports contain only current results.
- **Report evidence:** use the report/evidence helper to attach PNG screenshots and traces with the correct MIME type (when using the reference stack: `application/vnd.allure.playwright-trace`); verify the report in a real browser; generate both a standalone single-file report for direct `file://` open and an HTTP-served directory report; for long sessions, slim trace screencast frames while preserving actions, snapshots, and network events, then re-open the trace viewer.
- **Video/GIF:** build the walkthrough only if the requested evidence scope includes video. Update selectors and steps for the real UI; record real Chromium at 1920×1080, build timed captions, synthesize narration, mux with ffmpeg, and verify with ffprobe/frame checks; convert MP4 to GIF with palette generation/palette use if publishing a preview. Dark UI surfaces with sparse text can trip `blackdetect` even when frames are valid: prefer readable light themes for live API/evidence pages, and re-record from the real UI rather than colour-grading recorded footage to pass the gate. Mark any not-freshly-run pipeline path **NOT VERIFIED**.
- **README publication:** embed the GIF/report screenshots and link the evidence docs; state exact open instructions (standalone file versus HTTP directory report), regeneration commands, and what is committed versus gitignored.

## 9. Audit checklist for an adapted template

- [ ] No leftover template-domain strings, fixtures, tools, rubrics, selectors, or tests.
- [ ] The adapter calls the real target; framework test-case/trace fields are populated honestly and never fabricated.
- [ ] Scenario/golden cases are synthetic/redacted and cover positive, boundary, guard/refusal, ambiguity, and safety/PII cases as relevant.
- [ ] Only applicable layers remain; omitted layers have a recorded not-applicable rationale.
- [ ] Domain rubrics, binary criteria, and deterministic rules are target-specific; score normalization/binary semantics are unit-tested.
- [ ] Evaluator models/rules are approved and calibrated by probes; thresholds are justified; noisy checks are diagnostic.
- [ ] Every gated check has a negative control; baseline/faulted/reverted regression exits match the contract.
- [ ] Offline tests, applicable probes, full gate, and optional E2E/report/video pass with actual commands and outputs recorded.
- [ ] `docs/input-requirements.md`, `docs/build-contract.md`, and `docs/traceability.md` exist when built from a linked specification; every in-scope requirement maps to a scenario, test, and evidence item.
- [ ] When architecture documentation is in scope, `docs/system-architecture.md` was generated or updated with `jeff-explore-code-skill` from the supplied URL using `prompts/generate-system-architecture.md`; it cites source file/section evidence, uses Mermaid diagrams, distinguishes observed evidence from inference, and marks gaps **NOT VERIFIED**.
- [ ] README/docs include architecture diagram, status table, prerequisites, quick start, how-it-works, configuration, layout, limits/risks, reuse/adoption guide, evidence, and **NOT VERIFIED** labels.
- [ ] Every external CLI/runtime invoked by CI or the gate is declared in the manifest/lockfile and installed by CI; CI has explicit offline-tests and probe/target steps or jobs.
- [ ] Every documented command, package script, and entry path resolves to an existing file; small inspectable evidence is committed under `results/sample/` or `assets/` and regenerated outputs are ignored.
- [ ] Retained `template/` pack links resolve from the repo root (or are explicit external-pack references) with no blanket Markdown-validator exclusions.
- [ ] Optional MCP server or local-agent paths are dedicated opt-in scripts sharing ref-freshness, policy-refusal, human-gate, and fault guards; the default gate remains single-path CLI and model-free.
- [ ] When video is in scope, it shows the real UI, dashboard, and tooling directly during the user journey (no terminal footage, static cards, or synthesized JSON stand-ins; compact captions that leave the UI visible), and the README GIF keeps native resolution (`>= 1280×720`, `>= 4 fps`) with portable Markdown image syntax and validated local image sources.
- [ ] After each feature or upstream pack commit, run `codegraph sync` (and `npx gitnexus analyze` when GitNexus is in scope) and refresh architecture doc stats, current HEAD/remote, hosted CI run ID for the last code-bearing commit, adopted prompt inventory, and documented file-count/status lines; label earlier runs and round counts as historical evidence. Exclude generated `.gitnexus/` and tool-vendored skill docs from authored-Markdown validation via narrow, documented rules — no blanket exclusions. If generated wiki pages are copied into `docs/wiki/` for publication, fix flat generated cross-links to real filenames and remove literal placeholder tokens so authored-Markdown validation passes without a broad exclusion.
- [ ] No secrets, real PII, or unapproved cloud dependencies are present; working tree, commit, and push status are reported honestly.

## 10. Handoff report template

```text
Target + scope:
  - target repo/entry point:
  - linked specification:
  - layers kept/removed:
  - evidence scope:

Changed:
  - adapter/scenarios/rules/checks/evaluator/config:
  - tests/gate/regression:
  - UI/E2E/report/video/README:
  - docs/evidence:

Verification (commands + observed results):
  - offline tests:
  - evaluator/target probes:
  - full gate:
  - regression fault/revert:
  - E2E/report/video (if applicable):

Calibration/evidence:
  - evaluator roles/models + probe measurements:
  - thresholds gated vs diagnostic:
  - known noisy checks/limitations:

Commit/push:
  - commit hash / remote / working tree state:

NOT VERIFIED / open decisions:
```

## 11. System architecture documentation

When `docs/system-architecture.md` is required, generate or update it with `jeff-explore-code-skill` from the supplied source URL using [`prompts/generate-system-architecture.md`](../prompts/generate-system-architecture.md).

- Resolve and record the URL, repository, branch/commit, retrieval date, and access result.
- Investigate the actual source and history; use CodeGraph when available, otherwise targeted searches and reads.
- Produce Parts I-IV as applicable: System Architecture, Detailed Design, User Journeys, and Verification Tooling Inventory.
- Cite source `file:line` or source-document section references, use Mermaid for diagrams, distinguish observed evidence from inference, and mark unexecuted or unavailable items **NOT VERIFIED**.
- Preserve existing sections/links when updating the document; validate Markdown and report evidence limitations and whether code changed.

## Appendix A — Reference implementation baseline

These details come from the source reference project and are preserved for traceability only. They are not requirements for another POC.

| Reference aspect | Source-specific detail (reference only) |
|---|---|
| Reference project | DeepEval 4.3.7 demo with a Refund Support Agent, synthetic orders/policies, deterministic script mode, and live Ollama path |
| Evaluation layers | End-to-end rubric/semantic and binary gates, RAG diagnostics, PII check; trajectory trace metrics; component span metrics; conversational; smoke |
| Adapter seam | `evals/helpers.py::make_case_for(golden)` drives `run_agent` → `AgentOutput` → `LLMTestCase` |
| Evaluator routing | `llama3.2:3b` for rubric semantic/smoke/trajectory checks; `qwen2.5:7b` for binary policy gates |
| Binary gate semantics | `DAGMetric` divides the verdict score by 10: `score=10` → metric `1.0`; `score=0` → `0.0` |
| Probes | `scripts/probe_judge.py`, `scripts/probe_app_model.py` |
| Gate | `RESULTS_DIR=results/final bash scripts/run_evals.sh`; final line `== all demo gates passed ==` |
| Regression compare | `scripts/compare_runs.py`; faulted exits `1`, reverted exits `0`; `--tolerance` default `0.05` |
| Evidence layer | Streamlit dashboard, 4 real Playwright journeys, Allure 3 report 5/5, narrated 609.24 s video with 51 captions, GIF 1280×720 at 4 fps, 609.25 s, ~16.9 MB |
| Reusable assets | `prompts/reuse-deepeval-template.md`, user-level skill `jeff-deepeval-eval-template` |
| Reference environment | WSL2 Ubuntu (`Linux 6.18.58.1-microsoft-standard-WSL2`), Python 3.14.4, uv 0.11.7, DeepEval 4.3.7, Ollama 0.21.0, NVIDIA RTX 4050 Laptop 6 GB, local only |
| Unexecuted reference items | Hosted CI and some full-pipeline reruns recorded as **NOT VERIFIED** |

## Provenance and review notes

- **Source reviewed:** `docs/template-adoption-guide.md` from `https://github.com/jeff-gitcode/deepeval-demo` (commit `65f8cde`; local copy matches the repository file), copied into the current folder.
- **Review evidence:** source Git history shows the file was added in `65f8cde`; the source README and template adoption guide document its reuse contract; the updated [`rebuild-from-scratch.md`](rebuild-from-scratch.md) defines the general POC contracts used here.
- **Change made:** reframed from a DeepEval-specific harness adoption guide to a framework- and domain-agnostic POC template adoption guide; replaced framework/domain requirements with role-based checks and optional layers; aligned repository, adapter, gate, traceability, audit, and handoff contracts with `rebuild-from-scratch.md`; preserved the source implementation facts in Appendix A for traceability.
- **Assumptions:** the target POC's stack, domain, runtime, UI, and media scope are not fixed; Python/uv commands and paths illustrate the reference layout. Optional layers should be omitted and documented when not applicable.
- **Unknowns / NOT VERIFIED:** target-specific behavior, evaluator/model calibration, thresholds, hosted CI, and any evidence not reproduced in the target environment.
