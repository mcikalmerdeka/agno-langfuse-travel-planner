from travelplanner.config import get_secret, tracing_disabled


def test_get_secret_prefers_environment(monkeypatch):
    monkeypatch.setenv("TRAVELPLANNER_TEST_SECRET", "from-env")
    assert get_secret("TRAVELPLANNER_TEST_SECRET") == "from-env"


def test_get_secret_returns_none_when_missing(monkeypatch):
    monkeypatch.delenv("TRAVELPLANNER_TEST_SECRET", raising=False)
    assert get_secret("TRAVELPLANNER_TEST_SECRET") is None


def test_tracing_disabled_reads_env(monkeypatch):
    monkeypatch.setenv("TRAVELPLANNER_DISABLE_TRACING", "1")
    assert tracing_disabled() is True
    monkeypatch.setenv("TRAVELPLANNER_DISABLE_TRACING", "0")
    assert tracing_disabled() is False
