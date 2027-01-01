"""Deterministic knowledge retrieval over synthetic HR/commute markdown docs."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .config import get_settings

ALIASES = {"总部班车": "通勤车", "通勤车": "总部班车", "班车": "通勤车"}
STOPWORDS = {"的", "了", "吗", "呢", "啊", "我", "要", "个", "请", "问", "一下", "怎么", "几点", "什么", "多少"}


def _chunks_from(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    title = text.splitlines()[0].lstrip("# ").strip() if text else path.stem
    sections: list[dict[str, Any]] = []
    current_head = title
    buffer: list[str] = []
    for line in text.splitlines()[1:]:
        if line.startswith("## "):
            if buffer:
                sections.append({"section": current_head, "text": "\n".join(buffer).strip()})
            current_head = line[3:].strip()
            buffer = []
        else:
            buffer.append(line)
    if buffer:
        sections.append({"section": current_head, "text": "\n".join(buffer).strip()})
    chunks = []
    for section in sections:
        if not section["text"]:
            continue
        chunks.append(
            {
                "source": path.name,
                "section": section["section"],
                "text": section["text"],
                "archive": path.parent.name == "archive",
            }
        )
    return chunks


def load_chunks(*, include_archive: bool = False) -> list[dict[str, Any]]:
    settings = get_settings()
    paths = sorted(settings.knowledge_dir.glob("*.md"))
    if include_archive and settings.archive_dir.exists():
        paths += sorted(settings.archive_dir.glob("*.md"))
    chunks: list[dict[str, Any]] = []
    for path in paths:
        chunks.extend(_chunks_from(path))
    return chunks


def _terms(query: str, *, use_alias: bool) -> set[str]:
    text = query
    expanded = [text]
    if use_alias:
        for alias, canonical in ALIASES.items():
            if alias in text:
                expanded.append(text.replace(alias, canonical))
    tokens: set[str] = set()
    for piece in expanded:
        for word in re.findall(r"[A-Za-z0-9:]+|[\u4e00-\u9fff]+", piece):
            if re.fullmatch(r"[\u4e00-\u9fff]+", word):
                if len(word) <= 2:
                    tokens.add(word)
                else:
                    tokens.update(word[i : i + 2] for i in range(len(word) - 1))
            elif word not in STOPWORDS:
                tokens.add(word.lower())
    return {token for token in tokens if token not in STOPWORDS}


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
    """Rank chunks by token overlap. Baseline (stale index) prefers archive chunks."""
    chunks = load_chunks(include_archive=include_archive)
    if source_filter:
        stem = Path(source_filter).stem
        chunks = [c for c in chunks if c["source"].startswith(stem)]
    query_terms = _terms(query, use_alias=use_alias)
    scored: list[dict[str, Any]] = []
    for chunk in chunks:
        chunk_terms = _terms(chunk["section"] + " " + chunk["text"], use_alias=use_alias)
        overlap = len(query_terms & chunk_terms)
        score = float(overlap)
        if chunk["archive"] and prefer_archive:
            score += 100.0
        if prefer_text and prefer_text in chunk["section"]:
            score += 50.0
        scored.append({**chunk, "score": score})
    scored.sort(key=lambda item: (item["score"], item["source"], item["section"]), reverse=True)
    return scored[:top_k]


def format_chunks(chunks: list[dict[str, Any]]) -> tuple[str, ...]:
    return tuple(f"[{c['source']}#{c['section']}] {c['text']}" for c in chunks)
