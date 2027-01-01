"""Tests for environment-driven settings and fix resolution."""

from __future__ import annotations

from pathlib import Path

from flywheel.config import clear_settings_cache, get_settings, resolve_fixes


def test_default_settings(monkeypatch) -> None:
    for name in ("DEMO_MODE", "RESULTS_DIR", "KNOWLEDGE_DIR", "AGENT_VARIANT", "RETRIEVAL_TOP_K"):
        monkeypatch.delenv(name, raising=False)
    clear_settings_cache()
    settings = get_settings()
    assert settings.mode == "deterministic"
    assert settings.thresholds == {"faithfulness": 4.0, "intent_accuracy": 4.0}
    assert settings.knowledge_dir.name == "knowledge"
    assert settings.variant == "fixed"
    assert settings.top_k == 5
    clear_settings_cache()


def test_environment_overrides(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("DEMO_MODE", "deterministic")
    monkeypatch.setenv("RESULTS_DIR", str(tmp_path / "out"))
    monkeypatch.setenv("KNOWLEDGE_DIR", str(tmp_path / "knowledge"))
    monkeypatch.setenv("AGENT_VARIANT", "baseline")
    monkeypatch.setenv("RETRIEVAL_TOP_K", "7")
    clear_settings_cache()
    settings = get_settings()
    assert settings.results_dir == Path(tmp_path / "out")
    assert settings.knowledge_dir == Path(tmp_path / "knowledge")
    assert settings.variant == "baseline"
    assert settings.top_k == 7
    clear_settings_cache()


def test_resolve_fixes_variants() -> None:
    clear_settings_cache()
    settings = get_settings()
    fixed = resolve_fixes(settings, variant="fixed")
    baseline = resolve_fixes(settings, variant="baseline")
    assert fixed.router and fixed.retrieval and fixed.slots and fixed.prompt
    assert not (baseline.router or baseline.retrieval or baseline.slots or baseline.prompt)


def test_fault_disables_matching_fix_only() -> None:
    clear_settings_cache()
    settings = get_settings()
    fixes = resolve_fixes(settings, variant="fixed", fault="retrieval_miss")
    assert fixes.router and fixes.slots and fixes.prompt
    assert not fixes.retrieval


def test_unsupported_variant_raises() -> None:
    clear_settings_cache()
    settings = get_settings()
    try:
        resolve_fixes(settings, variant="turbo")
    except ValueError as exc:
        assert "Unsupported variant" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected ValueError")
