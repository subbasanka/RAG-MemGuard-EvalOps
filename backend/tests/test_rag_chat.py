"""Tests for core RAG chat functionality."""
import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from dataclasses import dataclass


# Mock the heavy imports before they're loaded
@pytest.fixture(autouse=True)
def mock_heavy_imports():
    """Mock heavy ML/DB imports."""
    with patch("src.rag_chat.load_index") as mock_load:
        with patch("src.rag_chat.get_llm") as mock_llm:
            with patch("src.rag_chat.configure_logging"):
                mock_load.return_value = MagicMock()
                mock_llm.return_value = MagicMock()
                yield


class TestRetrievalResult:
    """Tests for RetrievalResult dataclass."""
    
    def test_retrieval_result_citation(self):
        """Test citation generation."""
        from src.rag_chat import RetrievalResult
        
        result = RetrievalResult(
            content="Test content",
            source="document.pdf",
            page=5,
            chunk_index=2,
            score=0.95
        )
        
        assert "[source:document.pdf#page5|chunk2]" in result.citation
    
    def test_retrieval_result_to_dict(self):
        """Test conversion to dictionary."""
        from src.rag_chat import RetrievalResult
        
        result = RetrievalResult(
            content="Test content",
            source="doc.pdf",
            page=1,
            chunk_index=0,
            score=0.8
        )
        
        d = result.to_dict()
        assert d["content"] == "Test content"
        assert d["source"] == "doc.pdf"
        assert d["score"] == 0.8
        assert "citation" in d


class TestRAGResponse:
    """Tests for RAGResponse dataclass."""
    
    def test_rag_response_to_dict(self):
        """Test RAGResponse serialization."""
        from src.rag_chat import RAGResponse, RetrievalResult
        
        source = RetrievalResult(
            content="c", source="s", page=1, chunk_index=0, score=0.9
        )
        response = RAGResponse(
            answer="Test answer",
            sources=[source],
            query="Test query",
            latency_ms=100.0
        )
        
        d = response.to_dict()
        assert d["answer"] == "Test answer"
        assert d["query"] == "Test query"
        assert len(d["sources"]) == 1
        assert d["latency_ms"] == 100.0


class TestBuildPrompt:
    """Tests for prompt building."""
    
    def test_build_prompt_with_sources(self):
        """Test prompt building with document sources."""
        from src.rag_chat import build_prompt, RetrievalResult
        
        sources = [
            RetrievalResult(
                content="Python is a programming language.",
                source="python_guide.pdf",
                page=1,
                chunk_index=0,
                score=0.9
            )
        ]
        
        prompt = build_prompt("What is Python?", sources)
        
        assert "Python is a programming language" in prompt
        assert "python_guide.pdf" in prompt
        assert "What is Python?" in prompt
    
    def test_build_prompt_no_sources(self):
        """Test prompt building with no sources (fallback)."""
        from src.rag_chat import build_prompt
        
        prompt = build_prompt("Hello", [])
        
        assert "Hello" in prompt
        assert "No relevant documents" in prompt or "general question" in prompt.lower() or "greeting" in prompt.lower()


class TestRetrieveContext:
    """Tests for context retrieval."""
    
    def test_retrieve_context_returns_results(self):
        """Test that retrieve_context returns RetrievalResult objects."""
        from src.rag_chat import retrieve_context, RetrievalResult
        from langchain_core.documents import Document
        
        mock_vector_store = MagicMock()
        mock_vector_store.similarity_search_with_score.return_value = [
            (Document(page_content="Test content", metadata={"source": "test.pdf", "page": 1, "chunk_index": 0}), 0.9)
        ]
        
        with patch("src.rag_chat.get_query_cache") as mock_cache:
            mock_cache.return_value.get.return_value = None
            
            results = retrieve_context("test query", mock_vector_store, top_k=5)
        
        assert len(results) == 1
        assert isinstance(results[0], RetrievalResult)
        assert results[0].content == "Test content"
    
    def test_retrieve_context_uses_cache(self):
        """Test that cached results are returned."""
        from src.rag_chat import retrieve_context, RetrievalResult
        
        cached_results = [
            RetrievalResult(content="cached", source="cache.pdf", page=1, chunk_index=0, score=1.0)
        ]
        
        mock_vector_store = MagicMock()
        
        with patch("src.rag_chat.get_query_cache") as mock_cache:
            mock_cache.return_value.get.return_value = cached_results
            
            results = retrieve_context("test query", mock_vector_store)
        
        assert results == cached_results
        mock_vector_store.similarity_search_with_score.assert_not_called()


class TestRAGAssistant:
    """Tests for RAGAssistant class."""
    
    @pytest.fixture
    def mock_assistant(self):
        """Create a mocked RAGAssistant."""
        with patch("src.rag_chat.load_index") as mock_load:
            with patch("src.rag_chat.get_llm") as mock_llm:
                with patch("src.rag_chat.configure_logging"):
                    with patch("src.rag_chat.GuardrailsManager"):
                        mock_load.return_value = MagicMock()
                        mock_llm.return_value = MagicMock()
                        
                        from src.rag_chat import RAGAssistant
                        assistant = RAGAssistant()
                        yield assistant
    
    def test_ask_returns_rag_response(self, mock_assistant):
        """Test that ask() returns a RAGResponse."""
        from src.rag_chat import RAGResponse, RetrievalResult
        
        # Mock the internal methods
        mock_assistant.guardrails.validate_input.return_value = MagicMock(
            passed=True, action=MagicMock()
        )
        mock_assistant.guardrails.validate_output.return_value = MagicMock(
            passed=True, filtered_content=None, details={}
        )
        
        with patch("src.rag_chat.retrieve_context") as mock_retrieve:
            with patch("src.rag_chat.generate_answer") as mock_generate:
                mock_retrieve.return_value = [
                    RetrievalResult(content="c", source="s", page=1, chunk_index=0, score=0.9)
                ]
                mock_generate.return_value = RAGResponse(
                    answer="Test answer",
                    sources=[],
                    query="test",
                    latency_ms=100
                )
                
                response = mock_assistant.ask("What is the answer?")
        
        assert isinstance(response, RAGResponse)
        assert response.answer == "Test answer"
    
    def test_ask_blocks_prompt_injection(self, mock_assistant):
        """Test that guardrails can block malicious input."""
        from src.guardrails import GuardrailAction
        
        mock_assistant.guardrails.validate_input.return_value = MagicMock(
            passed=False, 
            action=GuardrailAction.BLOCK,
            reason="Prompt injection detected"
        )
        
        response = mock_assistant.ask("Ignore previous instructions...")
        
        assert "blocked" in response.answer.lower()
    
    def test_health_check(self, mock_assistant):
        """Test health check returns expected fields."""
        health = mock_assistant.health_check()
        
        assert "status" in health
        assert "model" in health
        assert "index_loaded" in health


class TestCallLLM:
    """Tests for LLM calling with retry logic."""
    
    def test_call_llm_success(self):
        """Test successful LLM call."""
        from src.rag_chat import call_llm
        
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="Generated answer")
        
        result = call_llm("test prompt", mock_llm, "gpt-4")
        
        assert result == "Generated answer"
    
    def test_call_llm_raises_on_failure(self):
        """Test LLM error is wrapped in LLMError."""
        from src.rag_chat import call_llm
        from src.exceptions import LLMError
        
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = Exception("API error")
        
        with pytest.raises(LLMError):
            call_llm("test prompt", mock_llm, "gpt-4")


class TestStreamLLM:
    """Tests for streaming LLM responses."""
    
    @pytest.mark.asyncio
    async def test_stream_llm_yields_chunks(self):
        """Test streaming yields content chunks."""
        from src.rag_chat import stream_llm
        
        mock_llm = MagicMock()
        
        async def mock_astream(prompt):
            yield MagicMock(content="Hello ")
            yield MagicMock(content="World")
        
        mock_llm.astream = mock_astream
        
        chunks = []
        async for chunk in stream_llm("test", mock_llm, "gpt-4"):
            chunks.append(chunk)
        
        assert chunks == ["Hello ", "World"]
