# Other — pyproject.toml

`pyproject.toml` is the root project manifest and tool configuration for `poc-data-flywheel`. It is declarative TOML, not executable Python: it has no internal calls, outgoing calls, incoming calls, or execution flows. Its role is to define package metadata, runtime and development dependencies, the build backend, and default `pytest` behavior.

## Purpose

This file configures the project as a Python package and development workspace for the Langfuse data flywheel POC described as:

> “Langfuse data flywheel POC: Trace + LLM-as-Judge + root-cause attribution + regression for an HR admin assistant”

It is consumed by tooling before or around application execution:

- `uv` / packaging tools read project metadata, dependencies, dependency groups, and uv-specific build settings.
- A PEP 517 build frontend uses the declared `uv_build` backend to build the distribution.
- `pytest` reads `[tool.pytest.ini_options]` for discovery paths, import path setup, default marker filtering, and custom marker registration.

## Configuration map

```mermaid
flowchart LR
    P[pyproject.toml] --> PROJ[[project]]
    P --> DEV[[dependency-groups.dev]]
    P --> BUILD[[build-system + tool.uv.build-backend]]
    P --> PYTESTCFG[[tool.pytest.ini_options]]
    PROJ --> UV[uv dependency resolution / metadata]
    DEV --> UV
    BUILD --> BACKEND[uv_build backend]
    PYTESTCFG --> PYTEST[pytest]
```

## Project metadata

`[project]` contains PEP 621 package metadata.

| Field | Value | Developer impact |
| --- | --- | --- |
| `name` | `"poc-data-flywheel"` | Distribution/project name. |
| `version` | `"0.1.0"` | Static project version. |
| `description` | Langfuse data flywheel POC description | Identifies the POC scope: tracing, LLM-as-Judge, root-cause attribution, and regression for an HR admin assistant. |
| `readme` | `"README.md"` | Used as the project long description by packaging tools. |
| `requires-python` | `">=3.12"` | Resolvers and environments must use Python 3.12 or newer. |

The distribution name `poc-data-flywheel` is separate from the importable/build module name configured later as `flywheel`.

## Dependencies

### Runtime dependencies

Runtime dependencies are declared in `[project].dependencies`:

| Package | Constraint | Role |
| --- | --- | --- |
| `langfuse` | `==5.3.0` | Exact pin for Langfuse tracing/data flywheel integration. |
| `openai` | `==3.74.1` | Exact pin for the OpenAI SDK used by model-backed workflows. |
| `python-dotenv` | `>=1.0` | Environment variable loading from `.env`-style files. |

The exact pins on `langfuse` and `openai` make runtime behavior reproducible; upgrades should be checked against tracing, judging, and evaluation code.

### Development dependency group

`[dependency-groups]` defines a `dev` group:

```toml
dev = ["pytest>=8.0"]
```

`pytest` is therefore a development/test dependency rather than a runtime distribution dependency. This group is intended for local testing and CI environments that run the test suite.

## Build configuration

`[build-system]` selects `uv_build` as the PEP 517 build backend:

```toml
[build-system]
requires = ["uv_build>=0.11.7,<0.12.0"]
build-backend = "uv_build"
```

The backend version is constrained to `>=0.11.7,<0.12.0`, so builds use the `uv_build` 0.11.x line.

`[tool.uv.build-backend]` configures the module that `uv_build` should package:

```toml
[tool.uv.build-backend]
module-name = "flywheel"
```

This means the build target module name is `flywheel`, not `poc-data-flywheel`. When contributing package code or changing the package layout, keep the `module-name` value aligned with the actual importable module and imports across the codebase.

No console scripts, optional extras, or entry points are declared in this file.

## Test configuration

`[tool.pytest.ini_options]` controls default `pytest` behavior.

| Option | Value | Effect |
| --- | --- | --- |
| `testpaths` | `["tests", "evals"]` | Default discovery roots include both unit/integration tests and evaluation suites. |
| `pythonpath` | `["src", "."]` | Adds `src` and the repository root to `sys.path` during pytest runs, supporting imports from a `src`-layout package and root-level modules without requiring installation first. |
| `addopts` | `"-m 'not e2e and not live'"` | Default test runs exclude tests marked `e2e` or `live`. |
| `markers` | `e2e`, `live` | Registers custom markers so pytest recognizes them explicitly. |

Marker definitions:

- `e2e`: real browser or UI journey tests.
- `live`: tests requiring a live runtime or model.

Default behavior is intentionally conservative: plain `pytest` runs tests under `tests` and `evals` while skipping tests that need a browser/UI, live runtime, or live model.

To include excluded tests, override the marker expression on the command line:

```bash
pytest -m e2e
pytest -m live
pytest -m "e2e or live"
```

## Connection to the rest of the codebase

This file does not import application code and is not part of the runtime call graph. It connects to the codebase through tooling and conventions:

- Runtime code should rely on dependencies declared in `[project].dependencies`: `langfuse`, `openai`, and `python-dotenv`.
- Test and evaluation code should live under `tests` and `evals`, or `testpaths` should be updated when new discovery roots are added.
- Package code should be importable as `flywheel` to match `[tool.uv.build-backend].module-name`.
- Tests that require external systems should be marked `e2e` or `live` so the default `pytest` run remains fast and deterministic.
- `pythonpath = ["src", "."]` allows `pytest` to resolve local source imports during development.

## Contributor guidance

When modifying this file:

- Add runtime libraries to `[project].dependencies`.
- Add test-only or development tools to `[dependency-groups].dev`.
- Keep exact version pins intentional; update them only after validating compatibility with tracing, judging, and evaluation behavior.
- Register new pytest markers in `[tool.pytest.ini_options].markers`.
- If a new marker should be skipped by default, include it in the `addopts` marker expression.
- If adding a new test or evaluation directory, update `testpaths`.
- If renaming the importable package, update `[tool.uv.build-backend].module-name` and all imports consistently.

Typical validation commands:

```bash
uv sync
uv build
pytest
pytest -m "e2e or live"
```
