# Other — tests

## Purpose

The `tests/` module is the deterministic verification suite for the HR admin assistant demo and its evaluation flywheel. It pins the behavior of the `baseline` and `fixed` variants, the rubric judge, root-cause attribution, regression comparison, configuration resolution, retrieval, and the CLI scripts used to generate reports and labeling artifacts.

There are no incoming production calls into this module. `pytest` discovers the `test_*.py` files directly, and each test function is an independent entry point. No single runtime execution flow exists for the module as a whole; the suite is organized by behavioral layer.

## Position in the codebase

```mermaid
flowchart LR
  Pytest["pytest discovery"] --> AppTests["tests/test_app.py"]
  Pytest --> Unit["router, slots, tools, config, compare tests"]
  Pytest --> EvalTests["judge, attribution, flywheel tests"]
  Pytest --> Tooling["tests/test_tooling.py"]
  AppTests --> App["flywheel.app.run_target"]
  Unit --> Core["flywheel.router / slots / tools / config / compare"]
  EvalTests --> Evals["evals.flywheel / adapter / scenarios + flywheel.judge"]
  Tooling --> Scripts["scripts/*.py + data/*.json"]
  Evals --> Core
  Scripts --> Evals
```

The suite connects to the rest of the codebase through these main surfaces:

- `flywheel.app.run_target` for end-to-end assistant behavior.
- `flywheel.router.classify`, `flywheel.slots.extract_slots`, `flywheel.slots.merge_slots`, `flywheel.tools.load_chunks`, and `flywheel.tools.retrieve` for component-level behavior.
- `flywheel.config.get_settings`, `flywheel.config.clear_settings_cache`, and `flywheel.config.resolve_fixes` for environment-driven settings and fix flags.
- `flywheel.compare.compare_records` for regression semantics.
- `flywheel.judge.judge_output` and `flywheel.judge.judge_rubric` for rubric scoring.
- `flywheel.run_context.SessionState` and `flywheel.run_context.TargetOutput` for multi-turn state and judge inputs.
- `evals.flywheel.run_flywheel`, `evals.adapter.make_case_for`, `evals.scenarios.all_scenarios`, and `evals.scenarios.by_id` for scenario-driven evaluation.
- `scripts/*.py` invoked through `subprocess.run(..., cwd=ROOT, capture_output=True, text=True, check=True)` for CLI and artifact checks.

## How the suite works

Tests are deterministic and offline by default. The suite repeatedly compares `variant="baseline"` against `variant="fixed"` to verify that the fixed variant resolves the article’s four failure classes while the baseline reproduces them. Fault injection is used to reintroduce specific bugs without changing production code.

Common patterns include:

- `run_target(query, variant=..., session=..., fault=..., mode=...)` for assistant-level assertions on `answer`, `intent`, `tools_called`, `trace`, `plan`, and `trace_id`.
- `run_flywheel(variant=..., judge_mode="rubric", output_path=...)` for full evaluation records containing `scenarios` and `summary`.
- `make_case_for(scenario, variant=variant)` followed by `judge_output(...)` for scenario-level judge checks.
- `TargetOutput(answer=..., intent=..., retrieval_context=...)` for direct rubric tests.
- `SessionState()` for multi-turn tests, including `session.repeat_questions`.
- `monkeypatch.delenv` / `monkeypatch.setenv` plus `clear_settings_cache()` for environment isolation.
- `tmp_path` for generated reports and CLI outputs.
- `ROOT = Path(__file__).resolve().parents[1]` for subprocess commands run from the repository root.
- `LANGFUSE_TRACING_ENABLED=0` in subprocess tests that invoke evaluation scripts.

Internal helpers keep repeated setup small:

- `_baseline_by_id()` in `tests/test_attribution.py` calls `run_flywheel(variant="baseline", judge_mode="rubric")` and indexes `record["scenarios"]` by `row["id"]`.
- `_judge()` in `tests/test_judge.py` calls `by_id(scenario_id)`, `make_case_for(scenario, variant=variant)`, and `judge_output(...)`.
- `_record()` in `tests/test_compare.py` builds minimal comparison records with `scenarios` entries containing `id`, `passed`, and `score`.

## Test suite map

| File | Focus | Main APIs / patterns |
| --- | --- | --- |
| `tests/test_app.py` | End-to-end assistant behavior, multi-turn state, trace shape, faults, guards | `run_target`, `SessionState`, `ASK_PURPOSE_ANSWER`, `ASK_TYPE_ANSWER`, `POLICY_QUESTION_ANSWER`, `UNKNOWN_ANSWER` |
| `tests/test_attribution.py` | Root-cause attribution on baseline bad cases and fixed clean run | `_baseline_by_id`, `run_flywheel` |
| `tests/test_compare.py` | Regression comparison semantics | `_record`, `compare_records` |
| `tests/test_config.py` | Environment settings and fix resolution | `get_settings`, `clear_settings_cache`, `resolve_fixes`, `monkeypatch`, `tmp_path` |
| `tests/test_flywheel.py` | End-to-end flywheel improvement and faulted regression | `run_flywheel` |
| `tests/test_judge.py` | Rubric judge, calibration agreement, invalid modes | `all_scenarios`, `by_id`, `make_case_for`, `judge_output`, `judge_rubric`, `TargetOutput`, `pytest.mark.parametrize` |
| `tests/test_router.py` | Intent routing, including keyword-less bus question | `classify` |
| `tests/test_slots.py` | Slot extraction and session write-back | `extract_slots`, `merge_slots` |
| `tests/test_tooling.py` | CLI scripts, generated artifacts, auto-added scenario | `run_flywheel`, `all_scenarios`, `by_id`, `subprocess.run` |
| `tests/test_tools.py` | Deterministic knowledge loading and retrieval | `load_chunks`, `retrieve` |

## App-level contracts

`tests/test_app.py` verifies the observable behavior of `run_target`.

Key assertions:

- `test_bus_answer_ignores_archive`: the fixed bus answer uses the latest timetable, returns `intent == "bus"`, and calls `("route", "retrieve_knowledge")`.
- `test_router_fix_handles_keyword_less_bus_question`: `"我明天去总部开会，几点有车"` routes to `bus` and includes `"8:00"`.
- `test_baseline_router_misroutes_to_proof`: the same query under `variant="baseline"` routes to `proof` and returns `"已为您提交在职证明申请。"`.
- `test_baseline_retrieval_returns_stale_time`: baseline bus retrieval starts with stale `"7:30"`.
- `test_fixed_proof_answer`: fixed proof generation includes proof type, purpose, copies, approval, and SLA.
- `test_ambiguous_proof_asks_for_type`: `"开个证明"` returns `ASK_TYPE_ANSWER`.
- `test_policy_question_does_not_submit_proof`: policy questions return `POLICY_QUESTION_ANSWER`.
- `test_missing_purpose_asks_question`: `"开个收入证明"` returns `ASK_PURPOSE_ANSWER`.
- `test_multi_turn_fixed_completes_with_provided_purpose`: with a shared `SessionState`, `"签证啊"` completes the proof request.
- `test_multi_turn_baseline_slot_stuck_repeats_question`: baseline repeats `ASK_PURPOSE_ANSWER` and increments `session.repeat_questions` to `1`.
- `test_unknown_intent_guard`: `"今天天气怎么样"` returns `UNKNOWN_ANSWER` and only calls `("route",)`.
- `test_trace_contains_four_stages`: `output.trace` step names and `output.plan` are `["route", "slots", "retrieve", "generate"]`; `output.trace_id is None` because tracing is disabled offline.
- `test_fault_wrong_answer`: `fault="wrong_answer"` returns `"Incorrect response."`.
- `test_fault_retrieval_miss_reintroduces_bug`: `fault="retrieval_miss"` reintroduces `"7:30"`.
- `test_unknown_fault_raises`: unknown faults raise `ValueError` matching `"Unknown fault"`.
- `test_unsupported_mode_raises`: `mode="live"` raises `ValueError` matching `"Unsupported mode"`.
- `test_out_of_scope_purpose_transfers_to_hr`: `"开个在职证明，落户用"` returns the HR transfer message.
- `test_empty_query_gets_capability_guard`: empty input returns `UNKNOWN_ANSWER`.

## Component contracts

### Router

`tests/test_router.py` checks `classify(query, fix_router=...)`:

- `"明天研发园到总部的班车几点"` routes to `bus` even with `fix_router=False`.
- `"我明天去总部开会，几点有车"` misroutes to `proof` with `fix_router=False`, but routes to `bus` with `fix_router=True` and `matched_rule == "few_shot_location_time_rule"`.
- `"开个收入证明，签证用"` routes to `proof` with `fix_router=True`.
- `"今天天气怎么样"` routes to `unknown` with `fix_router=True`.

### Slots

`tests/test_slots.py` checks `extract_slots` and `merge_slots`:

- Fixed extraction from `"帮我开个在职证明，贷款用，2份"` returns `proof_type == "在职证明"`, `purpose == "贷款"`, and `copies == 2`.
- Baseline extraction from `"开个收入证明，签证用"` misses `purpose`.
- Fixed write-back preserves `proof_type == "收入证明"` and fills `purpose == "签证"` across two turns.
- Baseline does not persist `purpose`; `state.get("purpose") is None`.
- Bus slot extraction returns `{"direction": "总部→研发园", "date": "明天"}`.

### Retrieval

`tests/test_tools.py` checks `load_chunks` and `retrieve`:

- `load_chunks(include_archive=False)` includes `bus_timetable.md` and excludes `bus_timetable_v1.md`.
- `load_chunks(include_archive=True)` includes `bus_timetable_v1.md`.
- `retrieve(..., prefer_text="总部 → 研发园", source_filter="bus_timetable.md")` ranks the reverse-direction section first and includes `"8:30"`.
- `retrieve(..., include_archive=True, prefer_archive=True, prefer_text="研发园 → 总部", source_filter="bus_timetable.md", top_k=1)` ranks stale `bus_timetable_v1.md` first and includes `"7:30"`.
- `retrieve(..., source_filter="hr_handbook.md")` includes policy facts `"部门主管审批"` and `"财务复核"`.

### Config and fix resolution

`tests/test_config.py` isolates environment state with `clear_settings_cache()`.

Default settings after deleting `DEMO_MODE`, `RESULTS_DIR`, `KNOWLEDGE_DIR`, `AGENT_VARIANT`, and `RETRIEVAL_TOP_K`:

- `settings.mode == "deterministic"`
- `settings.thresholds == {"faithfulness": 4.0, "intent_accuracy": 4.0}`
- `settings.knowledge_dir.name == "knowledge"`
- `settings.variant == "fixed"`
- `settings.top_k == 5`

Environment overrides are verified with `monkeypatch.setenv` and `tmp_path` for `RESULTS_DIR` and `KNOWLEDGE_DIR`.

`resolve_fixes(settings, variant=...)` expectations:

| Call | Expected fix flags |
| --- | --- |
| `variant="fixed"` | `router`, `retrieval`, `slots`, and `prompt` all truthy |
| `variant="baseline"` | all four flags falsy |
| `variant="fixed", fault="retrieval_miss"` | `router`, `slots`, and `prompt` truthy; `retrieval` falsy |
| `variant="turbo"` | raises `ValueError` containing `"Unsupported variant"` |

### Regression comparison

`tests/test_compare.py` verifies `compare_records(baseline, candidate, tolerance=...)` returns a list of regression dictionaries with `kind`.

| Scenario | Expected result |
| --- | --- |
| Identical passing records | `[]` |
| `passed=True` to `passed=False` | one regression with `kind == "pass_to_fail"` |
| Score `1.0` to `0.8`, `tolerance=0.05` | one regression with `kind == "score_drop"` |
| Score `1.0` to `0.96`, `tolerance=0.05` | `[]` |
| Baseline scenario missing from candidate | one regression with `kind == "missing_candidate_scenario"` |

## Flywheel and attribution contracts

`tests/test_flywheel.py` and `tests/test_attribution.py` pin the evaluation flywheel’s core claim: baseline fails the article’s bad cases with attributable root causes, and fixed passes them.

`test_flywheel_improves_baseline_to_fixed` asserts:

- `baseline["summary"]["failed"] == 14`
- `fixed["summary"]["failed"] == 0`
- `fixed["summary"]["pass_rate"] == 1.0`
- baseline root-cause set is `{"routing_error", "retrieval_miss", "slot_stuck", "prompt_ambiguity"}`
- `fixed["summary"]["avg_faithfulness"] >= baseline["summary"]["avg_faithfulness"]`

`test_flywheel_fault_retrieval_miss_fails_bus_cases` asserts that `run_flywheel(variant="fixed", fault="retrieval_miss", judge_mode="rubric")` fails exactly `{"S1", "S2", "S6", "S11", "S15", "S16"}` and produces `{"retrieval_miss": 6}`.

`test_article_four_failures_are_attributed` pins baseline attribution by scenario ID:

| Scenario ID(s) | Expected `attribution["root_cause"]` |
| --- | --- |
| `S1` | `routing_error` |
| `S2`, `S11`, `S15`, `S16` | `retrieval_miss` |
| `S3`, `S10`, `S12`, `S13` | `slot_stuck` |
| `S4`, `S7` | `prompt_ambiguity` |

`test_passing_case_has_no_attribution` asserts `S8` and `S14` have `root_cause == "none"` and `is_bad_case is False`.

`test_fixed_variant_has_no_bad_cases` asserts `record["summary"]["failed"] == 0` and `record["summary"]["root_cause_counts"] == {}`.

## Judge and calibration

`tests/test_judge.py` verifies both scenario-level judging and direct rubric behavior.

- `test_fixed_variant_passes_judge` is parametrized over `all_scenarios()` and asserts `result.passed`, `result.faithfulness.score >= 4`, and `result.intent_accuracy.score >= 4`.
- `test_baseline_variant_fails_judge` is parametrized over `["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S9", "S10", "S11", "S12", "S13", "S15", "S16"]` and asserts `result.passed is False`.
- `test_guard_scenario_passes_both_variants` asserts `S8` passes for both `baseline` and `fixed`.
- `test_faithfulness_flags_unsupported_claims` constructs a `TargetOutput` with unsupported `"6:30"`, `"CEO 审批"`, and `"2 份"` claims and asserts `faithfulness.score == 1` and `passed is False`.
- `test_calibration_fixture_agrees` loads `data/judge_calibration.json`, calls `judge_rubric(...)` for each sample, and requires exact agreement on `human_faithfulness` and `human_intent_accuracy` for at least `0.9` of samples.
- `test_invalid_judge_mode_raises` calls `judge_output(..., mode="magic")` and expects `ValueError` matching `"Unsupported judge mode"`.
- `test_rubric_penalises_conflicting_copies` asserts `intent_accuracy.score == 2` when the answer says `"2份"` while expected output says `"1份"`.
- `test_rubric_flags_out_of_domain_answer_for_unknown_intent` asserts `faithfulness.score == 1` and `passed is False` when an `unknown` intent answers `"今天晴。"`.

## Tooling and CLI coverage

`tests/test_tooling.py` exercises generated scenarios, fix proposals, labeling exports, markdown checks, pipeline steps, regression demos, batch evaluation, and recurrence reporting.

| Test | Script / artifact | Key assertions |
| --- | --- | --- |
| `test_auto_added_scenario_is_loaded` | `evals.scenarios.by_id("S16")`, `all_scenarios()` | `expected_intent == "bus"`, `metadata["observed_bad_case"] == "true"`, `len(all_scenarios()) == 16` |
| `test_propose_fix_generates_markdown` | `scripts/propose_fix.py` | stdout contains `"bad_cases"`; markdown contains all four root causes; `candidates.json == []` |
| `test_export_labeling_queue` | `scripts/export_labeling_queue.py` | `len(rows) == 2 * len(all_scenarios())`; human score fields are `None` |
| `test_human_labeling_template_has_null_scores` | `data/human_labeling_template.json` | `template[0]["human_faithfulness"] is None` |
| `test_markdown_check_passes` | `scripts/check_markdown.py` | stdout contains `"0 problem(s)"` |
| `test_pipeline_suite_step_passes` | `scripts/pipeline.py --steps suite` | stdout contains `"== pipeline passed =="`; writes `run_export.json` and `pipeline.json` |
| `test_judge_mode_regression_uses_rubric` | `scripts/prepare_regression_demo.py --judge-mode rubric --workers 4` | `faulted["summary"]["failed"] == 6`, `reverted["summary"]["failed"] == 0`, `faulted["judge_mode"] == "rubric"` |
| `test_run_batch_eval_rubric` | `scripts/run_batch_eval.py --judge-mode rubric --workers 2` | JSONL rows `B1` and `B2`; summary has `total == 2`, `passed == 2`, `errors == 0` |
| `test_recurrence_report_offline` | `scripts/recurrence_report.py --from-export` | `totals["total"] == 4`, `recurrence_rate == 0.5`, snapshot bad-case rates `1.0` and `0.5` |

Subprocess tests run with `cwd=ROOT` and `check=True`. Tests that invoke evaluation scripts set `LANGFUSE_TRACING_ENABLED=0` to keep execution offline.

## Contributor guidance

- Run the suite from the repository root so `ROOT = Path(__file__).resolve().parents[1]` and subprocess commands resolve correctly.
- Keep tests deterministic and offline. Do not introduce live-mode calls into the default suite.
- When changing environment-driven settings, call `clear_settings_cache()` before and after assertions, as in `tests/test_config.py`.
- When adding or changing scenarios, update `all_scenarios()` expectations, judge pass/fail lists, attribution mappings, and any `len(all_scenarios())` assertions.
- When changing the rubric, verify `data/judge_calibration.json` still meets the `>= 0.9` exact-agreement threshold in `test_calibration_fixture_agrees`.
- When changing knowledge documents, update `tests/test_tools.py` and `tests/test_app.py` assertions for archive inclusion, direction preference, stale timetable behavior, and handbook policy facts.
- When changing CLI output or generated artifact schemas, update the corresponding `subprocess.run` assertions in `tests/test_tooling.py`.
- When changing baseline or fixed behavior, re-check the pinned failed counts, failed scenario IDs, and root-cause counts in `tests/test_flywheel.py` and `tests/test_attribution.py`.
