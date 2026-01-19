"""Tests for security features."""
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from fastapi import HTTPException


@pytest.fixture
def client():
    with patch("src.server.init_assistant"):
        from src.server import app
        with TestClient(app) as c:
            yield c


class TestJWTValidation:
    def test_get_user_id_from_valid_token(self):
        from src.auth import get_user_id_from_header
        import base64, json

        payload = {"sub": "user_123abc"}
        payload_b64 = base64.urlsafe_b64encode(
            json.dumps(payload).encode()
        ).decode().rstrip("=")

        token = f"header.{payload_b64}.signature"
        user_id = get_user_id_from_header(f"Bearer {token}")

        assert user_id.startswith("usr_")

    def test_get_user_id_without_bearer(self):
        from src.auth import get_user_id_from_header
        assert get_user_id_from_header("just_a_token") == "anonymous"

    def test_get_user_id_none_header(self):
        from src.auth import get_user_id_from_header
        assert get_user_id_from_header(None) == "anonymous"

    @pytest.mark.asyncio
    async def test_get_current_user_requires_auth(self):
        from src.auth import get_current_user

        with pytest.raises(HTTPException):
            await get_current_user(None)
