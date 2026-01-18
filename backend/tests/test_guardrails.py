"""Tests for guardrails endpoints."""
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def client():
    """Create test client with mocked dependencies."""
    with patch("src.server.init_assistant"):
        from src.server import app
        from fastapi.testclient import TestClient
        with TestClient(app) as c:
            yield c


def test_get_guardrails_status(client):
    """Test getting guardrails configuration."""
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
        assert data["input_guards"]["prompt_injection"] is True
        assert data["output_guards"]["pii_redaction"] is True
        assert data["thresholds"]["toxicity"] == 0.7


def test_get_guardrails_disabled(client):
    """Test getting guardrails when disabled."""
    with patch("src.routes.guardrails.get_config") as mock_config:
        mock_config.return_value.guardrails.enabled = False
        mock_config.return_value.guardrails.block_prompt_injection = False
        mock_config.return_value.guardrails.detect_pii_input = False
        mock_config.return_value.guardrails.block_toxic_input = False
        mock_config.return_value.guardrails.check_hallucination = False
        mock_config.return_value.guardrails.redact_pii_output = False
        mock_config.return_value.guardrails.block_toxic_output = False
        mock_config.return_value.guardrails.toxicity_threshold = 0.7
        mock_config.return_value.guardrails.prompt_injection_threshold = 0.8
        
        response = client.get("/guardrails")
        
        assert response.status_code == 200
        data = response.json()
        assert data["enabled"] is False


def test_test_guardrails_input(client):
    """Test guardrails input validation."""
    from src.dependencies import require_assistant
    from src.server import app
    
    mock_assistant = MagicMock()
    mock_input_result = MagicMock()
    mock_input_result.to_dict.return_value = {
        "passed": True,
        "action": "allow",
        "checks": ["prompt_injection", "pii", "toxicity"]
    }
    mock_assistant.guardrails.validate_input.return_value = mock_input_result
    
    app.dependency_overrides[require_assistant] = lambda: mock_assistant
    
    response = client.post(
        "/guardrails/test",
        params={"text": "Hello, how are you?", "guard_type": "input"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert "input" in data["results"]
    
    app.dependency_overrides.clear()


def test_test_guardrails_output(client):
    """Test guardrails output validation."""
    from src.dependencies import require_assistant
    from src.server import app
    
    mock_assistant = MagicMock()
    mock_output_result = MagicMock()
    mock_output_result.to_dict.return_value = {
        "passed": True,
        "action": "allow",
        "checks": ["hallucination", "pii_redaction", "toxicity"]
    }
    mock_assistant.guardrails.validate_output.return_value = mock_output_result
    
    app.dependency_overrides[require_assistant] = lambda: mock_assistant
    
    response = client.post(
        "/guardrails/test",
        params={"text": "The answer is 42.", "guard_type": "output"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert "output" in data["results"]
    
    app.dependency_overrides.clear()


def test_test_guardrails_all(client):
    """Test both input and output guardrails."""
    from src.dependencies import require_assistant
    from src.server import app
    
    mock_assistant = MagicMock()
    mock_result = MagicMock()
    mock_result.to_dict.return_value = {"passed": True, "action": "allow"}
    
    mock_assistant.guardrails.validate_input.return_value = mock_result
    mock_assistant.guardrails.validate_output.return_value = mock_result
    
    app.dependency_overrides[require_assistant] = lambda: mock_assistant
    
    response = client.post(
        "/guardrails/test",
        params={"text": "Test text", "guard_type": "all"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "input" in data["results"]
    assert "output" in data["results"]
    
    app.dependency_overrides.clear()


def test_test_guardrails_truncates_long_text(client):
    """Test that long text is truncated in response."""
    from src.dependencies import require_assistant
    from src.server import app
    
    mock_assistant = MagicMock()
    mock_result = MagicMock()
    mock_result.to_dict.return_value = {"passed": True}
    mock_assistant.guardrails.validate_input.return_value = mock_result
    
    app.dependency_overrides[require_assistant] = lambda: mock_assistant
    
    long_text = "A" * 200
    response = client.post(
        "/guardrails/test",
        params={"text": long_text, "guard_type": "input"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["text_tested"].endswith("...")
    assert len(data["text_tested"]) <= 103  # 100 chars + "..."
    
    app.dependency_overrides.clear()
