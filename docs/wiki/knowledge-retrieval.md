# Knowledge Retrieval

Source: `src/flywheel/tools.py`

The Knowledge Retrieval module provides deterministic, lexical retrieval over synthetic HR/commute Markdown documents. It loads Markdown sections as chunks, tokenizes queries and chunk text, ranks chunks by token overlap, and formats selected chunks for downstream use.

This is not semantic search or embedding-based retrieval. Ranking is based on set overlap between query tokens and chunk tokens, with optional deterministic boosts for archive or section preferences.

## Architecture and Call Flow

```mermaid
flowchart TD
    run_target["run_target<br/>src/flywheel/app.py"] --> retrieve["retrieve"]
    run_target --> format_chunks["format_chunks"]
    retrieve --> load_chunks["load_chunks"]
    retrieve --> _terms["_terms"]
    load_chunks --> get_settings["get_settings<br/>src/flywheel/config.py"]
    load_chunks --> _chunks_from["_chunks_from"]
    get_settings --> _flag["_flag"]
```

`run_target` in `src/flywheel/app.py` calls `retrieve` to obtain ranked chunks and `format_chunks` to render them. `retrieve` loads chunks through `load_chunks`, which resolves configured directories via `get_settings()` and parses Markdown files with `_chunks_from`. The call graph shows that `get_settings` can reach `_flag` in `src/flywheel/config.py`; `tools.py` does not call `_flag` directly.

## Chunk Data Model

`load_chunks` returns `list[dict[str, Any]]`. Each chunk has:

| Field | Type | Meaning |
| --- | --- | --- |
| `source` | `str` | `path.name`, the Markdown filename |
| `section` | `str` | Document title or current `## ` heading |
| `text` | `str` | Section body, joined with newlines and stripped |
| `archive` | `bool` | `path.parent.name == "archive"` |

`retrieve` returns the same chunk dictionaries with an additional `score: float` field. `load_chunks` does not add `score`.

`format_chunks` expects chunk dictionaries containing `source`, `section`, and `text`.

## Loading and Chunking

### `_chunks_from(path: Path) -> list[dict[str, Any]]`

`_chunks_from` reads one UTF-8 Markdown file and splits it into section chunks.

Behavior:

- The first line becomes the initial section title after `lstrip("# ").strip()`. If the file is empty, the title falls back to `path.stem`.
- Lines are scanned after the first line.
- A line starting with `"## "` starts a new section. The heading is `line[3:].strip()`.
- Other Markdown headings, such as `#`, `###`, or deeper headings, remain part of the current section body.
- Body lines are joined with `"\n"` and stripped.
- Empty sections are skipped.
- `archive` is set from the parent directory name: `path.parent.name == "archive"`.

Because chunking only splits on level-2 headings, Markdown structure should use `## ` headings when section-level retrieval granularity matters.

### `load_chunks(*, include_archive: bool = False) -> list[dict[str, Any]]`

`load_chunks` calls `get_settings()` from `src/flywheel/config.py` and reads Markdown files from:

- `settings.knowledge_dir.glob("*.md")`, sorted
- `settings.archive_dir.glob("*.md")`, sorted, only when `include_archive=True` and `settings.archive_dir.exists()`

Archive files are appended after knowledge files. Each file is passed to `_chunks_from`, and all resulting chunks are concatenated into one list.

There is no caching: every `load_chunks` call reads the configured Markdown files from disk.

## Tokenization and Aliases

### `_terms(query: str, *, use_alias: bool) -> set[str]`

`_terms` converts a query or chunk body into a set of tokens. It is used for both the user query and each chunk's `section + " " + text`.

Tokenization steps:

1. Start with `expanded = [text]`.
2. If `use_alias=True`, apply simple substring replacement for each alias in `ALIASES` that appears in the original text:

   ```python
   expanded.append(text.replace(alias, canonical))
   ```

   Alias expansion is not word-boundary aware. Overlapping aliases can produce multiple expanded variants.

3. Extract tokens with:

   ```python
   re.findall(r"[A-Za-z0-9:]+|[\u4e00-\u9fff]+", piece)
   ```

4. For Chinese-only runs matching `[\u4e00-\u9fff]+`:
   - Length `<= 2`: keep the whole token.
   - Length `> 2`: generate overlapping 2-character bigrams with `word[i : i + 2]`.

5. For non-Chinese tokens:
   - Lowercase with `word.lower()`.
   - Skip tokens listed in `STOPWORDS` before adding.

6. Final filter removes any token in `STOPWORDS`.

### `ALIASES`

```python
ALIASES = {
    "总部班车": "通勤车",
    "通勤车": "总部班车",
    "班车": "通勤车",
}
```

These aliases normalize common HR/commute wording between `总部班车` and `通勤车`, and map `班车` to `通勤车`.

### `STOPWORDS`

```python
STOPWORDS = {
    "的", "了", "吗", "呢", "啊", "我", "要", "个", "请", "问",
    "一下", "怎么", "几点", "什么", "多少",
}
```

Stopwords are removed from the final token set. Because `_terms` is used for both queries and chunks, changing `STOPWORDS` affects both sides of scoring.

## Retrieval and Ranking

### `retrieve(...) -> list[dict[str, Any]]`

```python
def retrieve(
    query: str,
    *,
    top_k: int,
    use_alias: bool = True,
    include_archive: bool = False,
    prefer_archive: bool = False,
    prefer_text: str | None = None,
    source_filter: str | None = None,
) -> list[dict[str, Any]]:
```

`retrieve` loads chunks, optionally filters them, computes token-overlap scores, sorts them deterministically, and returns the top `top_k` chunks.

Parameters:

| Parameter | Default | Behavior |
| --- | --- | --- |
| `query` | required | Query string tokenized by `_terms` |
| `top_k` | required | Slice bound applied as `scored[:top_k]`; callers should pass a non-negative integer |
| `use_alias` | `True` | Enables `ALIASES` expansion in `_terms` |
| `include_archive` | `False` | Loads chunks from `settings.archive_dir` when true |
| `prefer_archive` | `False` | Adds `100.0` to chunks where `chunk["archive"]` is true |
| `prefer_text` | `None` | Adds `50.0` when the string appears in `chunk["section"]` |
| `source_filter` | `None` | Filters chunks by `Path(source_filter).stem` prefix |

Scoring:

```python
query_terms = _terms(query, use_alias=use_alias)
chunk_terms = _terms(chunk["section"] + " " + chunk["text"], use_alias=use_alias)
overlap = len(query_terms & chunk_terms)
score = float(overlap)
```

Optional boosts:

```python
if chunk["archive"] and prefer_archive:
    score += 100.0
if prefer_text and prefer_text in chunk["section"]:
    score += 50.0
```

Important ranking details:

- Scores are not normalized by chunk length. Longer chunks can score higher because they may contain more distinct overlapping tokens.
- `prefer_archive` implements the baseline stale-index behavior described in the `retrieve` docstring. It only has an effect when archive chunks are loaded via `include_archive=True`.
- `prefer_text` checks `chunk["section"]` only, not `chunk["text"]`, and uses Python substring matching.
- `source_filter` is applied after `load_chunks` and before scoring. It uses only `Path(source_filter).stem` and matches with `chunk["source"].startswith(stem)`, so it is a prefix match on filenames, not exact equality.
- Sorting uses:

  ```python
  scored.sort(
      key=lambda item: (item["score"], item["source"], item["section"]),
      reverse=True,
  )
  ```

  Higher scores come first. Ties are broken by descending `source`, then descending `section`.

## Formatting

### `format_chunks(chunks: list[dict[str, Any]]) -> tuple[str, ...]`

`format_chunks` converts ranked chunks into display strings:

```python
f"[{c['source']}#{c['section']}] {c['text']}"
```

It returns a `tuple[str, ...]`, preserving the order of the input chunks. `run_target` in `src/flywheel/app.py` calls `format_chunks` after retrieval.

## Integration Notes

- `src/flywheel/app.py` is the primary caller: `run_target` calls `retrieve` and `format_chunks`.
- `src/flywheel/config.py` supplies settings through `get_settings()`, specifically `knowledge_dir` and `archive_dir`.
- The module reads Markdown files directly and does not depend on a vector database, embedding model, or network service.
- Because `source` is only `path.name`, knowledge and archive files with the same filename are distinguished by the `archive` flag rather than by `source`.

## Contributor Guidance

- Keep retrieval deterministic. Path globs are sorted, and the sort key includes `score`, `source`, and `section`.
- Changes to `_terms`, `ALIASES`, or `STOPWORDS` affect both query and chunk tokenization.
- `prefer_archive=True` adds a large boost and can dominate ordinary token-overlap scores; use it intentionally for stale-index or archive-biased behavior.
- `source_filter` is prefix-based on the filename stem. If exact file selection is needed, callers should filter the returned chunks explicitly.
- Since `load_chunks` reads from disk on every call, tests and callers should control `settings.knowledge_dir` and `settings.archive_dir` through the settings returned by `get_settings()`.
