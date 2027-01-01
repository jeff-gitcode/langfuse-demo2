# Repository Validation Tooling

`scripts/check_markdown.py` is a standalone Python 3 validation script for local Markdown link targets and fenced code block balance. It reads Markdown files from the repository root computed from its own location, collects all problems in one pass, prints them, and exits non-zero when validation fails.

The script has no project-module imports and no incoming or outgoing project calls in the call graph. It is intended to be run directly as a repository validation tool.

## Entry Point and Execution Flow

Execution starts at:

```python
if __name__ == "__main__":
    raise SystemExit(main())
```

`main() -> int` coordinates discovery, filtering, validation, reporting, and the process exit status. It calls `_markdown_files()` to build the candidate file list and `_check_file(path: Path)` for each non-skipped file.

```mermaid
flowchart TD
    A["main()"] --> B["_markdown_files()"]
    B --> C{"relative path starts with SKIP_REL_DIRS?"}
    C -- yes --> D["increment skipped"]
    C -- no --> E["_check_file(path)"]
    E --> F["collect problems"]
    D --> G["print summary and FAIL lines; return 0 or 1"]
    F --> G
```

## File Discovery and Exclusions

`ROOT = Path(__file__).resolve().parents[1]` resolves to the repository root because the script lives under `scripts/`.

`_markdown_files() -> list[Path]` returns Markdown files in this order:

1. `README.md`, if it exists.
2. `docs/**/*.md`, sorted, if `docs/` exists.
3. `prompts/**/*.md`, `skills/**/*.md`, `.claude/commands/**/*.md`, and `.opencode/commands/**/*.md`, sorted per directory, for each directory that exists.

Although the module docstring mentions `README.md` and `docs/**/*.md`, the implementation also scans prompt, skill, and command Markdown trees.

`SKIP_REL_DIRS = ("docs/pack/",)` excludes verbatim copies of the upstream template pack. Their relative links are written against the pack root, not this repository. Both `main()` and `_check_file()` check `path.relative_to(ROOT).as_posix()` against `SKIP_REL_DIRS`; `main()` counts these files as skipped, while `_check_file()` returns an empty problem list defensively if called directly.

## Key Components

| Symbol | Role |
| --- | --- |
| `ROOT` | Repository root derived from `Path(__file__).resolve().parents[1]`. |
| `LINK_RE` | Regex for inline Markdown link targets: `r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"`. |
| `SKIP_PREFIXES` | Target prefixes ignored by link validation: `("http://", "https://", "mailto:", "#", "/")`. |
| `SKIP_REL_DIRS` | Relative directory prefixes excluded from validation: `("docs/pack/",)`. |
| `_markdown_files()` | Discovers candidate Markdown files under `ROOT`. |
| `_check_file(path: Path)` | Reads one UTF-8 Markdown file and returns `list[str]` of validation problems. |
| `main()` | Runs discovery, skip counting, validation, reporting, and returns `1` on failure or `0` on success. |

## Validation Rules

`_check_file(path: Path)` reads the file with `path.read_text(encoding="utf-8")` and scans it line by line using `enumerate(text.splitlines(), start=1)`.

### Code Fences

The checker tracks fenced code blocks with `in_fence` and `fence_lines`:

- A line whose stripped form starts with `` ``` `` toggles `in_fence = not in_fence` and increments `fence_lines`.
- Lines inside a fence are skipped before link scanning.
- If `in_fence` is still `True` at end of file, `_check_file()` appends:

```text
{path.relative_to(ROOT)}: unbalanced code fence
```

`fence_lines` is maintained but is not used in diagnostics. Fence detection is based only on stripped lines starting with `` ``` ``; indented code blocks and tilde fences are not treated as fences.

### Link Targets

Outside code fences, `_check_file()` applies `LINK_RE.findall(line)` to each line. The regex captures inline link destinations of the form `[text](target)` with an optional double-quoted title. Because it searches for `[...](...)` substrings, it also matches the bracketed portion of inline image syntax such as `![alt](image.png)`.

For each captured target:

1. `target = target.strip("<>")` removes surrounding angle brackets used for Markdown destinations such as `<path/to/file.md>`.
2. Empty targets and targets starting with any `SKIP_PREFIXES` entry are ignored:
   - `http://`
   - `https://`
   - `mailto:`
   - `#`
   - `/`
3. `target = target.split("#", 1)[0]` removes fragment identifiers. If nothing remains, the target is ignored.
4. `candidate = (path.parent / target).resolve()` resolves the target relative to the Markdown file's directory.
5. `candidate.exists()` checks only filesystem existence.

If the candidate does not exist, `_check_file()` appends:

```text
{path.relative_to(ROOT)}:{number}: broken link {target!r}
```

The reported `target` is the post-processing target after angle-bracket stripping and fragment removal.

## Output and Exit Status

`main()` prints one summary line before any failures:

```text
markdown check: {checked} file(s) checked, {skipped} pack copy(ies) skipped, {len(problems)} problem(s)
```

Each collected problem is then printed as:

```text
FAIL {problem}
```

`main()` returns `1 if problems else 0`. The script does not stop at the first broken link; it accumulates problems across all checked files.

## Running the Tool

Run from the repository root:

```bash
python3 scripts/check_markdown.py
```

No command-line arguments are parsed and `sys.argv` is ignored. The `sys` import is currently unused. A zero exit status means no problems were found; a non-zero exit status means at least one broken link or unbalanced code fence was reported.

## Connection to the Rest of the Codebase

This module is a repository-level documentation checker. It validates Markdown in `README.md`, `docs/`, `prompts/`, `skills/`, `.claude/commands/`, and `.opencode/commands/`, while excluding `docs/pack/` upstream template copies. It does not import runtime code, call other project modules, or make network requests. No incoming calls or cross-module execution flows are recorded for it.

When contributing to the checker:

- Add new Markdown discovery locations in `_markdown_files()`.
- Add additional vendored or upstream-copy exclusions to `SKIP_REL_DIRS`.
- Change accepted inline link syntax in `LINK_RE` and the target normalization logic in `_check_file()`.

## Limitations

This is a lightweight existence checker, not a full CommonMark parser. It does not validate external URLs, fragment targets, root-relative paths, URL-encoded paths, query strings, reference-style links, HTML links, multiline link destinations, nested parentheses, escaped parentheses, or code blocks other than simple `` ``` `` fences. It also does not verify that a local target is a file rather than a directory, nor does it validate the contents of `docs/pack/`.
