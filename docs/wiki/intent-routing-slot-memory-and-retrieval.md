# Intent Routing, Slot Memory, and Retrieval

## Scope and purpose

This module group implements the deterministic language-processing layer for the HR admin assistant’s two main workflows: **开证明** (proof requests) and **查班车** (shuttle bus lookup). It converts user text into an intent, extracts and persists slots across turns, and retrieves relevant markdown knowledge chunks.

All behavior is rule-based and flag-driven. There are no classes or model calls in these modules; behavior is exposed through module-level constants and functions.

| File | Responsibility |
| --- | --- |
| `src/flywheel/router.py` | Classifies an utterance as `bus`, `proof`, or `unknown`. |
| `src/flywheel/slots.py` | Extracts workflow-specific slots and merges them into slot state. |
| `src/flywheel/tools.py` | Loads markdown knowledge chunks, ranks them by token overlap, and formats them for downstream use. |

The baseline/fixed behavior is controlled by flags such as `fix_router`, `fix_slots`, `use_alias`, `include_archive`, and `prefer_archive`.

## Architecture and execution flow

```mermaid
flowchart LR
    main["cli.main"] --> run["app.run_target"]
    run --> classify["router.classify"]
    run --> extract["slots.extract_slots"]
    run --> merge["slots.merge_slots"]
    run --> retrieve["tools.retrieve"]
    run --> format["tools.format_chunks"]
    retrieve --> load["tools.load_chunks"]
    load --> chunks["tools._chunks_from"]
    load --> settings["config.get_settings"]
```

`app.run_target` is the integration point. It calls `classify`, `extract_slots`, `merge_slots`, `retrieve`, and `format_chunks`; `router.py`, `slots.py`, and `tools.py` do not call one another directly.

Key execution paths from the call graph:

- **Main → Classify**: `cli.main` → `app.run_target` → `router.classify`.
- **Retrieve → _chunks_from**: `tools.retrieve` → `tools.load_chunks` → `tools._chunks_from`.
- **Retrieve → _flag**: `tools.retrieve` → `tools.load_chunks` → `config.get_settings` → `config._flag`.

`tools.retrieve` also calls `tools._terms` for query and chunk tokenization. `tools.load_chunks` uses `settings.knowledge_dir` and `settings.archive_dir` from `config.get_settings`.

## Intent routing (`src/flywheel/router.py`)

`classify(query: str, *, fix_router: bool) -> dict[str, object]` strips the query and applies ordered keyword/regex rules. The returned dictionary has the shape:

```python
{
    "intent": "bus" | "proof" | "unknown",
    "confidence": float,
    "matched_rule": str,
}
```

`confidence` is a fixed literal attached to each rule, not a calibrated probability.

### Rule order

| Order | Condition | Result | `matched_rule` |
| --- | --- | --- | --- |
| 1 | `fix_router=True` and `_BUS_PATTERN.search(text)` | `bus`, `0.9` | `few_shot_location_time_rule` |
| 2 | Any `BUS_STRONG` word in `text` | `bus`, `0.95` | `bus_keyword` |
| 3 | Any `PROOF_WORDS` word in `text` | `proof`, `0.9` | `proof_keyword` |
| 4 | `fix_router=False` and any `FALLBACK_PROOF_HINTS` word in `text` | `proof`, `0.55` | `baseline_vague_fallback` |
| 5 | No match | `unknown`, `0.2` | `no_match` |

### Baseline bug and fixed rule

The baseline router has a vague fallback:

```python
FALLBACK_PROOF_HINTS = ("总部", "研发园", "开会", "几点", "有车", "时间")
```

When `fix_router=False`, a query such as `"我明天去总部开会，几点有车"` contains no `BUS_STRONG` keyword and no `PROOF_WORDS` keyword, so the fallback incorrectly routes it to `proof` with `matched_rule="baseline_vague_fallback"`.

When `fix_router=True`, `_BUS_PATTERN` is checked first. It recognizes location-plus-time/car patterns such as:

- `"去总部 ... 几点有车"`
- `"到研发园 ... 发车时间"`
- `"总部 ... 去研发园 ... 几点"`

This returns `bus` with `matched_rule="few_shot_location_time_rule"`.

### Router constants

- `BUS_STRONG = ("班车", "通勤车", "时刻表", "发车")`
- `PROOF_WORDS = ("证明", "在职", "收入", "签证", "贷款", "租房", "背调", "落户", "担保")`
- `FALLBACK_PROOF_HINTS = ("总部", "研发园", "开会", "几点", "有车", "时间")`
- `LOCATION_WORDS = ("总部", "研发园")` and `TIME_OR_CAR = ("几点", "有车", "车", "发车", "时间", "怎么去", "来得及")` are declared in the module, but `classify` currently uses `_BUS_PATTERN` and `FALLBACK_PROOF_HINTS` directly rather than these tuples.

Rule precedence matters: with `fix_router=True`, `_BUS_PATTERN` runs before `BUS_STRONG`, so a query matching both receives `few_shot_location_time_rule` rather than `bus_keyword`.

## Slot extraction and memory (`src/flywheel/slots.py`)

`extract_slots(intent: str, query: str, *, fix_slots: bool) -> dict[str, object]` strips the query and dispatches by intent. It calls intent-specific helpers and returns only the slots relevant to that intent.

### Proof slots

When `intent == "proof"`, `extract_slots` returns:

```python
{
    "proof_type": _extract_type(text),
    "purpose": _extract_purpose(text, fix_slots=fix_slots),
    "copies": _extract_copies(text),
    "is_question": any(token in text for token in ("吗", "能否", "能不能", "是否", "可以吗")),
}
```

| Slot | Helper | Behavior |
| --- | --- | --- |
| `proof_type` | `_extract_type` | Returns `"收入证明"` if `"收入"` appears, otherwise `"在职证明"` if `"在职"` appears. `"收入"` has precedence. |
| `purpose` | `_extract_purpose` | First matches `用途(?:是\|为\|[:：])\s*([\u4e00-\u9fff]{2,6})`. If `fix_slots=True`, also scans for `PURPOSE_WORDS`. |
| `copies` | `_extract_copies` | Matches Arabic digits plus `份`, e.g. `2份`, or Chinese numerals from `_CN_NUMBERS`, e.g. `两份`, `三份`. |
| `is_question` | inline check | `True` if any of `"吗"`, `"能否"`, `"能不能"`, `"是否"`, `"可以吗"` appears. |

`PURPOSE_WORDS = ("签证", "贷款", "租房", "入职", "背调", "落户", "担保")`. The explicit `用途...` pattern works in both baseline and fixed modes; the `PURPOSE_WORDS` fallback only runs when `fix_slots=True`.

### Bus slots

When `intent == "bus"`, `extract_slots` returns:

```python
{
    "direction": _extract_direction(text),
    "date": _extract_date(text),
}
```

| Slot | Helper | Behavior |
| --- | --- | --- |
| `direction` | `_extract_direction` | If both `"总部"` and `"研发园"` appear, direction follows first occurrence order: `"总部→研发园"` or `"研发园→总部"`. If only `"总部"` appears, tokens `"回研发园"`, `"总部回"`, or `"从总部"` imply `"总部→研发园"`; otherwise `"研发园→总部"`. If only `"研发园"` appears, returns `"研发园→总部"`. |
| `date` | `_extract_date` | Checks `"明天"`, `"今天"`, `"后天"` in that fixed order, then matches `\d{1,2}月\d{1,2}日`, `\d{4}-\d{2}-\d{2}`, `下周[一二三四五六日天]`, or `本周[一二三四五六日天]`. |

For any other intent, `extract_slots` returns `{}`.

### Slot state merging

`merge_slots(previous: dict[str, object], extracted: dict[str, object], *, fix_slots: bool) -> dict[str, object]` combines extracted slots with prior session state.

#### Baseline: `fix_slots=False`

The baseline intentionally drops `purpose`:

```python
kept = {k: v for k, v in previous.items() if k != "purpose"}
merged = {**kept, **{k: v for k, v in extracted.items() if v is not None and k != "purpose"}}
merged.pop("purpose", None)
```

This reproduces the bug where the assistant keeps asking `"请问用途是什么？"` even after the employee answers. Other non-`None` extracted slots are persisted, and no cross-intent reset is performed.

#### Fixed: `fix_slots=True`

The fixed variant copies `previous` and writes extracted values back into slot state:

- A value is written when `value is not None and value is not False`.
- If the key is missing from `merged`, `None` or `False` is still initialized.
- Existing values are not overwritten by `None` or `False`.

It also resets slots belonging to the other flow:

- If `extracted.get("direction") is not None`, proof slots are removed: `proof_type`, `purpose`, `copies`, `is_question`.
- If `extracted.get("proof_type") is not None` or `extracted.get("purpose") is not None`, bus slots are removed: `direction`, `date`.

Note that the reset triggers are specific: a bus `date` without `direction`, or a proof `copies`/`is_question` without `proof_type`/`purpose`, does not by itself trigger the cross-flow reset.

## Knowledge retrieval (`src/flywheel/tools.py`)

`tools.py` implements deterministic retrieval over synthetic HR/commute markdown documents. It loads markdown sections as chunks, tokenizes text, ranks chunks by token overlap, and formats selected chunks.

### Chunk loading

`load_chunks(*, include_archive: bool = False) -> list[dict[str, Any]]` calls `config.get_settings()` and reads:

- `settings.knowledge_dir.glob("*.md")`, sorted by path.
- `settings.archive_dir.glob("*.md")`, sorted by path, only when `include_archive=True` and `settings.archive_dir.exists()`.

For each path, `load_chunks` calls `_chunks_from(path)`.

`_chunks_from(path: Path)` reads UTF-8 text and splits it into chunks by `## ` headings:

- The first line becomes the document title via `text.splitlines()[0].lstrip("# ").strip()`, or `path.stem` if the file is empty.
- Lines before the first `## ` section are accumulated under that title.
- Each `## ` heading starts a new section.
- Empty section bodies are skipped.

Each chunk has the shape:

```python
{
    "source": path.name,
    "section": section_heading,
    "text": section_body,
    "archive": path.parent.name == "archive",
}
```

### Tokenization and aliases

`_terms(query: str, *, use_alias: bool) -> set[str]` builds a token set from query or chunk text.

When `use_alias=True`, it expands the text using `ALIASES`:

```python
ALIASES = {
    "总部班车": "通勤车",
    "通勤车": "总部班车",
    "班车": "通勤车",
}
```

Tokenization uses `re.findall(r"[A-Za-z0-9:]+|[\u4e00-\u9fff]+", piece)`:

- Chinese runs of length `<= 2` are kept whole.
- Chinese runs longer than 2 characters are converted into overlapping bigrams.
- Alphanumeric tokens, including `:`, are lowercased.
- Final tokens are filtered against `STOPWORDS`.

`STOPWORDS = {"的", "了", "吗", "呢", "啊", "我", "要", "个", "请", "问", "一下", "怎么", "几点", "什么", "多少"}`.

### Ranking

`retrieve(...)` loads chunks, optionally filters by source, computes query/chunk token overlap, and returns the top `top_k` chunks with an added `score` field.

Signature:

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

Scoring behavior:

1. Base score is `float(len(query_terms & chunk_terms))`.
2. If `source_filter` is provided, chunks are filtered by `c["source"].startswith(Path(source_filter).stem)` before scoring.
3. If `chunk["archive"]` and `prefer_archive=True`, add `100.0`. This reproduces the baseline stale-index behavior of preferring archived chunks. It only matters when `include_archive=True`.
4. If `prefer_text` is provided and appears in `chunk["section"]`, add `50.0`. This boosts sections by heading text, not body text.
5. Results are sorted by `(score, source, section)` with `reverse=True`, then sliced to `top_k`.

Returned chunks preserve `source`, `section`, `text`, and `archive`, plus `score`.

### Formatting

`format_chunks(chunks: list[dict[str, Any]]) -> tuple[str, ...]` converts retrieved chunks into strings:

```python
f"[{c['source']}#{c['section']}] {c['text']}"
```

This is the formatted representation called by `app.run_target` after retrieval.

## Baseline vs fixed behavior

| Area | Baseline | Fixed |
| --- | --- | --- |
| Routing | `fix_router=False` allows `FALLBACK_PROOF_HINTS` to misroute location/time bus questions to `proof`. | `fix_router=True` enables `_BUS_PATTERN` before keyword rules, catching location/time bus queries without `"班车"`. |
| Slot extraction | `fix_slots=False` only extracts explicit `用途...` purpose. | `fix_slots=True` also extracts purpose from `PURPOSE_WORDS`. |
| Slot memory | `fix_slots=False` drops `purpose` from both previous and extracted slots. | `fix_slots=True` persists provided slots and resets cross-flow slots when new intent-specific slots appear. |
| Retrieval | `prefer_archive=True` boosts archive chunks by `100.0`, modeling a stale index. | Avoid `prefer_archive` for current docs; `use_alias=True` expands bus terminology and `include_archive=False` excludes archive docs by default. |

## Contributor notes

- When changing routing, preserve the precedence between `_BUS_PATTERN`, `BUS_STRONG`, `PROOF_WORDS`, and the baseline fallback. The fixed router depends on `_BUS_PATTERN` running before `BUS_STRONG`.
- When adding proof purposes, update `PURPOSE_WORDS` in `slots.py`; when adding proof keywords that should affect intent classification, update `PROOF_WORDS` in `router.py`.
- When changing slot persistence, verify both `fix_slots=False` and `fix_slots=True` paths. The baseline bug is intentional and lives in `merge_slots`.
- Retrieval depends on markdown structure: `## ` headings define chunk boundaries, and the first line defines the document title. Archive detection is based on `path.parent.name == "archive"`.
- Retrieval scoring is intentionally simple token overlap. Changes to `ALIASES`, `STOPWORDS`, `_terms`, or the `100.0`/`50.0` boosts will affect both baseline and fixed retrieval behavior depending on the flags passed by `app.run_target`.
