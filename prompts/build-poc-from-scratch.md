<!-- Adopted from the POC template pack (D:/dev/codeflow-demo). External `template/`, `prompts/`, and `plugins/` paths refer to the pack, not this repository. -->
# POC Build Prompt — Single-Entry Builder

Use this file as the single entry prompt when building a POC demo repository from scratch from a linked specification with this template pack.

- **Build contract:** `rebuild-from-scratch.md` (`D:/dev/codeflow-demo/rebuild-from-scratch.md` in the POC template pack) — phases, Step 0 intake, repository and data contracts, command manifest, and phase exit gates.
- **Adoption guide:** `template-adoption-guide.md` (`D:/dev/codeflow-demo/template-adoption-guide.md` in the POC template pack) — layer selection, adapter seam, checks/calibration, optional evidence layers, audit checklist, and handoff report.
- **Minimal starter skeleton:** `starter/` (`D:/dev/codeflow-demo/starter/` in the POC template pack) — runnable deterministic baseline with app, scenarios, adapter, tests, gate, regression compare, CI skeleton, and docs.
- **System architecture prompt:** `prompts/generate-system-architecture.md` (`D:/dev/codeflow-demo/prompts/generate-system-architecture.md` in the POC template pack) — URL-driven prompt that uses `jeff-explore-code-skill` to generate or update `docs/system-architecture.md`.
- **Bundled reusable prompt set:** `prompts/` in the pack (and `assets/prompts/` in the skill) contains six prompts: `generate-system-architecture.md`, `generate-docs.md`, `generate-user-journey-e2e-plan.md`, `implement-user-journey-e2e-playwright.md`, `record-user-journey-video-evidence.md`, and `reuse-poc-template.md`. Adopt/copy only prompts for approved layers; optional layer prompts do not make those layers in scope.
- **Reusable skill:** `plugins/jeff-codeflow-poc-template/skills/jeff-poc-from-scratch/SKILL.md` (`D:/dev/codeflow-demo/plugins/jeff-codeflow-poc-template/skills/jeff-poc-from-scratch/SKILL.md` in the POC template pack) — the same from-scratch workflow packaged as an invocable skill (and `/build-poc-from-scratch` command).

## How to use

1. Copy the prompt below.
2. Fill every bracketed input.
3. Give it to a coding agent with access to this template pack, the linked specification, and the target repository location.
4. If the agent finds a genuinely blocking ambiguity, answer it before implementation; otherwise require Step 0 artifacts and a plan before code.
5. If you are comparing against a reference repo, use `jeff-explore-code-skill` `/gap` + `/plan` first and record accepted vs implemented scope before coding.

## Required inputs

| Input | Required | Meaning |
|---|---|---|
| Linked specification | yes | URL or path to the source requirements document |
| Target repository | yes | Clean destination path or repository name for the POC |
| Stack constraints | optional | Language, runtime, package manager, conventions, or `choose and record` |
| Evidence scope | optional | Level A `gate only`; Level B `+ real UI/E2E/Allure`; optionally `+ walkthrough video/GIF` and `+ live model/eval layers` (including optional full multi-role local live workflow) |
| Allowed dependencies / offline policy | optional | Local-only services/models, no cloud keys, approved libraries |
| Existing code/tests to preserve | only when extending | Paths, commands, or constraints that must not be broken |
| Architecture review URL | optional | URL passed to `jeff-explore-code-skill` to generate `docs/system-architecture.md`; defaults to the linked specification URL |
| Evidence artifact retention | optional | What small results/screenshots/exports to retain; default policy must be recorded in `docs/build-contract.md` |

## Copy-paste prompt

```text
You are building a POC demo repository from scratch using the POC template pack.

PACK FILES TO READ FIRST
- Build contract: template/rebuild-from-scratch.md
- Adoption guide: template/template-adoption-guide.md
- System architecture prompt: prompts/generate-system-architecture.md
- Minimal starter: template/starter/

TARGET INPUTS
- Linked specification: <URL_OR_PATH>
- Target repository: <PATH_OR_REPO_NAME>
- Stack constraints: <language/runtime/package rules, or "choose and record">
- Evidence scope: <Level A gate only | Level B + real UI/E2E/Allure | + walkthrough video/GIF | + live model/eval layers (including optional full multi-role local live workflow)>
- Allowed dependencies / offline policy: <local-only, no cloud keys, ...>
- Existing code/tests to preserve: <none or paths/commands>
- Architecture review URL: <defaults to linked specification URL>
- Evidence artifact retention: <small results/screenshots in results or assets | docs-only | choose and record>

ORDER OF OPERATIONS
1. Read template/rebuild-from-scratch.md "Build from linked specification" and
   template/template-adoption-guide.md before writing code.
2. Establish repository hygiene before implementation:
   - If the target is not a Git repository, initialize it and make an initial
     baseline commit; record commit hash and clean/dirty state.
   - Create or update AGENTS.md and CLAUDE.md with repository instructions.
   - Keep the template pack outside the generated POC (or under an explicit
     template/ folder if requested). Copy/adapt template/starter/ content into the target
     root; do not leave a nested starter project or pack docs mixed into the POC.
3. Complete Step 0: fetch the linked specification; write
   docs/input-requirements.md, docs/build-contract.md, and docs/traceability.md.
   Label inferred decisions INFERRED. Report blocking questions and stop before
   implementation if any answer changes scope, stack/interface, data rules, or
   acceptance criteria. Record accepted vs out-of-scope layers explicitly.
4. Produce docs/poc-plan.md, docs/current-state-spec.md,
   docs/target-state-spec.md, docs/implementation-prompt.md, and relevant
   framework/probe notes.
5. Follow template/rebuild-from-scratch.md phases 0-8 in order. In Phase 5, generate or
   update docs/system-architecture.md using jeff-explore-code-skill with the
   Architecture review URL as input and prompts/generate-system-architecture.md
   as the output contract. Use template/template-adoption-guide.md to select only layers
   the target supports and to map the adapter, scenarios, checks, and evidence.
   If Level B UI/E2E/Allure is in scope, implement the real dashboard + Playwright journeys
   + Allure reports/screenshots/traces per Phase 5. If video/GIF is in scope, implement
   real 1080p narrated/subtitled chapters + captions + ffmpeg mux + media verification + GIF
   per Phase 6. If live model/eval layers are in scope, follow Phase 7 calibration/probe rules;
   if full multi-role live execution is selected, add an explicit live execution mode that
   routes every role node through the approved local model while preserving human gates,
   decision/fault logic, and the deterministic default.
6. Copy/adapt the template/starter/ structure into the target root if no existing template
   is provided. Replace the sample domain, fixtures, scenarios, checks, selectors,
   and docs; do not leave sample domain strings behind.
7. Create the dedicated documentation set:
   - docs/user-journeys/UJ-*.md and docs/acceptance-criteria/UJ-*.md for journeys
   - docs/test-matrix/traceability.md mapping requirements/journeys to tests/evidence
   - docs/user-journey-e2e-plan.md when real UI/E2E is in scope; docs/user-journey-video-evidence.md when video/GIF is in scope; docs/live-model-probe.md when the live model layer is in scope (including full multi-role workflow evidence when selected)
   - reusable prompts under prompts/ copied or adapted from the bundled prompt set
     for adopted layers (generate-system-architecture.md always when architecture
     is in scope; generate-docs.md and reuse-poc-template.md for reusable docs;
     E2E/video prompts only when those layers are approved), and an optional
     plugin/skill bundle when reuse/adoption is in scope
   - README with architecture diagram, status/verification table, prerequisites,
     quick start, how it works, scenarios, configuration, repository layout,
     limits/risks, explicit omitted/not-applicable layers, reuse/adoption guide,
     evidence, and documentation index
8. Enforce configuration truth: every documented env var/config option must be
   read and enforced or removed; add tests for supported and rejected modes.
9. Record evidence retention: what results/screenshots/exports are retained under
   results/ or assets/ vs generated/ignored; commit small inspectable evidence when
   in scope; do not commit large media unless explicitly requested.
10. After implementation phases, run Phase 8 final verification from the final tree:
    rerun offline tests, probes, one-command gate, regression compare, E2E/Allure,
    video post-only, live tests when in scope, and Markdown validation; record exact
    commands, counts, durations, exit codes, and artifacts in evidence/verification.
11. Refresh docs/README/architecture status with observed final results; commit
    cleanly and report commit hash, remote/push state, and hosted CI status honestly.
12. Finish with the audit checklist and handoff report from
    template/template-adoption-guide.md.

REQUIRED COMMAND CONTRACT
- Offline tests: uv run pytest -q (or stack equivalent recorded in docs/build-contract.md)
- Gate: RESULTS_DIR=results/final bash scripts/run_evals.sh (or equivalent)
  - exit 0 only on success
  - final line exactly: == all demo gates passed ==
- Regression compare: exit 1 on regression, exit 0 when no regression
- Target/evaluator probes: exit 0 when applicable checks pass
- Optional live model/eval layer: probe exits 0 on applicable checks; full-workflow script (when selected) exits 0 only when the workflow completes and quality checks pass; marker-live tests are excluded from default offline pytest
- Optional UI/E2E/report/video/live model/eval: run and verify only when in scope
- CI reproducibility: every external CLI/runtime invoked by CI or the gate must be declared in the target manifest/lockfile and installed by CI; never rely on a machine-global binary. CI must expose explicit offline-tests and probe/target steps or jobs alongside the one-command gate.
- Entry-point truth: every documented command, package script, and entry path must resolve to an existing file; no dangling scripts or doc references.

REQUIRED PHASE 0-8 EVIDENCE CONTRACT (apply Level B sections only when selected in scope)
- Phase 0-4 baseline: Git baseline/AGENTS/CLAUDE; Step 0 requirements/build-contract/traceability;
  deterministic target + scenarios/tests; probes + one-command gate + regression compare;
  evidence/gate/verification docs; retained small evidence policy; CI offline + probe job.
- Phase 5 UI/E2E/Allure: real local dashboard whose controls invoke real subprocesses and display
  actual output; no mocked responses or hardcoded results. Playwright fixture starts the real UI on
  a dedicated port with health check and fresh context per test; one real journey per test; PNG
  screenshots + Playwright trace per test; marker e2e excluded from default offline pytest and
  offline vs deselected counts reported. Allure 3 results attach traces with MIME
  application/vnd.allure.playwright-trace; generate directory + standalone single-file reports;
  browser-verify both reports and open the Playwright Trace Viewer from the trace attachment;
  save verification screenshots; keep generated reports/results ignored.
- Phase 6 video/GIF: record real 1920x1080 browser chapters, generate timed SRT/VTT captions and
  narration, mux H.264/AAC with burned subtitles via ffmpeg, verify duration/resolution/codecs/
  audio/distinct frames/caption count with ffprobe/frame checks, write manifest/index/summary
  and an Allure video result, and produce a silent 1280x720 4fps GIF with palettegen/paletteuse.
  Provide a --post-only post-processing path; commit only small GIF/poster/verification media,
  leave raw MP4/clips/narration/results ignored; mark un-rerun paths NOT VERIFIED.
- Phase 7 optional live model/eval layer: keep the deterministic gate model-free and green; use
  only approved local model runtimes/models (for example Ollama llama3.2:3b role report +
  qwen2.5:7b judge); implement a probe script and marker-live tests excluded from default
  offline pytest and report offline/deselected counts; calibrate judges on labelled good/bad
  cases with deterministic settings (temperature 0, JSON/structured output), record accuracy,
  latency, and CPU/GPU/resource residency, and document rejected models/reasons; never gate
  noisy metrics; add an optional live-smoke CI job skeleton gated on manual dispatch; write
  docs/live-model-probe.md. If full multi-role live execution is selected, add an explicit
  execution mode (for example execution_mode="live") that routes all role nodes through the
  approved local model, preserves human-confirmation gates, decision/outcome logic, fault
  injection, and the deterministic default, records model/duration on prompt snapshots and
  artifacts, and adds a full-workflow script, probe check, and marker-live test that exit 0
  only when the workflow completes and quality checks pass; keep large output records
  generated/ignored. Do not claim cloud/provider execution, provider token/cost accounting,
  or hosted live runs unless actually observed.
- Phase 8 final verification/publication: after all implementation phases, rerun every
  applicable layer from the final code state — offline tests, probes, gate (exact marker),
  regression compare exits, E2E/Allure report verification, video/GIF media verification,
  live probe/tests/full live workflow if selected, and Markdown validation. Record the final observed snapshot in
  README/evidence/verification, refresh architecture docs with jeff-explore-code-skill, ensure
  committed small assets are current, leave generated results ignored, commit cleanly, and
  report commit hash, remote/push state, and hosted CI/live-smoke status honestly (no remote,
  push, or hosted pass claimed unless actually observed).

REQUIRED REPO AND EVIDENCE CONTRACT
- Git baseline exists; commit hashes recorded at phase checkpoints; final tree clean
  or non-Git state reported honestly.
- AGENTS.md and CLAUDE.md exist; repository structure is clean (no nested starter
  duplicate or pack docs mixed into POC root unless explicitly requested).
- README and docs use evidence-backed claims only; every documented config option
  is implemented and tested or removed.
- Dedicated user-journey, acceptance-criteria, and test-matrix docs exist when
  journeys exist, or their omission is explicitly recorded.
- Reusable adoption prompt(s) and optional plugin/skill bundle exist when reuse
  is in scope.
- Evidence retention policy is recorded; small inspectable results/screenshots/exports are
  committed under `results/sample/` or `assets/`; regenerated outputs under `results/final/`
  and `results/regression-demo/` are gitignored and marked generated/ignored.
- Template pack and `template/`: every retained Markdown link resolves from the generated
  repo root, or retained pack entry docs explicitly reference the external-pack location
  without broken relative links or blanket validator exclusions.
- CI workflow includes explicit offline tests + probe/target steps or jobs; add optional
  manual live-smoke job when a live model layer exists; hosted execution is NOT VERIFIED
  until observed.

RULES
- No fabricated pass counts, scores, thresholds, screenshots, reports, CI runs,
  or hosted status.
- Mark unexecuted, unavailable, hosted-only, or inferred items NOT VERIFIED.
- Synthetic/redacted fixtures only; no secrets, tokens, real PII, or private URLs.
- Real target calls only in evaluation/E2E paths; do not mock target outputs in
  gated tests.
- Preserve existing code/tests and repository conventions; ask one concise
  question only for genuinely blocking ambiguity.
- Document accepted scope gaps explicitly instead of leaving them implicit.
- Report exact results, evidence paths, commit/push state, and remaining
  limitations.
```

## Completion checklist

- [ ] Git baseline/commit exists and working tree state is clean or reported honestly; `AGENTS.md` and `CLAUDE.md` exist.
- [ ] Template pack and `template/starter/` are placed outside the POC root or under an explicit `template/` folder; no nested duplicate project; all links resolve.
- [ ] `docs/input-requirements.md`, `docs/build-contract.md`, and `docs/traceability.md` exist and every in-scope requirement maps to scenarios, tests, and evidence.
- [ ] `docs/system-architecture.md` exists when architecture documentation is in scope; it was generated or updated with `jeff-explore-code-skill` from the supplied URL, cites file/section evidence, includes Mermaid diagrams, and marks gaps **NOT VERIFIED**.
- [ ] Dedicated `docs/user-journeys/`, `docs/acceptance-criteria/`, and `docs/test-matrix/traceability.md` exist for journeys, or omission is explicitly recorded.
- [ ] Every documented configuration/env option is read and enforced or removed, with tests for supported/rejected modes.
- [ ] Evidence retention policy is recorded; small in-scope results/screenshots/exports are committed under `results/sample/` or `assets/`, while regenerated outputs are gitignored.
- [ ] Every external CLI/runtime invoked by CI or the gate is declared in the manifest/lockfile and installed by CI; no machine-global binary assumed.
- [ ] Every documented command, package script, and entry path resolves to an existing file; no dangling scripts or doc references.
- [ ] Retained `template/` pack docs have resolving links (or explicit external-pack references) with no blanket Markdown-validator exclusions.
- [ ] Reusable prompt(s) for adopted layers, and optional plugin/skill bundle, exist and are linked from README when reuse is in scope; unselected optional layer prompts are not misrepresented as active scope.
- [ ] Applicable layers are implemented; omitted layers have a recorded not-applicable rationale.
- [ ] If observability/judge layers are in scope: tracing is opt-in/default-off and fail-open; judge calibration reports exact/within-1 agreement against labeled samples; low-score attribution, fix proposals, and baseline-fails/fixed-passes-validated auto-regression exist; optional platform sync/dataset/experiment evidence is observed or marked **NOT VERIFIED**.
- [ ] If a reference repo exists: a `docs/gap-analysis.md` round exists with `/gap` + `/plan` output, file:line evidence, accepted-scope omissions separated from actionable gaps, and unobserved items marked **NOT VERIFIED**.
- [ ] Offline tests and applicable probes exit `0`.
- [ ] One-command gate exits `0` with the exact final marker `== all demo gates passed ==`.
- [ ] Regression compare exits `1` on the injected fault and `0` when reverted.
- [ ] Phase 0-4: Git baseline, requirements/specs, deterministic scenarios/tests, probes, gate, regression compare, evidence docs, retained evidence policy, and CI offline+probe job are complete and observed.
- [ ] Phase 5 UI (if in scope): real local dashboard with real subprocess controls/output, no mocks, committed screenshots.
- [ ] Phase 5 E2E/Allure (if in scope): Playwright fixture (dedicated port/health/fresh context) + real journeys pass; PNGs + traces attached; offline pytest excludes E2E and reports deselected count; directory + standalone single-file reports browser-verified; Trace Viewer opens from trace attachment; final report includes video result if in scope.
- [ ] Phase 6 video/GIF (if in scope): real 1080p narrated/subtitled chapters, ffprobe/audio/frame checks pass, SRT/VTT + manifest/index/summary written, silent GIF verified, `--post-only` path works, unrun paths NOT VERIFIED.
- [ ] Phase 7 live model/eval (only if selected): probe exits 0 on model availability + live role report + labelled good/bad judge calibration (+ full multi-role live workflow when selected); accuracy/latency/CPU-GPU evidence documented; marker-live tests excluded from default offline pytest and reported; deterministic gate remains green; `docs/live-model-probe.md` written; optional live-smoke CI skeleton added. When full multi-role live execution is selected: all role nodes run through the approved local model, human gates/decisions/faults and deterministic default remain unchanged, snapshots/artifacts record model/duration, the full-workflow script completes with quality checks passed, and its generated record is gitignored. Cloud/provider execution, provider token/cost accounting, and hosted live runs are marked **NOT VERIFIED**.
- [ ] Phase 8 final verification/publication: final snapshot rerun from the final tree for offline tests, probes, gate exact marker, regression compare exits, E2E/Allure, video/GIF, live layer/full live workflow when in scope, and Markdown validation; README/evidence/verification/architecture updated with observed results; committed small assets current; working tree clean; commit hash, remote/push state, and hosted CI/live-smoke status reported honestly (any unobserved item **NOT VERIFIED**).
- [ ] Optional UI/E2E/report/video layers ran and were verified only if in scope; otherwise marked not applicable.
- [ ] README and docs include architecture/status/quick start/limits/reuse/evidence with observed results; scope boundaries are explicit.
- [ ] CI includes offline tests + probe and applicable smoke job; hosted execution observed or marked **NOT VERIFIED**.
- [ ] Working tree, commit, push, and hosted-run status are reported honestly.
