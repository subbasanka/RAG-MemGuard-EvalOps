import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch
import logging

# Disable logging for tests
logging.getLogger("src").setLevel(logging.CRITICAL)

# Needs to be imported after patching if we rely on import-time side effects, 
# but here we patch the module where it's defined/used.
from src.server import app
from src.auth import get_current_user, ClerkUser
from src.rag_chat import RAGAssistant
from src.dependencies import require_assistant

# Mock the assistant response structure
class MockSource:
    def __init__(self, content="c", source="s", page=1, score=0.9, citation="cit"):
        self.content = content
        self.source = source
        self.page = page
        self.score = score
        self.citation = citation
    
    def to_dict(self):
        return {
            "content": self.content,
            "source": self.source,
            "page": self.page,
            "score": self.score,
            "citation": self.citation
        }

class MockResponse:
    def __init__(self):
        self.answer = "Test answer"
        self.query = "Test query"
        self.sources = [MockSource()]
        self.latency_ms = 100.0

# Mock the assistant to avoid actual initialization
mock_assistant = MagicMock(spec=RAGAssistant)
mock_assistant.ask.return_value = MockResponse()

async def mock_ask_stream(query, top_k=None):
    yield {"chunk": "Test", "sources": []}
    yield {"chunk": " answer", "sources": []}

mock_assistant.ask_stream = mock_ask_stream

# Override dependency
def get_mock_assistant():
    return mock_assistant

app.dependency_overrides[require_assistant] = get_mock_assistant

@pytest.fixture
def client():
    # Patch init_assistant to prevent startup tasks
    with patch("src.server.init_assistant"):
        with TestClient(app) as c:
            yield c

def test_query_unauthenticated_fails(client):
    """Test query endpoint without authentication returns 401."""
    # Ensure get_current_user fails
    from fastapi import HTTPException
    
    def mock_auth_fail():
        raise HTTPException(status_code=401, detail="Missing auth")
        
    app.dependency_overrides[get_current_user] = mock_auth_fail
    
    response = client.post(
        "/query",
        json={"query": "Hello", "top_k": 2}   
    )
    
    assert response.status_code == 401

def test_query_authenticated(client):
    """Test query endpoint with authentication logic triggered."""
    # Mock authenticated user
    mock_user = ClerkUser(user_id="usr_test123")
    app.dependency_overrides[get_current_user] = lambda: mock_user
    
    # Mock memory to verify persistence
    with patch("src.routes.query.get_memory") as mock_get_memory:
        mock_memory = MagicMock()
        mock_memory.enabled = True
        mock_memory.list_conversations.return_value = [] # Simulate new conv
        # Mock create_conversation to return an object with an id
        mock_conv = MagicMock()
        mock_conv.id = "conv_123"
        mock_memory.create_conversation.return_value = mock_conv
        
        mock_get_memory.return_value = mock_memory
        
        response = client.post(
            "/query",
            json={"query": "Hello auth", "top_k": 2}
        )
        
        assert response.status_code == 200
        
        # Verify persistence was attempted
        mock_memory.create_conversation.assert_called_once()
        mock_memory.add_message.assert_called()

def test_query_stream_authenticated(client):
    """Test streaming query with authentication."""
    mock_user = ClerkUser(user_id="usr_stream123")
    app.dependency_overrides[get_current_user] = lambda: mock_user
    
    with patch("src.routes.query.get_memory") as mock_get_memory:
        mock_memory = MagicMock()
        mock_memory.enabled = True
        mock_memory.list_conversations.return_value = []
        mock_conv = MagicMock()
        mock_conv.id = "conv_stream_123"
        mock_memory.create_conversation.return_value = mock_conv
        mock_get_memory.return_value = mock_memory
        
        with client.stream("POST", "/query/stream", json={"query": "Stream me"}) as response:
            assert response.status_code == 200
            # Consume stream
            for line in response.iter_lines():
                pass
        
        # Verify persistence
        # Note: In stream, we persist AFTER iteration.
        mock_memory.add_message.assert_called()
