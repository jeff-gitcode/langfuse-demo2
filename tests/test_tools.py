"""Tests for deterministic knowledge retrieval."""

from __future__ import annotations

from flywheel.tools import load_chunks, retrieve


def test_archive_excluded_from_latest_index() -> None:
    sources = {chunk["source"] for chunk in load_chunks(include_archive=False)}
    assert "bus_timetable.md" in sources
    assert "bus_timetable_v1.md" not in sources


def test_archive_included_when_requested() -> None:
    sources = {chunk["source"] for chunk in load_chunks(include_archive=True)}
    assert "bus_timetable_v1.md" in sources


def test_retrieve_prefers_direction() -> None:
    chunks = retrieve(
        "Headquarters→R&D Park shuttle departure times tomorrow",
        top_k=5,
        prefer_text="Headquarters → R&D Park",
        source_filter="bus_timetable.md",
    )
    assert "Headquarters → R&D Park" in chunks[0]["section"]
    assert "8:30" in chunks[0]["text"]


def test_stale_index_ranks_archive_first() -> None:
    chunks = retrieve(
        "R&D Park→Headquarters shuttle departure times tomorrow",
        top_k=1,
        include_archive=True,
        prefer_archive=True,
        prefer_text="R&D Park → Headquarters",
        source_filter="bus_timetable.md",
    )
    assert chunks[0]["source"] == "bus_timetable_v1.md"
    assert "7:30" in chunks[0]["text"]


def test_handbook_retrieval_has_policy_facts() -> None:
    chunks = retrieve(
        "employment certificate loan purpose approval copies processing time",
        top_k=5,
        source_filter="hr_handbook.md",
    )
    joined = "\n".join(chunk["text"] for chunk in chunks)
    assert "department manager approval" in joined
    assert "finance review" in joined
