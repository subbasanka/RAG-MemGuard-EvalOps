"""Tests for guardrails endpoints."""
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    with patch("src.server.init_assistant"):
        from src.server import app
        with TestClient(app) as c:
            yield c


def test_get_guardrails_status(client):
    with patch("src.routes.guardrails.get_config") as mock_config:
        mock_config.return_value.guardrails.enabled = True
        mock_config.return_value.guardrails.block_prompt_injection = True
        mock_config.return_value.guardrails.detect_pii_input = True
        mock_config.return_value.guardrails.block_toxic_input = True
        mock_config.return_value.guardrails.check_hallucination = True
        mock_config.return_value.guardrails.redact_pii_output = True
        mock_config.return_value.guardrails.block_toxic_output = True
        mock_config.return_value.guardrails.toxicity_threshold = 0.7
        mock_config.return_value.guardrails.prompt_injection_threshold = 0.8

        response = client.get("/guardrails")

        assert response.status_code == 200
        data = response.json()
        assert data["enabled"] is True
        assert data["thresholds"]["toxicity"] == 0.7
