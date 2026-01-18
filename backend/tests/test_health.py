"""Tests for health endpoints."""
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


def test_health_check_no_assistant(client):
    """Test health endpoint when assistant is not initialized."""
    with patch("src.routes.health.get_assistant", return_value=None):
        with patch("src.routes.health.get_config") as mock_config:
            mock_config.return_value.llm.model_name = "gpt-4"
            mock_config.return_value.embeddings.provider = "openai"
            mock_config.return_value.embeddings.model = "text-embedding-3-small"
            
            response = client.get("/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "ready"
            assert data["index_loaded"] is False
            assert "timestamp" in data


def test_health_check_with_assistant(client):
    """Test health endpoint when assistant is initialized."""
    mock_assistant = MagicMock()
    mock_assistant.health_check.return_value = {
        "model": "gpt-4",
        "embeddings": "openai/text-embedding-3-small",
        "index_loaded": True,
    }
    
    with patch("src.routes.health.get_assistant", return_value=mock_assistant):
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["index_loaded"] is True


def test_config_endpoint(client):
    """Test config endpoint returns non-sensitive configuration."""
    with patch("src.routes.health.get_config") as mock_config:
        mock_config.return_value.llm.model_name = "gpt-4"
        mock_config.return_value.llm.temperature = 0.7
        mock_config.return_value.llm.max_tokens = 512
        mock_config.return_value.retrieval.top_k = 5
        mock_config.return_value.embeddings.provider = "openai"
        mock_config.return_value.embeddings.model = "text-embedding-3-small"
        mock_config.return_value.environment = "development"
        
        response = client.get("/config")
        
        assert response.status_code == 200
        data = response.json()
        assert data["llm"]["model_name"] == "gpt-4"
        assert data["environment"] == "development"
        # Ensure no sensitive data
        assert "api_key" not in str(data).lower()
