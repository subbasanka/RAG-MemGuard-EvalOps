"""Tests for conversations endpoints."""
import pytest
from datetime import datetime
from unittest.mock import MagicMock, patch


@pytest.fixture
def client():
    """Create test client with mocked dependencies."""
    with patch("src.server.init_assistant"):
        from src.server import app
        from fastapi.testclient import TestClient
        from src.auth import get_current_user, ClerkUser
        
        # Mock authenticated user
        mock_user = ClerkUser(user_id="usr_test123")
        app.dependency_overrides[get_current_user] = lambda: mock_user
        
        with TestClient(app) as c:
            yield c
        
        # Cleanup
        app.dependency_overrides.clear()


@pytest.fixture
def mock_memory():
    """Create mock memory service."""
    with patch("src.routes.conversations.memory") as mock:
        mock.enabled = True
        yield mock


def test_create_conversation(client, mock_memory):
    """Test creating a new conversation."""
    mock_conv = MagicMock()
    mock_conv.id = "conv_123"
    mock_conv.user_id = "usr_test123"
    mock_conv.title = "Test Conversation"
    mock_conv.created_at = datetime.now()
    mock_conv.updated_at = datetime.now()
    
    mock_memory.create_conversation.return_value = mock_conv
    
    response = client.post("/conversations", json={"title": "Test Conversation"})
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "conv_123"
    assert data["title"] == "Test Conversation"


def test_create_conversation_unauthenticated():
    """Test creating conversation without auth fails."""
    with patch("src.server.init_assistant"):
        from src.server import app
        from fastapi.testclient import TestClient
        from fastapi import HTTPException
        from src.auth import get_current_user
        
        def mock_auth_fail():
            raise HTTPException(status_code=401, detail="Unauthorized")
        
        app.dependency_overrides[get_current_user] = mock_auth_fail
        
        with TestClient(app) as client:
            response = client.post("/conversations", json={"title": "Test"})
            assert response.status_code == 401
        
        app.dependency_overrides.clear()


def test_list_conversations(client, mock_memory):
    """Test listing conversations."""
    mock_conv = MagicMock()
    mock_conv.id = "conv_123"
    mock_conv.user_id = "usr_test123"
    mock_conv.title = "Test Conversation"
    mock_conv.created_at = datetime.now()
    mock_conv.updated_at = datetime.now()
    mock_conv.messages = []
    
    mock_memory.list_conversations.return_value = [mock_conv]
    
    response = client.get("/conversations")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == "conv_123"


def test_get_conversation(client, mock_memory):
    """Test getting a single conversation with messages."""
    mock_msg = MagicMock()
    mock_msg.id = "msg_1"
    mock_msg.role = "user"
    mock_msg.content = "Hello"
    mock_msg.sources = None
    mock_msg.created_at = datetime.now()
    
    mock_conv = MagicMock()
    mock_conv.id = "conv_123"
    mock_conv.user_id = "usr_test123"
    mock_conv.title = "Test"
    mock_conv.created_at = datetime.now()
    mock_conv.updated_at = datetime.now()
    mock_conv.messages = [mock_msg]
    
    mock_memory.get_conversation.return_value = mock_conv
    
    response = client.get("/conversations/conv_123")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "conv_123"
    assert len(data["messages"]) == 1
    assert data["messages"][0]["role"] == "user"


def test_get_conversation_not_found(client, mock_memory):
    """Test getting non-existent conversation returns 404."""
    mock_memory.get_conversation.return_value = None
    
    response = client.get("/conversations/nonexistent")
    
    assert response.status_code == 404


def test_delete_conversation(client, mock_memory):
    """Test deleting a conversation."""
    mock_memory.delete_conversation.return_value = True
    
    response = client.delete("/conversations/conv_123")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"


def test_delete_conversation_not_found(client, mock_memory):
    """Test deleting non-existent conversation returns 404."""
    mock_memory.delete_conversation.return_value = False
    
    response = client.delete("/conversations/nonexistent")
    
    assert response.status_code == 404


def test_update_conversation_title(client, mock_memory):
    """Test updating conversation title."""
    mock_memory.update_title.return_value = True
    
    response = client.patch(
        "/conversations/conv_123/title",
        json={"title": "New Title"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"


def test_get_messages(client, mock_memory):
    """Test getting messages from a conversation."""
    mock_msg = MagicMock()
    mock_msg.id = "msg_1"
    mock_msg.role = "assistant"
    mock_msg.content = "Hello, how can I help?"
    mock_msg.sources = [{"source": "doc.pdf", "page": 1}]
    mock_msg.created_at = datetime.now()
    
    mock_conv = MagicMock()
    mock_conv.id = "conv_123"
    mock_memory.get_conversation.return_value = mock_conv
    mock_memory.get_history.return_value = [mock_msg]
    
    response = client.get("/conversations/conv_123/messages")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["role"] == "assistant"
    assert data[0]["sources"] is not None


def test_memory_disabled(client, mock_memory):
    """Test endpoints return 503 when memory is disabled."""
    mock_memory.enabled = False
    
    response = client.post("/conversations", json={"title": "Test"})
    
    assert response.status_code == 503
    assert "Memory service not configured" in response.json()["detail"]
