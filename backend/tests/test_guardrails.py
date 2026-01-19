"""Tests for guardrails endpoints."""

import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def client():
    """Create FastAPI test client with assistant initialization mocked."""
    with patch("src.server.init_assistant"):
        from src.server import app
        with TestClient(app) as c:
            yield c


@pytest.fixture
def mock_guardrails_config():
    """Mock guardrails configuration object."""
    guardrails = MagicMock()
    guardrails.enabled = True
    guardrails.block_prompt_injection = True
    guardrails.detect_pii_input = True
    guardrails.block_toxic_input = True
    guardrails.check_hallucination = True
    guardrails.redact_pii_output = True
    guardrails.block_toxic_output = True
    guardrails.toxicity_threshold = 0.7
    guardrails.prompt_injection_threshold = 0.8

    config = MagicMock()
    config.guardrails = guardrails
    return config


@pytest.fixture
def override_assistant():
    """Override require_assistant dependency."""
    from src.dependencies import require_assistant
    from src.server import app

    mock_assistant = MagicMock()
    app.dependency_overrides[require_assistant] = lambda: mock_assistant

    yield mock_assistant

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# GET /guardrails
# ---------------------------------------------------------------------------

class TestGuardrailsStatusEndpoint:

    def test_get_guardrails_status_enabled(self, client, mock_guardrails_config):
        with patch("src.routes.guardrails.get_config") as mock_get_config:
            mock_get_config.return_value = mock_guardrails_config

            response = client.get("/guardrails")

        assert response.status_code == 200

        data = response.json()
        assert data["enabled"] is True

        assert data["input_guards"] == {
            "prompt_injection": True,
            "pii": True,
            "toxicity": True,
        }

        assert data["output_guards"] == {
            "hallucination": True,
            "pii_redaction": True,
            "toxicity": True,
        }

        assert data["thresholds"]["toxicity"] == 0.7
        assert data["thresholds"]["prompt_injection"] == 0.8

    def test_get_guardrails_status_disabled(self, client, mock_guardrails_config):
        mock_guardrails_config.guardrails.enabled = False

        with patch("src.routes.guardrails.get_config") as mock_get_config:
            mock_get_config.return_value = mock_guardrails_config

            response = client.get("/guardrails")

        assert response.status_code == 200
        assert response.json()["enabled"] is False


# ---------------------------------------------------------------------------
# POST /guardrails/test
# ---------------------------------------------------------------------------

class TestGuardrailsTestEndpoint:

    def test_input_guardrails(self, client, override_assistant):
        mock_result = MagicMock()
        mock_result.to_dict.return_value = {
            "passed": True,
            "action": "allow",
            "checks": ["prompt_injection", "pii", "toxicity"],
        }

        override_assistant.guardrails.validate_input.return_value = mock_result

        response = client.post(
            "/guardrails/test",
            params={"text": "Hello, how are you?", "guard_type": "input"},
        )

        assert response.status_code == 200

        data = response.json()
        assert data["guard_type"] == "input"
        assert "input" in data["results"]
        assert data["results"]["input"]["passed"] is True

        override_assistant.guardrails.validate_input.assert_called_once()

    def test_output_guardrails(self, client, override_assistant):
        mock_result = MagicMock()
        mock_result.to_dict.return_value = {
            "passed": True,
            "action": "allow",
            "checks": ["hallucination", "pii_redaction", "toxicity"],
        }

        override_assistant.guardrails.validate_output.return_value = mock_result

        response = client.post(
            "/guardrails/test",
            params={"text": "The answer is 42.", "guard_type": "output"},
        )

        assert response.status_code == 200

        data = response.json()
        assert data["guard_type"] == "output"
        assert "output" in data["results"]
        assert data["results"]["output"]["passed"] is True

        override_assistant.guardrails.validate_output.assert_called_once()

    def test_all_guardrails(self, client, override_assistant):
        mock_result = MagicMock()
        mock_result.to_dict.return_value = {"passed": True, "action": "allow"}

        override_assistant.guardrails.validate_input.return_value = mock_result
        override_assistant.guardrails.validate_output.return_value = mock_result

        response = client.post(
            "/guardrails/test",
            params={"text": "Test text", "guard_type": "all"},
        )

        assert response.status_code == 200

        data = response.json()
        assert data["guard_type"] == "all"
        assert "input" in data["results"]
        assert "output" in data["results"]

        override_assistant.guardrails.validate_input.assert_called_once()
        override_assistant.guardrails.validate_output.assert_called_once()

    def test_long_text_is_truncated(self, client, override_assistant):
        mock_result = MagicMock()
        mock_result.to_dict.return_value = {"passed": True}

        override_assistant.guardrails.validate_input.return_value = mock_result

        long_text = "A" * 200
        response = client.post(
            "/guardrails/test",
            params={"text": long_text, "guard_type": "input"},
        )

        assert response.status_code == 200

        data = response.json()
        tested_text = data["text_tested"]

        assert tested_text.endswith("...")
        assert len(tested_text) <= 103  # 100 chars + "..."
