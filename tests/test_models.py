import pytest
from agno.models.openai import OpenAIResponses

from travelplanner.models import MissingAPIKeyError, build_model


def test_build_model_uses_luna_and_effort(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    model = build_model("High")
    assert isinstance(model, OpenAIResponses)
    assert model.id == "gpt-6-luna"
    assert model.reasoning_effort == "high"
    assert model.max_output_tokens == 8192


def test_build_model_rejects_unknown_effort():
    with pytest.raises(ValueError, match="Unsupported effort"):
        build_model("Turbo")


def test_build_model_rejects_non_string_effort():
    with pytest.raises(ValueError, match="Unsupported effort"):
        build_model(None)


def test_build_model_requires_openai_key(monkeypatch):
    monkeypatch.setattr("travelplanner.models.get_secret", lambda name: None)
    with pytest.raises(MissingAPIKeyError, match="OPENAI_API_KEY"):
        build_model("Low")
