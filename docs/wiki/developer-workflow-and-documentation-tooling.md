# Developer Workflow and Documentation Tooling

## Purpose and scope

This module provides the developer-facing workflow prompts, Markdown validation, and tooling regression tests used to keep POC generation, documentation authoring, architecture review, and evidence reporting consistent.

It is not an application runtime module. It has no classes and no detected runtime execution flows. Its behavior is driven by:

- Reusable Markdown prompts for coding agents and `jeff-explore-code-skill`.
- A standalone Python validator, `scripts/check_markdown.py`, for Markdown links and code fences.
- Pytest-style regression tests in `tests/test_tooling.py` that exercise the validator and adjacent evaluation/tooling scripts.

External `template/`, `prompts/`, and `plugins/` paths in the prompt headers refer to the upstream POC template pack (`D:/dev/codeflow-demo`), not this repository. When adapting these prompts, resolve pack paths explicitly and do not treat the pack path as a local repository path.

## Source map

| Path | Role |
|---|---|
| `prompts/build-poc-from-scratch.md` | Single-entry prompt for building a POC demo repository from scratch from a linked specification. |
| `prompts/generate-docs.md` | Reusable prompt for generating or refreshing training docs `docs/01-overview.md` through `docs/11-quality-checklist.md`. |
| `prompts/generate-system-architecture.md` | URL-driven prompt for generating or updating `docs/system-architecture.md` with `jeff-explore-code-skill`. |
| `prompts/reuse-poc-template.md` | Reusable prompt for adapting the CodeFlow POC template to an existing target repository. |
| `scripts/check_markdown.py` | Validates Markdown links and code fences for README/docs/prompt/command Markdown files. |
| `tests/test_tooling.py` | Regression tests for auto-added scenarios, fix proposals, labeling queue export, Markdown validation, pipeline suite, rubric regression, batch eval, and recurrence reporting. |

## Reusable prompt contracts

### `prompts/build-poc-from-scratch.md`

This is the single-entry builder prompt for creating a POC demo repository from scratch from a linked specification with the template pack.

It directs the coding agent to read the build contract and adoption guide before writing code:

- `template/rebuild-from-scratch.md`
- `template/template-adoption-guide.md`
- `prompts/generate-system-architecture.md`
- `template/starter/`

It also references the reusable skill `plugins/jeff-codeflow-poc-template/skills/jeff-poc-from-scratch/SKILL.md`, packaged as the `/build-poc-from-scratch` command.

Required inputs in the copy-paste prompt include:

- Linked specification URL or path.
- Target repository path or name.
- Stack constraints, or `choose and record`.
- Evidence scope: Level A `gate only`, Level B `+ real UI/E2E/Allure`, optional video/GIF, optional live model/eval layers including full multi-role local live workflow.
- Allowed dependencies / offline policy.
- Existing code/tests to preserve when extending.
- Architecture review URL, defaulting to the linked specification URL.
- Evidence artifact retention policy.

The prompt enforces a strict order of operations:

1. Establish repository hygiene: Git baseline commit, `AGENTS.md`, `CLAUDE.md`, clean root layout, no nested starter duplicate.
2. Complete Step 0 artifacts before implementation: `docs/input-requirements.md`, `docs/build-contract.md`, `docs/traceability.md`. Inferred decisions must be labelled `INFERRED`. Blocking ambiguities stop implementation.
3. Produce plan and state docs: `docs/poc-plan.md`, `docs/current-state-spec.md`, `docs/target-state-spec.md`, `docs/implementation-prompt.md`, and relevant framework/probe notes.
4. Follow phases 0–8 from `template/rebuild-from-scratch.md`.
5. Generate or update `docs/system-architecture.md` using `jeff-explore-code-skill` with `prompts/generate-system-architecture.md` as the output contract.
6. Copy/adapt `template/starter/` into the target root and replace all sample domain strings, fixtures, scenarios, checks, selectors, and docs.
7. Create dedicated documentation: `docs/user-journeys/UJ-*.md`, `docs/acceptance-criteria/UJ-*.md`, `docs/test-matrix/traceability.md`, optional E2E/video/live-model docs, reusable prompts for adopted layers, and a README with architecture, status, quick start, scenarios, configuration, layout, limits, reuse guide, evidence, and documentation index.
8. Enforce configuration truth: every documented env var/config option must be read and enforced or removed, with tests for supported and rejected modes.
9. Record evidence retention: small inspectable evidence under `results/sample/` or `assets/`; regenerated outputs under `results/final/` and `results/regression-demo/` are gitignored and marked generated/ignored.
10. Run Phase 8 final verification from the final tree and record exact commands, counts, durations, exit codes, and artifacts in `evidence/verification`.
11. Refresh docs/README/architecture status with observed final results; report commit hash, remote/push state, and hosted CI status honestly.
12. Finish with the audit checklist and handoff report from `template/template-adoption-guide.md`.

The required command contract includes:

- Offline tests: `uv run pytest -q` or stack equivalent recorded in `docs/build-contract.md`.
- Gate: `RESULTS_DIR=results/final bash scripts/run_evals.sh` or equivalent, exiting `0` only on success and ending with exactly `== all demo gates passed ==`.
- Regression compare: exit `1` on regression, `0` when no regression.
- Target/evaluator probes: exit `0` when applicable checks pass.
- Optional live model/eval layer: probe exits `0` on applicable checks; marker-live tests excluded from default offline pytest.
- CI reproducibility: every external CLI/runtime invoked by CI or the gate must be declared in the target manifest/lockfile and installed by CI; no machine-global binary assumed.
- Entry-point truth: every documented command, package script, and entry path must resolve to an existing file.

The phase 0–8 evidence contract defines Level A baseline evidence and Level B optional layers:

- Phase 0–4: Git baseline, Step 0 docs, deterministic target + scenarios/tests, probes, one-command gate, regression compare, evidence docs, retained evidence policy, CI offline + probe job.
- Phase 5 UI/E2E/Allure: real local dashboard, real subprocess controls/output, Playwright fixture with dedicated port/health check/fresh context, PNG screenshots + Playwright trace per test, marker `e2e` excluded from default offline pytest, Allure 3 results with MIME `application/vnd.allure.playwright-trace`, directory + standalone single-file reports, browser verification, Trace Viewer verification.
- Phase 6 video/GIF: real 1920x1080 browser chapters, timed SRT/VTT captions and narration, H.264/AAC mux with burned subtitles via ffmpeg, ffprobe/frame checks, manifest/index/summary, Allure video result, silent 1280x720 4fps GIF, `--post-only` path.
- Phase 7 live model/eval: approved local model runtimes/models only, deterministic gate remains model-free and green, probe script, marker-live tests excluded from default offline pytest, judge calibration on labelled good/bad cases, accuracy/latency/resource evidence, rejected models/reasons, optional manual live-smoke CI job, `docs/live-model-probe.md`. Full multi-role live execution must add an explicit mode such as `execution_mode="live"` while preserving human gates, decision/fault logic, and deterministic default.
- Phase 8 final verification/publication: rerun every applicable layer from the final code state, refresh README/evidence/verification/architecture, commit small assets, leave generated results ignored, report commit/push/hosted status honestly.

The prompt ends with a completion checklist covering Git baseline, `AGENTS.md`/`CLAUDE.md`, Step 0 docs, architecture docs, user journeys/acceptance criteria/test matrix, config truth, evidence retention, CI, command truth, Markdown validation, optional layers, final verification, and honest reporting.

Rules enforced by the prompt include:

- No fabricated pass counts, scores, thresholds, screenshots, reports, CI runs, or hosted status.
- Mark unexecuted, unavailable, hosted-only, or inferred items **NOT VERIFIED**.
- Synthetic/redacted fixtures only; no secrets, tokens, real PII, or private URLs.
- Real target calls only in evaluation/E2E paths; do not mock target outputs in gated tests.
- Preserve existing code/tests and repository conventions; ask one concise question only for genuinely blocking ambiguity.
- Document accepted scope gaps explicitly instead of leaving them implicit.
- Report exact results, evidence paths, commit/push state, and remaining limitations.

### `prompts/generate-docs.md`

This prompt generates or refreshes the training documentation set from repository evidence:

- `docs/01-overview.md` — purpose, scope, key capabilities, limits.
- `docs/02-prerequisites.md` — runtime/tooling requirements and verified versions.
- `docs/03-architecture.md` — concise training overview + Mermaid diagram linking to `docs/system-architecture.md`.
- `docs/04-installation.md` — setup/dependency commands and env/config.
- `docs/05-user-guide.md` — CLI/API usage, human gates, core workflows.
- `docs/06-demo-scenarios.md` — scenario table and expected highlights.
- `docs/07-hands-on-labs.md` — safe exercises using real commands.
- `docs/08-verification.md` — commands and links to observed evidence.
- `docs/09-troubleshooting.md` — observed error conditions and resolutions.
- `docs/10-faq.md` — scope/behavior questions.
- `docs/11-quality-checklist.md` — checked/unchecked quality items with evidence.

It instructs `jeff-explore-code-skill` to inspect existing docs/tests/scripts and evidence files such as `docs/evidence.md`, `docs/gate-report.md`, `docs/verification.md`, `README.md`, and `tests/evals/scripts`.

Requirements:

1. Ground each claim in actual source, docs, tests, or observed command outputs; cite `file:line` or evidence doc where useful.
2. Do not invent commands, outputs, counts, timings, screenshots, or capabilities.
3. Mark unexecuted/unavailable/hosted/inferred items **NOT VERIFIED**.
4. Keep links relative to `docs/`; validate links, tables, fences, and placeholders.
5. Preserve existing user content; update only requested files or clearly stale facts.
6. Report files changed, validation performed, evidence limits, and **NOT VERIFIED** items.

### `prompts/generate-system-architecture.md`

This prompt generates or updates `docs/system-architecture.md` from a URL supplied by the user.

Required inputs are Source URL, optional Output path, optional Local checkout, optional Branch/tag/commit, optional Scope, and optional Target focus. The default output path is `docs/system-architecture.md`.

The prompt has three phases:

1. **Phase 1 — Resolve source and evidence.** Record exact URL/path, retrieval date, access result, resolved repository/branch/commit/HEAD, clean/dirty state, remotes/tags if available, and source type. For specification/documentation pages, cite section headings/anchors. For repositories without a local checkout, clone/fetch into a temporary/user-level path without modifying the source. Check availability of CodeGraph/GitNexus MCP and CLI alternatives, including `codegraph status`, `codegraph init --local-only -y <repo>`, `codegraph sync .`, `codegraph explore "<query>" -p <repo>`, `npx gitnexus analyze`, `npx gitnexus impact "<symbol>" --direction upstream`, and `detect-changes --scope all`. Keep `.codegraph/` and `.gitnexus/` gitignored. Distinguish unavailable tools from empty results and verified native alternatives.
2. **Phase 2 — Investigate with `jeff-explore-code-skill`.** Identify entry points, runtime surfaces, major functions/classes, dependencies, data flow, configuration, fixtures, tests/evaluation suites, scripts, UI, and CI. Trace major call paths from entry point to downstream calls, side effects, outputs, error branches, and exit codes. Inspect Git history, blame, related commits/PRs, and ownership where available. Separate direct evidence from inferred relationships and cite `file:line` or document section/line references.
3. **Phase 3 — Write or update the document.** Use Parts I–IV when full scope is requested, or write selected parts and state omitted parts:
   - Part I — System Architecture: metadata, evidence availability, architecture summary, Mermaid component diagram, module inventory, entry points and call flow, lifecycle/state/failure handling, data/config/interface/observability contracts, dependencies/runtime topology, tests/probes/verification evidence, Git history context, risks/unknowns/**NOT VERIFIED** items, required-evidence checklist.
   - Part II — System Detailed Design: class/data model, configuration/validation/CLI/algorithm descriptions, deterministic/runtime loop flows, error/return/exit-code catalog, state/concurrency/performance/resource/determinism analysis, design rationale traceability, change recipes, verification coverage matrix.
   - Part III — User Journeys: actors, surfaces, journey inventory, journey map, step tables with exact command/action and observed evidence path, journey coverage matrix, evidence-based pain points/opportunities.
   - Part IV — Verification Tooling Inventory: verification stack by layer, repo-native verification components, installed tools/package/CLI availability, optional UI/dashboard/reporting/observability options, journey-to-tooling matrix, prioritized recommendation, verification gaps, observed checks.

Evidence labels are **VERIFIED** for observed results and **NOT VERIFIED** or inference for unexecuted, unavailable, hosted-only, or inferred claims. The output validation checklist requires source URL, resolved branch/commit, retrieval date, access result, `file:line` or document section evidence, actual component/symbol names in Mermaid diagrams, complete or explicitly omitted Parts I–IV, separated verified/inference/**NOT VERIFIED** claims, valid Markdown tables/links/fences/placeholders, no secrets/credentials/private URLs/real PII, and preservation of existing sections/links when updating.

### `prompts/reuse-poc-template.md`

This prompt adapts the existing CodeFlow POC template to a target repository. It explicitly points from-scratch POC builds to `template/poc-build-prompt.md`, `template/rebuild-from-scratch.md`, and the `jeff-poc-from-scratch` skill.

Target inputs include:

- Target repo/path.
- Target entry point / invocation: `CLI_COMMAND | FUNCTION | HTTP_API | LOCAL_UI | JOB`.
- Target type: deterministic app, workflow/orchestration POC, LLM app, RAG, tool agent, or other.
- Evaluation/evidence goal.
- Existing inputs/outputs/state.
- Constraints such as local-only, approved runtime, resource limits, no network, repo conventions.
- Evidence scope: Level A gate only, Level B UI/E2E/report, video/GIF, live model/eval layers including optional full multi-role local live workflow.
- Fixtures/data rules.
- Side effects to guard.
- Existing code/tests/docs to preserve.

Workflow:

1. Investigate the target first with `jeff-explore-code-skill`; record evidence, assumptions, and **NOT VERIFIED** gaps.
2. Complete Step 0 from `template/rebuild-from-scratch.md`: `docs/input-requirements.md`, `docs/build-contract.md`, `docs/traceability.md`; record accepted vs out-of-scope layers.
3. Write/review `docs/current-state-spec.md`, `docs/target-state-spec.md`, and a human-reviewable implementation plan before code.
4. Reuse/adapt template seams: workflow/role/spec/quality engine, scenario adapter and exact checks, one-command gate, regression compare, evidence docs. Copy/adapt `template/starter/` into the target root and replace sample CodeFlow domain strings, fixtures, scenarios, checks, and docs.
5. Match layers to real target capabilities; omit unsupported layers and record why. Keep human gates, spec approval, missing-evidence handling, and deterministic behavior as invariants when applicable.
6. Add target-specific scenarios, negative controls/faults, regression exports, tests, probe, and gate updates. Keep default tests deterministic/offline unless a live layer is explicitly in scope.
7. Update README, `docs/user-journeys/`, `docs/acceptance-criteria/`, `docs/test-matrix/traceability.md`, `docs/system-architecture.md`, and evidence docs with observed results only.
8. Run exact commands and report offline tests, probes, full gate with final line `== all demo gates passed ==`, regression compare exits, optional E2E/report/video results, commit/push/hosted status, and remaining **NOT VERIFIED** items.

Rules mirror the build prompt: real target calls only, synthetic/redacted fixtures only, no fabricated evidence, preserve existing code/tests/docs, ask one concise question only for genuinely blocking ambiguity, and report inaccessible linked docs rather than guessing.

## Markdown validator: `scripts/check_markdown.py`

`scripts/check_markdown.py` validates Markdown links and code fences for README and documentation Markdown files. It is a standalone script with no classes and no external network calls.

### Constants

| Symbol | Value / purpose |
|---|---|
| `ROOT` | `Path(__file__).resolve().parents[1]`; repository root derived from the script location. |
| `LINK_RE` | `re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")`; extracts Markdown link targets. |
| `INLINE_CODE_RE` | `re.compile(r"`[^`]*`")`; removes inline code spans before link scanning. |
| `SKIP_PREFIXES` | `("http://", "https://", "mailto:", "#", "/")`; link targets skipped by the validator. |
| `SKIP_REL_DIRS` | `("docs/pack/",)`; verbatim upstream pack copies whose relative links are written against the pack root. |

### Functions

#### `_markdown_files() -> list[Path]`

Collects Markdown files to check:

- `README.md` if present.
- All `*.md` under `docs/` via `rglob`, sorted.
- All `*.md` under `prompts`, `skills`, `.claude/commands`, and `.opencode/commands` when those directories exist, sorted.

#### `_check_file(path: Path) -> list[str]`

Validates one Markdown file and returns a list of problem strings.

Behavior:

1. Returns immediately for paths under `docs/pack/`.
2. Reads the file as UTF-8.
3. Iterates lines with 1-based line numbers.
4. Toggles `in_fence` whenever `line.strip().startswith("```")` and increments `fence_lines`.
5. Skips lines while `in_fence` is true.
6. Removes inline code spans with `INLINE_CODE_RE.sub("", line)` before scanning links.
7. For each `LINK_RE` match:
   - Strips surrounding `<>`.
   - Skips empty targets and targets starting with `SKIP_PREFIXES`.
   - Splits off `#fragment` and skips if the remaining target is empty.
   - Resolves `(path.parent / target).resolve()`.
   - Appends `f"{path.relative_to(ROOT)}:{number}: broken link {target!r}"` if the candidate does not exist.
8. Appends `f"{path.relative_to(ROOT)}: unbalanced code fence"` if `in_fence` is still true at EOF.

#### `main() -> int`

Orchestrates validation:

1. Calls `_markdown_files()`.
2. Skips files under `docs/pack/` and increments `skipped`.
3. Calls `_check_file(path)` for each remaining file and increments `checked`.
4. Prints:

   `markdown check: {checked} file(s) checked, {skipped} pack copy(ies) skipped, {len(problems)} problem(s)`

5. Prints `FAIL {problem}` for each problem.
6. Returns `1` if `problems` is non-empty, otherwise `0`.

The script entry point is:

```python
if __name__ == "__main__":
    raise SystemExit(main())
```

### Validation behavior and limits

The validator catches:

- Broken relative Markdown links outside fenced code blocks and inline code spans.
- Unbalanced triple-backtick code fences.

The validator intentionally ignores:

- External links starting with `http://`, `https://`, or `mailto:`.
- Fragment-only links starting with `#`.
- Absolute paths starting with `/`.
- Link targets inside fenced code blocks or inline code spans.
- Plain paths in prose that are not Markdown link syntax.
- Files under `docs/pack/`, because those are verbatim copies of the upstream template pack with links relative to the pack root.

The validator does not check:

- External URL reachability.
- Fragment/anchor existence.
- Table column counts.
- Mermaid syntax.
- Code fence language identifiers.
- Image syntax beyond Markdown link target existence.

It assumes Markdown files are readable as UTF-8. Fence detection toggles on any stripped line starting with ```` ``` ````.

## Tooling regression tests: `tests/test_tooling.py`

`tests/test_tooling.py` verifies documentation validation and adjacent tooling/evaluation scripts. It imports `run_flywheel` from `evals.flywheel` and `all_scenarios`, `by_id` from `evals.scenarios`. It defines `ROOT = Path(__file__).resolve().parents[1]` and uses `tmp_path` plus `subprocess.run(..., cwd
