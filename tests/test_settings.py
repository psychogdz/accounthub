"""Settings: defaults, persistence, URL normalization, corruption fallback."""

from accounthub.core.settings import (
    AppSettings,
    load_settings,
    normalize_url,
    save_settings,
)


def test_defaults_when_missing(tmp_path):
    settings = load_settings(tmp_path)
    assert settings.start_url == "https://www.google.com"
    assert settings.theme == "dark"


def test_roundtrip(tmp_path):
    settings = AppSettings(start_url="https://portal.example/login")
    save_settings(tmp_path, settings)
    loaded = load_settings(tmp_path)
    assert loaded.start_url == "https://portal.example/login"


def test_corrupt_settings_falls_back(tmp_path):
    (tmp_path / "settings.json").write_text("]]bad[[", encoding="utf-8")
    settings = load_settings(tmp_path)
    assert settings.start_url == "https://www.google.com"


def test_normalize_url():
    assert normalize_url("example.com") == "https://example.com"
    assert normalize_url("  https://a.example/x  ") == "https://a.example/x"
    assert normalize_url("http://localhost:8000") == "http://localhost:8000"
    assert normalize_url("") is None
    assert normalize_url("   ") is None
    assert normalize_url("ftp://example.com") is None
    assert normalize_url("javascript:alert(1)") is None
