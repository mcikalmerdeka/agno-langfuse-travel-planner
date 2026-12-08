import pytest


@pytest.fixture(autouse=True)
def offline_env(monkeypatch):
    monkeypatch.setenv("TRAVELPLANNER_DISABLE_TRACING", "1")
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("TAVILY_API_KEY", "test-tavily-key")
