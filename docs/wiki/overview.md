# wiki-en — Wiki

# wiki-en — Data Flywheel POC

Welcome to the wiki for `poc-data-flywheel`: a deterministic, offline-first proof of concept for a **trace → judge → attribute → fix → regression** data flywheel on Langfuse. The target application is a synthetic **HR admin assistant** that answers certificate and shuttle lookup requests using rule-based logic and local Markdown knowledge.

The goal is to make agent quality improvements measurable and repeatable: capture scenario traces, score them with a deterministic rubric or optional live LLM judge, attribute failures to root causes, propose fixes, and verify that candidate variants do not regress. A real local Langfuse instance provides trace and score storage, while telemetry is best-effort and never changes the answer contract.

## Architecture at a glance

```mermaid
flowchart LR
  CLI["Project Guidance, Packaging, and CLI Configuration"] -->|runs| Runtime["Target Application Runtime"]
  Runtime -->|classifies| Router["Intent Routing and Slot Management"]
  Runtime -->|retrieves| Tools["Knowledge Retrieval and Reference Data"]
  Runtime -->|emits telemetry| Obs["Observability and Langfuse Integration"]
  Obs -->|stores traces/scores| Langfuse[(Local Langfuse)]
  Judge["LLM Judging and Human Calibration"] -->|uses cases/adapters| Suite["Evaluation Scenarios and Suite Execution"]
  Obs -->|scores/traces| Suite
  Attr["Failure Attribution and Regression Analysis"] -->|compares runs| Suite
  Attr -->|feeds fixes| Flywheel["Flywheel Loop and Remediation Automation"]
  Flywheel -->|regression gate| Suite
```

The runtime path starts in [Project Guidance, Packaging, and CLI Configuration](project-guidance-packaging-and-cli-configuration.md), which owns packaging, contributor guidance, and the `python -m flywheel` CLI. [Target Application Runtime](target-application-runtime.md) produces the `TargetOutput` for a turn by calling [Intent Routing and Slot Management](intent-routing-and-slot-management.md) for certificate/shuttle intent and slots, and [Knowledge Retrieval and Reference Data](knowledge-retrieval-and-reference-data.md) for deterministic lexical retrieval over HR and commute Markdown documents. [Observability and Langfuse Integration](observability-and-langfuse-integration.md) emits best-effort traces and scores to Langfuse and also covers operational scripts for prompts, datasets, experiments, live verification, and local OpenCode proxying.

## Key end-to-end flows

Evaluation scenarios are built and executed through [Evaluation Scenarios and Suite Execution](evaluation-scenarios-and-suite-execution.md). The regression demo path starts in `scripts/prepare_regression_demo.py`, calls `run_suite`, and uses `make_case_for` and `expected_tools_for` to construct cases and expected tool behavior. The flywheel path follows the same adapter pattern from `scripts/run_flywheel.py` through `run_flywheel`.

[LLM Judging and Human Calibration](llm-judging-and-human-calibration.md) consumes an already-produced `TargetOutput`. The offline gate is the deterministic rubric path: `judge_output` → `judge_rubric` → `_intent_accuracy` → `_similarity` → `_bigrams`. The optional live judge path uses `judge_llm`, with settings flags resolved through `get_settings` and `_flag`. Calibration data and scripts in `data/` and `scripts/` support comparing automated scores with human labels and building a human-labeled calibration set.

Failures move into [Failure Attribution and Regression Analysis](failure-attribution-and-regression-analysis.md), which classifies failed `TargetOutput` / `JudgeResult` pairs, attaches evidence and remediation guidance, and compares baseline and candidate run exports. [Flywheel Loop and Remediation Automation](flywheel-loop-and-remediation-automation.md) turns scenario traces into judged failures, root-cause attributions, reviewable fix proposals, and regression gates. Telemetry follows the defensive path `create_scores` → `_get_client` → `get_settings` → `_flag`; if Langfuse is disabled, misconfigured, or unavailable, the answer contract remains unchanged.

## Setup

This project requires **Python >= 3.12** and uses `uv_build` with `pytest>=8.0` in the dev dependency group. Runtime dependencies are pinned in `pyproject.toml`, including `langfuse==5.3.0`, `openai==3.74.1`, and `python-dotenv>=1.0`.

```bash
uv sync
uv run pytest
uv run python -m flywheel
```

`pytest` is configured to discover tests in `tests` and `evals`. The deterministic offline path does not require external services. For live Langfuse telemetry, score verification, or the optional OpenAI-compatible OpenCode judge, run a local Langfuse instance and configure the relevant environment variables; `python-dotenv` loads them from `.env` when present.

## Where to start

New contributors should begin with [Project Guidance, Packaging, and CLI Configuration](project-guidance-packaging-and-cli-configuration.md) for commands and packaging, then read [Target Application Runtime](target-application-runtime.md) to see how a turn is produced. Answer behavior lives in [Intent Routing and Slot Management](intent-routing-and-slot-management.md) and [Knowledge Retrieval and Reference Data](knowledge-retrieval-and-reference-data.md); quality gates live in [Evaluation Scenarios and Suite Execution](evaluation-scenarios-and-suite-execution.md) and [LLM Judging and Human Calibration](llm-judging-and-human-calibration.md). Failures become fixes and regression checks through [Failure Attribution and Regression Analysis](failure-attribution-and-regression-analysis.md) and [Flywheel Loop and Remediation Automation](flywheel-loop-and-remediation-automation.md), while documentation and workflow checks are covered by [Developer Workflow and Documentation Tooling](developer-workflow-and-documentation-tooling.md).

For the original requirements and build contract, see `docs/input-requirements.md` and `docs/build-contract.md`. For command examples and observed verification, see `README.md`.
