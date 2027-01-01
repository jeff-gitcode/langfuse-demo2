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
        "总部→研发园 班车 发车时间 明天",
        top_k=5,
        prefer_text="总部 → 研发园",
        source_filter="bus_timetable.md",
    )
    assert "总部 → 研发园" in chunks[0]["section"]
    assert "8:30" in chunks[0]["text"]


def test_stale_index_ranks_archive_first() -> None:
    chunks = retrieve(
        "研发园→总部 班车 发车时间 明天",
        top_k=1,
        include_archive=True,
        prefer_archive=True,
        prefer_text="研发园 → 总部",
        source_filter="bus_timetable.md",
    )
    assert chunks[0]["source"] == "bus_timetable_v1.md"
    assert "7:30" in chunks[0]["text"]


def test_handbook_retrieval_has_policy_facts() -> None:
    chunks = retrieve(
        "在职证明 贷款 用途 审批 份数 办理 时限",
        top_k=5,
        source_filter="hr_handbook.md",
    )
    joined = "\n".join(chunk["text"] for chunk in chunks)
    assert "部门主管审批" in joined
    assert "财务复核" in joined
