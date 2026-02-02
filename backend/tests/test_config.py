"""Tests for application configuration (Settings)."""

from rpbot.config import Settings


def test_default_llm_settings():
    """Settings should have sensible LLM defaults."""
    settings = Settings()
    assert settings.llm_base_url == "http://localhost:1234"
    assert settings.llm_model == "default"
    assert settings.llm_timeout == 120.0
    assert settings.llm_max_tokens == 2048


def test_llm_settings_from_env(monkeypatch):
    """LLM settings should be overridable via RPBOT_ env vars."""
    monkeypatch.setenv("RPBOT_LLM_BASE_URL", "http://localhost:9999")
    monkeypatch.setenv("RPBOT_LLM_MODEL", "my-model")
    monkeypatch.setenv("RPBOT_LLM_TIMEOUT", "30.0")
    monkeypatch.setenv("RPBOT_LLM_MAX_TOKENS", "4096")

    settings = Settings()
    assert settings.llm_base_url == "http://localhost:9999"
    assert settings.llm_model == "my-model"
    assert settings.llm_timeout == 30.0
    assert settings.llm_max_tokens == 4096
