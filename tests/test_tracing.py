from travelplanner import tracing


def test_init_tracing_disabled(monkeypatch):
    monkeypatch.setenv("TRAVELPLANNER_DISABLE_TRACING", "1")
    assert tracing.init_tracing() is None


def test_init_tracing_without_keys(monkeypatch):
    monkeypatch.delenv("TRAVELPLANNER_DISABLE_TRACING", raising=False)
    monkeypatch.setattr(tracing, "has_langfuse_keys", lambda: False)
    assert tracing.init_tracing() is None


def test_init_tracing_returns_none_on_auth_failure(monkeypatch):
    monkeypatch.delenv("TRAVELPLANNER_DISABLE_TRACING", raising=False)
    monkeypatch.setattr(tracing, "has_langfuse_keys", lambda: True)
    client = type("Client", (), {"auth_check": lambda self: False})()
    monkeypatch.setattr(tracing, "_build_client", lambda: client)
    assert tracing.init_tracing() is None


def test_init_tracing_instruments_agno(monkeypatch):
    monkeypatch.delenv("TRAVELPLANNER_DISABLE_TRACING", raising=False)
    monkeypatch.setattr(tracing, "has_langfuse_keys", lambda: True)
    client = type("Client", (), {"auth_check": lambda self: True})()
    monkeypatch.setattr(tracing, "_build_client", lambda: client)
    calls = []

    class FakeInstrumentor:
        def instrument(self):
            calls.append(True)

    monkeypatch.setattr(tracing, "AgnoInstrumentor", FakeInstrumentor)
    assert tracing.init_tracing() is client
    assert calls == [True]


def test_init_tracing_loads_environment(monkeypatch):
    monkeypatch.delenv("TRAVELPLANNER_DISABLE_TRACING", raising=False)
    calls = []
    monkeypatch.setattr(tracing, "has_langfuse_keys", lambda: False)
    monkeypatch.setattr(tracing, "load_environment", lambda: calls.append(True))
    assert tracing.init_tracing() is None
    assert calls == [True]


def test_build_client_passes_secret_credentials(monkeypatch):
    secrets = {
        "LANGFUSE_PUBLIC_KEY": "pk-test",
        "LANGFUSE_SECRET_KEY": "sk-test",
        "LANGFUSE_BASE_URL": "https://langfuse.example",
    }
    captured = {}

    class FakeLangfuse:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(tracing, "get_secret", lambda name: secrets.get(name))
    monkeypatch.setattr(tracing, "Langfuse", FakeLangfuse)
    tracing._build_client()
    assert captured == {
        "public_key": "pk-test",
        "secret_key": "sk-test",
        "base_url": "https://langfuse.example",
    }
