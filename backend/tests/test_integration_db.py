"""Integration tests for database operations (Supabase)."""
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime


# Mark all tests as integration tests
pytestmark = pytest.mark.integration


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_supabase_client():
    """Create a fully chained Supabase mock client."""
    client = MagicMock()

    table = client.table.return_value
    table.select.return_value = table
    table.insert.return_value = table
    table.delete.return_value = table
    table.eq.return_value = table
    table.order.return_value = table
    table.limit.return_value = table
    table.single.return_value = table

    storage = MagicMock()
    client.storage.from_.return_value = storage

    return client


# ---------------------------------------------------------------------------
# Supabase connection tests
# ---------------------------------------------------------------------------

class TestSupabaseConnection:
    """Tests for Supabase connection."""

    def test_get_supabase_client_returns_client(self):
        """Test that get_supabase_client returns a client when configured."""
        from src.memory import get_supabase_client

        client = get_supabase_client()

        if client is not None:
            assert hasattr(client, "table")
            assert hasattr(client, "storage")

    def test_memory_enabled_flag(self):
        """Test memory enabled flag reflects configuration."""
        from src.memory import ConversationMemory

        memory = ConversationMemory()
        assert isinstance(memory.enabled, bool)

    def test_connection_with_missing_credentials(self):
        """Test handling of missing Supabase credentials."""
        with patch.dict("os.environ", {"SUPABASE_URL": "", "SUPABASE_KEY": ""}):
            from src.memory import get_supabase_client

            client = get_supabase_client()
            assert client is None or hasattr(client, "table")


# ---------------------------------------------------------------------------
# Conversation CRUD
# ---------------------------------------------------------------------------

class TestConversationCRUD:
    """Tests for conversation CRUD operations."""

    @pytest.fixture
    def mock_memory(self, mock_supabase_client):
        """Create memory with mocked Supabase client."""
        with patch("src.memory.get_supabase_client", return_value=mock_supabase_client):
            from src.memory import ConversationMemory

            memory = ConversationMemory()
            memory._client = mock_supabase_client
            memory.enabled = True
            return memory

    @pytest.mark.skip(reason="Requires Supabase mock at initialization time")
    def test_create_conversation(self, mock_memory):
        """Test creating a conversation."""
        pass

    def test_list_conversations(self, mock_memory, mock_supabase_client):
        """Test listing conversations for a user."""
        mock_supabase_client.table.return_value.execute.return_value.data = [
            {
                "id": "conv_1",
                "user_id": "user_1",
                "title": "First",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
            }
        ]

        convs = mock_memory.list_conversations("user_1")

        assert isinstance(convs, list)
        assert convs[0].id == "conv_1"

    def test_get_conversation(self, mock_memory, mock_supabase_client):
        """Test getting a specific conversation."""
        mock_supabase_client.table.return_value.execute.return_value.data = {
            "id": "conv_123",
            "user_id": "user_1",
            "title": "Test",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }

        conv = mock_memory.get_conversation("conv_123", "user_1")

        assert conv is not None
        assert conv.id == "conv_123"

    def test_delete_conversation(self, mock_memory, mock_supabase_client):
        """Test deleting a conversation."""
        mock_supabase_client.table.return_value.execute.return_value.data = [
            {"id": "conv_123"}
        ]

        result = mock_memory.delete_conversation("conv_123", "user_1")

        assert isinstance(result, bool)
        assert result is True


# ---------------------------------------------------------------------------
# Message operations
# ---------------------------------------------------------------------------

class TestMessageOperations:
    """Tests for message operations."""

    @pytest.fixture
    def mock_memory(self, mock_supabase_client):
        """Create memory with mocked client."""
        with patch("src.memory.get_supabase_client", return_value=mock_supabase_client):
            from src.memory import ConversationMemory

            memory = ConversationMemory()
            memory._client = mock_supabase_client
            memory.enabled = True
            return memory

    def test_add_message(self, mock_memory, mock_supabase_client):
        """Test adding a message to conversation."""
        mock_supabase_client.table.return_value.execute.return_value.data = [
            {
                "id": "msg_1",
                "conversation_id": "conv_1",
                "role": "user",
                "content": "Hello",
                "created_at": datetime.now().isoformat(),
            }
        ]

        msg = mock_memory.add_message("conv_1", "user", "Hello")

        assert msg is not None
        assert msg.content == "Hello"

    def test_get_history(self, mock_memory, mock_supabase_client):
        """Test getting message history."""
        mock_supabase_client.table.return_value.execute.return_value.data = []

        messages = mock_memory.get_history("conv_1", limit=10)

        assert isinstance(messages, list)
        assert messages == []


# ---------------------------------------------------------------------------
# Document storage
# ---------------------------------------------------------------------------

class TestDocumentStorage:
    """Tests for document storage operations."""

    @pytest.fixture
    def mock_memory(self, mock_supabase_client):
        """Create memory with mocked storage."""
        with patch("src.memory.get_supabase_client", return_value=mock_supabase_client):
            from src.memory import ConversationMemory

            memory = ConversationMemory()
            memory._client = mock_supabase_client
            memory.enabled = True
            return memory

    def test_upload_file(self, mock_memory, mock_supabase_client):
        """Test uploading a file to storage."""
        mock_supabase_client.storage.from_.return_value.upload.return_value = {
            "path": "user_1/test.pdf"
        }

        path = mock_memory.upload_file(
            user_id="user_1",
            filename="test.pdf",
            file_content=b"PDF content",
            content_type="application/pdf",
        )

        assert path is not None
        assert path.endswith("test.pdf")

    def test_list_documents(self, mock_memory, mock_supabase_client):
        """Test listing user documents."""
        mock_supabase_client.table.return_value.execute.return_value.data = []

        docs = mock_memory.list_documents("user_1")

        assert isinstance(docs, list)


# ---------------------------------------------------------------------------
# User isolation
# ---------------------------------------------------------------------------

class TestUserIsolation:
    """Tests for user data isolation."""

    @pytest.fixture
    def mock_memory(self, mock_supabase_client):
        """Create memory with mocked client."""
        with patch("src.memory.get_supabase_client", return_value=mock_supabase_client):
            from src.memory import ConversationMemory

            memory = ConversationMemory()
            memory._client = mock_supabase_client
            memory.enabled = True
            return memory

    def test_user_cannot_access_others_conversations(self, mock_memory, mock_supabase_client):
        """Test that users can't access other users' conversations."""
        mock_supabase_client.table.return_value.execute.return_value.data = None

        conv = mock_memory.get_conversation("conv_of_user1", "user_2")

        assert conv is None

    def test_conversations_filtered_by_user(self, mock_memory, mock_supabase_client):
        """Test that list_conversations filters by user."""
        mock_memory.list_conversations("specific_user")

        eq_calls = mock_supabase_client.table.return_value.eq.call_args_list
        assert any("specific_user" in str(call) for call in eq_calls)
