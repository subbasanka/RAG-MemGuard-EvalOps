"""End-to-end API tests."""
import pytest
from unittest.mock import MagicMock, patch


# Mark all tests as e2e tests
pytestmark = pytest.mark.e2e


@pytest.fixture
def client():
    """Create test client with mocked dependencies."""
    with patch("src.server.init_assistant"):
        from src.server import app
        from fastapi.testclient import TestClient
        with TestClient(app) as c:
            yield c


@pytest.fixture
def auth_client(client):
    """Create authenticated test client."""
    from src.server import app
    from src.auth import get_current_user, ClerkUser
    
    mock_user = ClerkUser(user_id="usr_e2e_test")
    app.dependency_overrides[get_current_user] = lambda: mock_user
    
    yield client
    
    app.dependency_overrides.clear()


class TestCompleteQueryFlow:
    """Tests for complete query flow."""
    
    def test_query_returns_answer_and_sources(self, auth_client):
        """Test that query endpoint returns answer with sources."""
        from src.dependencies import require_assistant
        from src.server import app
        from src.rag_chat import RAGResponse, RetrievalResult
        
        mock_assistant = MagicMock()
        mock_assistant.ask.return_value = RAGResponse(
            answer="The answer is 42.",
            sources=[
                RetrievalResult(
                    content="42 is the answer",
                    source="hitchhiker.pdf",
                    page=1,
                    chunk_index=0,
                    score=0.95
                )
            ],
            query="What is the answer?",
            latency_ms=150.0
        )
        
        app.dependency_overrides[require_assistant] = lambda: mock_assistant
        
        response = auth_client.post(
            "/query",
            json={"query": "What is the answer?", "top_k": 5}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "sources" in data
        assert len(data["sources"]) > 0
        assert "latency_ms" in data
        
        app.dependency_overrides.clear()
    
    def test_streaming_query_returns_chunks(self, auth_client):
        """Test streaming query returns SSE chunks."""
        from src.dependencies import require_assistant
        from src.server import app
        
        mock_assistant = MagicMock()
        
        async def mock_stream(query, top_k=None):
            yield {"chunk": "The "}
            yield {"chunk": "answer "}
            yield {"chunk": "is 42."}
            yield {"sources": [], "done": True, "latency_ms": 100}
        
        mock_assistant.ask_stream = mock_stream
        
        app.dependency_overrides[require_assistant] = lambda: mock_assistant
        
        with auth_client.stream("POST", "/query/stream", json={"query": "test"}) as response:
            assert response.status_code == 200
            # Consume stream
            content = b""
            for chunk in response.iter_bytes():
                content += chunk
            
            assert b"data:" in content
        
        app.dependency_overrides.clear()


class TestDocumentUploadToQueryPipeline:
    """Tests for document upload to query pipeline."""
    
    def test_upload_then_query(self, auth_client):
        """Test uploading a document and then querying it."""
        import io
        
        with patch("src.routes.upload.get_memory") as mock_memory:
            mock_mem = MagicMock()
            mock_mem.enabled = False  # Use local storage
            mock_memory.return_value = mock_mem
            
            with patch("builtins.open", MagicMock()):
                with patch("pathlib.Path.exists", return_value=False):
                    with patch("pathlib.Path.mkdir"):
                        # Upload a document
                        file_content = b"Python is a programming language."
                        files = {"file": ("python.txt", io.BytesIO(file_content), "text/plain")}
                        
                        upload_response = auth_client.post(
                            "/upload",
                            files=files,
                            params={"auto_index": False}
                        )
        
        assert upload_response.status_code == 200
        
        # Now query (with mocked assistant)
        from src.dependencies import require_assistant
        from src.server import app
        from src.rag_chat import RAGResponse
        
        mock_assistant = MagicMock()
        mock_assistant.ask.return_value = RAGResponse(
            answer="Python is a language",
            sources=[],
            query="What is Python?",
            latency_ms=100
        )
        
        app.dependency_overrides[require_assistant] = lambda: mock_assistant
        
        query_response = auth_client.post(
            "/query",
            json={"query": "What is Python?"}
        )
        
        assert query_response.status_code == 200
        
        app.dependency_overrides.clear()


class TestConversationLifecycle:
    """Tests for complete conversation lifecycle."""
    
    def test_create_query_delete_conversation(self, auth_client):
        """Test full conversation lifecycle."""
        from datetime import datetime
        
        with patch("src.routes.conversations.memory") as mock_memory:
            mock_memory.enabled = True
            
            # Create conversation
            mock_conv = MagicMock()
            mock_conv.id = "conv_lifecycle"
            mock_conv.user_id = "usr_e2e_test"
            mock_conv.title = "E2E Test"
            mock_conv.created_at = datetime.now()
            mock_conv.updated_at = datetime.now()
            mock_conv.messages = []
            
            mock_memory.create_conversation.return_value = mock_conv
            
            create_resp = auth_client.post(
                "/conversations",
                json={"title": "E2E Test"}
            )
            
            assert create_resp.status_code == 200
            conv_id = create_resp.json()["id"]
            
            # Get conversation
            mock_memory.get_conversation.return_value = mock_conv
            
            get_resp = auth_client.get(f"/conversations/{conv_id}")
            assert get_resp.status_code == 200
            
            # Update title
            mock_memory.update_title.return_value = True
            
            update_resp = auth_client.patch(
                f"/conversations/{conv_id}/title",
                json={"title": "Updated Title"}
            )
            assert update_resp.status_code == 200
            
            # Delete conversation
            mock_memory.delete_conversation.return_value = True
            
            delete_resp = auth_client.delete(f"/conversations/{conv_id}")
            assert delete_resp.status_code == 200


class TestAuthenticationFlow:
    """Tests for authentication flow."""
    
    @pytest.mark.skip(reason="Covered by test_auth.py - dependency override timing issues here")
    def test_unauthenticated_request_returns_401(self):
        """Test that unauthenticated query returns 401."""
        pass
    
    def test_authenticated_query_succeeds(self, auth_client):
        """Test that authenticated query succeeds."""
        from src.dependencies import require_assistant
        from src.server import app
        from src.rag_chat import RAGResponse
        
        mock_assistant = MagicMock()
        mock_assistant.ask.return_value = RAGResponse(
            answer="Success",
            sources=[],
            query="test",
            latency_ms=50
        )
        
        app.dependency_overrides[require_assistant] = lambda: mock_assistant
        
        response = auth_client.post("/query", json={"query": "test"})
        
        assert response.status_code == 200
        
        app.dependency_overrides.clear()
    
    def test_health_endpoint_is_public(self, client):
        """Test that health endpoint doesn't require auth."""
        response = client.get("/health")
        
        # Health should be accessible without auth
        assert response.status_code == 200
    
    def test_config_endpoint_is_public(self, client):
        """Test that config endpoint doesn't require auth."""
        response = client.get("/config")
        
        # Config should be accessible without auth
        assert response.status_code == 200


class TestErrorHandlingE2E:
    """End-to-end error handling tests."""
    
    def test_missing_query_returns_422(self, auth_client):
        """Test handling of missing query field."""
        from src.dependencies import require_assistant
        from src.server import app
        
        mock_assistant = MagicMock()
        app.dependency_overrides[require_assistant] = lambda: mock_assistant
        
        # Empty JSON body should fail validation
        response = auth_client.post("/query", json={})
        
        # Should return 422 Unprocessable Entity
        assert response.status_code == 422
        
        app.dependency_overrides.clear()
    
    def test_query_with_empty_string(self, auth_client):
        """Test handling of empty query string."""
        from src.dependencies import require_assistant
        from src.server import app
        from src.exceptions import ValidationError
        
        mock_assistant = MagicMock()
        mock_assistant.ask.side_effect = ValidationError("Query cannot be empty")
        
        app.dependency_overrides[require_assistant] = lambda: mock_assistant
        
        response = auth_client.post("/query", json={"query": ""})
        
        # Empty query should be rejected
        assert response.status_code in [400, 422]
        
        app.dependency_overrides.clear()
    
    def test_large_query_handling(self, auth_client):
        """Test handling of very large query."""
        from src.dependencies import require_assistant
        from src.server import app
        from src.rag_chat import RAGResponse
        
        mock_assistant = MagicMock()
        mock_assistant.ask.return_value = RAGResponse(
            answer="Response",
            sources=[],
            query="long query",
            latency_ms=100
        )
        
        app.dependency_overrides[require_assistant] = lambda: mock_assistant
        
        large_query = "a" * 5000
        response = auth_client.post("/query", json={"query": large_query})
        
        # Should either succeed or return appropriate error
        assert response.status_code in [200, 400, 422]
        
        app.dependency_overrides.clear()


class TestConcurrentRequests:
    """Tests for concurrent request handling."""
    
    def test_multiple_queries(self, auth_client):
        """Test handling multiple sequential queries."""
        from src.dependencies import require_assistant
        from src.server import app
        from src.rag_chat import RAGResponse
        
        mock_assistant = MagicMock()
        mock_assistant.ask.return_value = RAGResponse(
            answer="Response",
            sources=[],
            query="test",
            latency_ms=50
        )
        
        app.dependency_overrides[require_assistant] = lambda: mock_assistant
        
        queries = ["Query 1", "Query 2", "Query 3"]
        responses = []
        
        for q in queries:
            resp = auth_client.post("/query", json={"query": q})
            responses.append(resp)
        
        for resp in responses:
            assert resp.status_code == 200
        
        app.dependency_overrides.clear()
