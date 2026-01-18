"""Tests for upload endpoints."""
import pytest
import io
from datetime import datetime
from unittest.mock import MagicMock, patch, AsyncMock


@pytest.fixture
def client():
    """Create test client with mocked dependencies."""
    with patch("src.server.init_assistant"):
        from src.server import app
        from fastapi.testclient import TestClient
        with TestClient(app) as c:
            yield c


@pytest.fixture
def auth_client():
    """Create authenticated test client."""
    with patch("src.server.init_assistant"):
        from src.server import app
        from fastapi.testclient import TestClient
        from src.auth import get_current_user, ClerkUser
        
        mock_user = ClerkUser(user_id="usr_test123")
        app.dependency_overrides[get_current_user] = lambda: mock_user
        
        with TestClient(app) as c:
            yield c
        
        app.dependency_overrides.clear()


def test_upload_pdf_anonymous(client):
    """Test uploading a PDF file anonymously (local storage)."""
    with patch("src.routes.upload.get_memory") as mock_get_memory:
        mock_memory = MagicMock()
        mock_memory.enabled = False  # Anonymous goes to local
        mock_get_memory.return_value = mock_memory
        
        # Create a fake PDF file
        file_content = b"%PDF-1.4 fake pdf content"
        files = {"file": ("test.pdf", io.BytesIO(file_content), "application/pdf")}
        
        with patch("builtins.open", MagicMock()):
            with patch("pathlib.Path.exists", return_value=False):
                with patch("pathlib.Path.mkdir"):
                    response = client.post(
                        "/upload",
                        files=files,
                        params={"auto_index": False}
                    )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "test.pdf" in data["filename"]


def test_upload_unsupported_extension(client):
    """Test uploading unsupported file type fails."""
    file_content = b"some executable content"
    files = {"file": ("malware.exe", io.BytesIO(file_content), "application/octet-stream")}
    
    response = client.post("/upload", files=files, params={"auto_index": False})
    
    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["detail"]


def test_upload_txt_file(client):
    """Test uploading a text file."""
    with patch("src.routes.upload.get_memory") as mock_get_memory:
        mock_memory = MagicMock()
        mock_memory.enabled = False
        mock_get_memory.return_value = mock_memory
        
        file_content = b"This is a test document."
        files = {"file": ("notes.txt", io.BytesIO(file_content), "text/plain")}
        
        with patch("builtins.open", MagicMock()):
            with patch("pathlib.Path.exists", return_value=False):
                with patch("pathlib.Path.mkdir"):
                    response = client.post(
                        "/upload",
                        files=files,
                        params={"auto_index": False}
                    )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"


def test_upload_markdown_file(client):
    """Test uploading a markdown file."""
    with patch("src.routes.upload.get_memory") as mock_get_memory:
        mock_memory = MagicMock()
        mock_memory.enabled = False
        mock_get_memory.return_value = mock_memory
        
        file_content = b"# Heading\n\nSome **bold** text."
        files = {"file": ("readme.md", io.BytesIO(file_content), "text/markdown")}
        
        with patch("builtins.open", MagicMock()):
            with patch("pathlib.Path.exists", return_value=False):
                with patch("pathlib.Path.mkdir"):
                    response = client.post(
                        "/upload",
                        files=files,
                        params={"auto_index": False}
                    )
        
        assert response.status_code == 200


def test_rebuild_index(client):
    """Test triggering index rebuild."""
    response = client.post("/index/rebuild")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "accepted"
    assert "background" in data["message"].lower()


def test_list_documents_anonymous(client):
    """Test listing documents for anonymous user (local files)."""
    with patch("src.routes.upload.get_memory") as mock_get_memory:
        mock_memory = MagicMock()
        mock_memory.enabled = False
        mock_get_memory.return_value = mock_memory
        
        with patch("pathlib.Path.exists", return_value=True):
            with patch("pathlib.Path.iterdir", return_value=[]):
                response = client.get("/documents")
        
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data
        assert "total" in data


@pytest.mark.skip(reason="Requires full Supabase mock or integration test setup")
def test_list_documents_authenticated(auth_client):
    """Test listing documents for authenticated user.
    
    Note: This test requires mocking Supabase at module initialization time.
    Consider running as an integration test with test database.
    """
    pass


@pytest.mark.skip(reason="Requires full Supabase mock or integration test setup")
def test_delete_document(auth_client):
    """Test deleting a document.
    
    Note: This test requires mocking Supabase at module initialization time.
    Consider running as an integration test with test database.
    """
    pass


def test_delete_document_not_found(auth_client):
    """Test deleting non-existent document."""
    with patch("src.routes.upload.get_memory") as mock_get_memory:
        mock_memory = MagicMock()
        mock_memory.enabled = True
        mock_memory.list_documents.return_value = []
        mock_get_memory.return_value = mock_memory
        
        response = auth_client.delete("/documents/nonexistent.pdf")
        
        assert response.status_code == 404
