"""Tests for exception handling and error recovery."""
import pytest
from unittest.mock import MagicMock, patch


class TestRAGExceptions:
    """Tests for RAG-specific exceptions."""
    
    def test_rag_exception_base(self):
        """Test RAGException base class."""
        from src.exceptions import RAGException, ErrorCode
        
        exc = RAGException("Test error", code=ErrorCode.INTERNAL_ERROR)
        
        assert "Test error" in str(exc)
        assert exc.code == ErrorCode.INTERNAL_ERROR
    
    def test_rag_exception_with_cause(self):
        """Test RAGException wraps cause."""
        from src.exceptions import RAGException, ErrorCode
        
        cause = ValueError("Original error")
        exc = RAGException("Wrapped error", code=ErrorCode.INTERNAL_ERROR, cause=cause)
        
        assert exc.cause == cause
    
    def test_rag_exception_to_dict(self):
        """Test RAGException to_dict method."""
        from src.exceptions import RAGException, ErrorCode
        
        exc = RAGException("Test", code=ErrorCode.INTERNAL_ERROR, details={"key": "value"})
        d = exc.to_dict()
        
        assert "error" in d
        assert d["code"] == "E901"  # INTERNAL_ERROR
        assert d["details"]["key"] == "value"


class TestConfigurationErrors:
    """Tests for configuration error handling."""
    
    def test_configuration_error(self):
        """Test ConfigurationError exception."""
        from src.exceptions import ConfigurationError, ErrorCode
        
        exc = ConfigurationError("Missing API key")
        
        assert exc.code == ErrorCode.CONFIG_INVALID
        assert "Missing API key" in str(exc)
    
    def test_missing_api_key_error(self):
        """Test API key missing is handled."""
        from src.exceptions import LLMError, ErrorCode
        
        exc = LLMError(
            "OpenRouter API key not configured",
            code=ErrorCode.API_KEY_MISSING
        )
        
        assert exc.code == ErrorCode.API_KEY_MISSING


class TestLLMErrors:
    """Tests for LLM error handling."""
    
    def test_llm_error_creation(self):
        """Test LLMError exception."""
        from src.exceptions import LLMError, ErrorCode
        
        exc = LLMError("Request failed", code=ErrorCode.LLM_REQUEST_FAILED)
        
        assert exc.code == ErrorCode.LLM_REQUEST_FAILED
    
    def test_llm_timeout_error(self):
        """Test LLM timeout is properly categorized."""
        from src.exceptions import LLMError, ErrorCode
        
        exc = LLMError("Request timed out", code=ErrorCode.LLM_TIMEOUT)
        
        assert exc.code == ErrorCode.LLM_TIMEOUT
    
    def test_llm_rate_limit_error(self):
        """Test LLM rate limit error."""
        from src.exceptions import LLMError, ErrorCode
        
        exc = LLMError("Rate limited", code=ErrorCode.LLM_RATE_LIMITED)
        
        assert exc.code == ErrorCode.LLM_RATE_LIMITED


class TestRetrievalErrors:
    """Tests for retrieval error handling."""
    
    def test_retrieval_error_creation(self):
        """Test RetrievalError exception."""
        from src.exceptions import RetrievalError, ErrorCode
        
        exc = RetrievalError("Search failed", code=ErrorCode.RETRIEVAL_FAILED)
        
        assert exc.code == ErrorCode.RETRIEVAL_FAILED
    
    def test_index_not_found_error(self):
        """Test index not found error."""
        from src.exceptions import RetrievalError, ErrorCode
        
        exc = RetrievalError("Index not found", code=ErrorCode.INDEX_NOT_FOUND)
        
        assert exc.code == ErrorCode.INDEX_NOT_FOUND


class TestValidationErrors:
    """Tests for validation error handling."""
    
    def test_validation_error_creation(self):
        """Test ValidationError exception."""
        from src.exceptions import ValidationError
        
        exc = ValidationError("Invalid query")
        
        assert "Invalid query" in str(exc)
    
    def test_query_too_short_error(self):
        """Test query too short validation."""
        from src.exceptions import ValidationError
        
        exc = ValidationError("Query too short")
        
        assert "too short" in str(exc).lower()


class TestErrorRecovery:
    """Tests for error recovery mechanisms."""
    
    def test_retry_decorator_retries(self):
        """Test retry decorator attempts multiple times."""
        from src.retry import retry_with_backoff
        
        call_count = 0
        
        @retry_with_backoff(max_attempts=3, min_wait=0.01, max_wait=0.1)
        def flaky_function():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Temporary failure")
            return "success"
        
        result = flaky_function()
        
        assert result == "success"
        assert call_count == 3
    
    def test_retry_decorator_gives_up(self):
        """Test retry decorator eventually gives up."""
        from src.retry import retry_with_backoff
        
        @retry_with_backoff(max_attempts=2, min_wait=0.01, max_wait=0.1)
        def always_fails():
            raise Exception("Permanent failure")
        
        with pytest.raises(Exception) as exc_info:
            always_fails()
        
        assert "Permanent failure" in str(exc_info.value)


class TestCircuitBreaker:
    """Tests for circuit breaker pattern."""
    
    def test_circuit_breaker_state_transitions(self):
        """Test circuit breaker state transitions."""
        from src.retry import CircuitBreaker, CircuitState
        
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.1)
        
        # Initially closed
        assert cb.state == CircuitState.CLOSED
        assert cb.can_execute() is True
        
        # Record failures
        cb.record_failure(Exception("Error 1"))
        assert cb.can_execute() is True  # Still closed
        
        cb.record_failure(Exception("Error 2"))
        assert cb.state == CircuitState.OPEN  # Now open
    
    def test_circuit_breaker_opens_on_failures(self):
        """Test circuit breaker opens after threshold failures."""
        from src.retry import get_circuit_breaker, with_circuit_breaker
        from src.exceptions import LLMError
        
        # Get a fresh circuit breaker
        cb = get_circuit_breaker("test_failing_service")
        cb.failure_count = 0
        cb.state = cb.state.__class__.CLOSED  # Reset to closed
        
        @with_circuit_breaker("test_failing_service", failure_threshold=2, recovery_timeout=0.1)
        def failing_service():
            raise Exception("Service down")
        
        # First two calls fail and open the circuit
        for _ in range(2):
            try:
                failing_service()
            except Exception:
                pass
        
        # Circuit should now be open, next call raises LLMError about circuit
        with pytest.raises(LLMError) as exc_info:
            failing_service()
        
        assert "OPEN" in str(exc_info.value) or "unavailable" in str(exc_info.value).lower()


class TestHTTPErrorResponses:
    """Tests for HTTP error response formatting."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        with patch("src.server.init_assistant"):
            from src.server import app
            from fastapi.testclient import TestClient
            with TestClient(app) as c:
                yield c
    
    def test_400_error_format(self, client):
        """Test 400 error response format."""
        # Send invalid request - empty file upload
        response = client.post("/upload")
        
        assert response.status_code == 422  # Validation error for missing file
        data = response.json()
        assert "detail" in data
    
    def test_404_error_format(self, client):
        """Test 404 error response format."""
        from src.auth import get_current_user, ClerkUser
        from src.server import app
        
        app.dependency_overrides[get_current_user] = lambda: ClerkUser(user_id="test")
        
        response = client.get("/conversations/nonexistent_id")
        
        # Should return 404 or 503 (if memory disabled)
        assert response.status_code in [404, 503]
        
        app.dependency_overrides.clear()


class TestErrorCodes:
    """Tests for error code enumeration."""
    
    def test_error_codes_exist(self):
        """Test all expected error codes exist."""
        from src.exceptions import ErrorCode
        
        expected_codes = [
            'CONFIG_MISSING',
            'CONFIG_INVALID',
            'API_KEY_MISSING',
            'LLM_REQUEST_FAILED',
            'LLM_TIMEOUT',
            'RETRIEVAL_FAILED',
            'INTERNAL_ERROR',
        ]
        
        for code_name in expected_codes:
            assert hasattr(ErrorCode, code_name), f"Missing error code: {code_name}"
    
    def test_error_codes_are_unique(self):
        """Test error codes have unique values."""
        from src.exceptions import ErrorCode
        
        values = [e.value for e in ErrorCode]
        assert len(values) == len(set(values)), "Duplicate error code values"
