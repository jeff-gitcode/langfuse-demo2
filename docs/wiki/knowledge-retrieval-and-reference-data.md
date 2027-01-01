# Knowledge Retrieval and Reference Data

Module: `src/flywheel/tools.py`

This module provides deterministic, lexical retrieval over synthetic HR and commute Markdown documents. It loads Markdown files from configured knowledge directories, splits them into section-level chunks, ranks chunks by token overlap with a query, and formats selected chunks for downstream use.

It is not a semantic search engine: there are no embeddings, vector indexes, language models, stemming, or date-aware filtering. Given the same files, settings, and arguments, `retrieve` produces the same ordered results.

## Purpose in the codebase

`run_target` in `src/flywheel/app.py` calls `retrieve` to select relevant reference chunks and `format_chunks` to turn those chunks into prompt-ready strings. `load_chunks` obtains directory locations from `get_settings` in `src/flywheel/config.py`; the observed execution flow also includes `get_settings` calling `_flag` in `src/flywheel/config.py`.

```mermaid
flowchart LR
    run_target["run_target<br/>src/flywheel/app.py"]
    retrieve["retrieve<br/>src/flywheel/tools.py"]
    format_chunks["format_chunks<br/>src/flywheel/tools.py"]
    load_chunks["load_chunks<br/>src/flywheel/tools.py"]
    terms["_terms<br/>src/flywheel/tools.py"]
    settings["get_settings<br/>src/flywheel/config.py"]
    flag["_flag<br/>src/flywheel/config.py"]
    chunks_from["_chunks_from<br/>src/flywheel/tools.py"]
    docs["Markdown corpus<br/>data/knowledge/*.md<br/>data/archive/*.md"]

    run_target --> retrieve
    run_target --> format_chunks
    retrieve --> load_chunks
    retrieve --> terms
    load_chunks --> settings
    settings --> flag
    load_chunks --> chunks_from
    chunks_from --> docs
```

## Reference corpus

The module reads Markdown files from two configured locations:

| Location | Loaded by default? | Role |
| --- | --- | --- |
| `settings.knowledge_dir` (`data/knowledge/*.md`) | Yes | Current synthetic POC reference data |
| `settings.archive_dir` (`data/archive/*.md`) | Only when `include_archive=True` | Obsolete or stale reference data |

Current files:

- `data/knowledge/bus_timetable.md`: synthetic POC shuttle timetable, v2 effective `2026-11-01`. Contains routes `R&D Park → Headquarters`, `Headquarters → R&D Park`, and boarding rules. It also states that the headquarters shuttle is the same as the commuter shuttle.
- `data/knowledge/hr_handbook.md`: synthetic POC HR certificate policy. Covers available certificate types, purpose and approval rules, processing times, copy defaults, and boundaries for when to ask for missing information instead of submitting an application.

Archived file:

- `data/archive/bus_timetable_v1.md`: synthetic POC shuttle timetable, v1 archived and obsolete. It is used to simulate a stale index where older timetable data can outrank current data when `prefer_archive=True`.

All corpus content is synthetic POC data and should not be treated as production HR or commute policy.

## Chunk format

`_chunks_from` converts each Markdown file into a list of dictionaries. `load_chunks` returns these dictionaries without a score; `retrieve` copies them and adds `score`.

| Field | Type | Meaning |
| --- | --- | --- |
| `source` | `str` | `path.name`, such as `bus_timetable.md` or `bus_timetable_v1.md` |
| `section` | `str` | Current heading for the chunk |
| `text` | `str` | Section body, stripped of leading/trailing whitespace |
| `archive` | `bool` | `True` when `path.parent.name == "archive"` |
| `score` | `float` | Added by `retrieve`; not present in `load_chunks` output |

## How Markdown is chunked

`_chunks_from(path: Path) -> list[dict[str, Any]]` performs simple heading-based chunking:

1. Reads the file with `path.read_text(encoding="utf-8")`.
2. Treats the first line as the document title using `text.splitlines()[0].lstrip("# ").strip()`, or `path.stem` if the file is empty.
3. Sets `current_head = title`.
4. Iterates over `text.splitlines()[1:]`.
5. Starts a new section only when a line begins with `"## "`.
6. Accumulates all other lines into `buffer`, including blank lines and `"### "` subheadings.
7. Skips sections whose stripped `text` is empty.
8. Emits chunks with `source`, `section`, `text`, and `archive`.

Because only `"## "` starts a new chunk, subsection headings such as `### 3.1 Available certificate types` remain inside the enclosing `## Chapter 3: Certificates` section.

## Loading chunks

```python
load_chunks(*, include_archive: bool = False) -> list[dict[str, Any]]
```

`load_chunks` calls `get_settings()` and loads `sorted(settings.knowledge_dir.glob("*.md"))`. When `include_archive=True` and `settings.archive_dir.exists()`, it appends `sorted(settings.archive_dir.glob("*.md"))`.

Each path is passed to `_chunks_from`, and the resulting chunk lists are concatenated in path order. Sorting the glob results keeps loading deterministic before retrieval scoring.

## Tokenization and aliases

`_terms(query: str, *, use_alias: bool) -> set[str]` converts text into a set of lowercase tokens.

Tokenization rules:

- Alias expansion happens before tokenization when `use_alias=True`.
- Tokens are extracted with `re.findall(r"[A-Za-z0-9:]+", piece.lower())`.
- Tokens in `STOPWORDS` are removed.
- Punctuation such as `→`, `&`, commas, and periods act as separators.
- Times such as `8:30` remain a single token because `:` is included in the token pattern.
- `R&D Park` tokenizes as `r`, `d`, and `park`, not as `r&d`.

`ALIASES` is a module-level mapping:

```python
ALIASES = {
    "headquarters shuttle": "commuter shuttle",
    "commuter shuttle": "headquarters shuttle",
    "shuttle": "commuter",
}
```

For each alias found in the input text, `_terms` appends a version of the text with that alias replaced by its canonical phrase, then tokenizes both the original and expanded strings. Alias replacement is applied independently to the original text and is case-sensitive before lowercasing; tokenization itself lowercases the result.

`STOPWORDS` removes common function and question words such as `the`, `a`, `an`, `is`, `are`, `to`, `from`, `for`, `of`, `at`, `in`, `on`, `what`, `when`, `please`, `can`, `could`, `this`, `that`, `and`, `or`, `do`, `does`, `there`, and `be`.

## Retrieval and scoring

```python
retrieve(
    query: str,
    *,
    top_k: int,
    use_alias: bool = True,
    include_archive: bool = False,
    prefer_archive: bool = False,
    prefer_text: str | None = None,
    source_filter: str | None = None,
) -> list[dict[str, Any]]
```

`retrieve` loads chunks with `load_chunks(include_archive=include_archive)`, optionally filters them, computes query terms with `_terms`, and scores each chunk by token overlap.

Scoring behavior:

```python
chunk_terms = _terms(chunk["section"] + " " + chunk["text"], use_alias=use_alias)
overlap = len(query_terms & chunk_terms)
score = float(overlap)

if chunk["archive"] and prefer_archive:
    score += 100.0

if prefer_text and prefer_text in chunk["section"]:
    score += 50.0
```

Results are sorted by `(score, source, section)` with `reverse=True`, then sliced with `scored[:top_k]`. Because sorting is reversed, ties favor lexicographically later `source` and `section` values.

Important behavioral details:

- `include_archive=True` is required for archive chunks to be considered at all. `prefer_archive=True` only adds a bonus to archive chunks that were already loaded.
- `prefer_archive=True` intentionally models a stale index: the `+100.0` archive bonus can outweigh both token overlap and the `+50.0` section preference.
- `prefer_text` is a case-sensitive substring match against `chunk["section"]` only, not `chunk["text"]`.
- `source_filter` is applied before scoring. It uses `Path(source_filter).stem` and keeps chunks where `c["source"].startswith(stem)`. For example, `source_filter="bus_timetable.md"` produces stem `bus_timetable`, which matches both `bus_timetable.md` and `bus_timetable_v1.md` when archive chunks are included.
- `top_k` is passed directly to list slicing; callers should pass a non-negative integer.
- Scores are not normalized by chunk length, and zero-overlap chunks can still be returned if `top_k` exceeds the number of positive matches.

## Formatting results

```python
format_chunks(chunks: list[dict[str, Any]]) -> tuple[str, ...]
```

`format_chunks` preserves the input order and returns a tuple of strings in the form:

```text
[source#section] text
```

For example, a chunk from `bus_timetable.md` with section `Route: Headquarters → R&D Park` is formatted with the prefix `[bus_timetable.md#Route: Headquarters → R&D Park]`.

## Test coverage

`tests/test_tools.py` documents the intended retrieval behavior:

- `test_archive_excluded_from_latest_index`: `load_chunks(include_archive=False)` includes `bus_timetable.md` and excludes `bus_timetable_v1.md`.
- `test_archive_included_when_requested`: `load_chunks(include_archive=True)` includes `bus_timetable_v1.md`.
- `test_retrieve_prefers_direction`: querying `"Headquarters→R&D Park shuttle departure times tomorrow"` with `prefer_text="Headquarters → R&D Park"` and `source_filter="bus_timetable.md"` ranks the current `Headquarters → R&D Park` section first, containing `8:30`.
- `test_stale_index_ranks_archive_first`: querying `"R&D Park→Headquarters shuttle departure times tomorrow"` with `include_archive=True`, `prefer_archive=True`, `prefer_text="R&D Park → Headquarters"`, and `source_filter="bus_timetable.md"` ranks `bus_timetable_v1.md` first, containing `7:30`. This verifies that the archive bonus can override current data.
- `test_handbook_retrieval_has_policy_facts`: querying `"employment certificate loan purpose approval copies processing time"` with `source_filter="hr_handbook.md"` returns chunks containing `department manager approval` and `finance review`.

## Contributor guidance

When adding or editing reference documents:

- Use a first-line Markdown title; `_chunks_from` treats it as the initial section heading for content before the first `## ` heading.
- Use `## ` headings to define retrievable sections. `### ` headings do not create separate chunks.
- Keep obsolete documents in `settings.archive_dir` so they are excluded unless `include_archive=True`.
- Choose file names carefully because `source_filter` matches by stem prefix, not exact filename.
- Do not enable `prefer_archive=True` for current-policy retrieval unless the goal is to simulate a stale index.
- Update `tests/test_tools.py` when changing scoring weights, alias behavior, chunking rules, or expected reference facts.
