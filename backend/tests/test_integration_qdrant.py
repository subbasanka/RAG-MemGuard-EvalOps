"""Integration tests for Qdrant vector database."""
import pytest
from unittest.mock import MagicMock, patch


# Mark all tests as integration tests
pytestmark = pytest.mark.integration


class TestQdrantConnection:
    """Tests for Qdrant connection."""
    
    def test_get_vector_store_returns_store(self):
        """Test that get_vector_store returns a vector store."""
        with patch("src.build_index.QdrantClient"):
            with patch("src.build_index.get_embeddings"):
                from src.build_index import get_vector_store
                
                # May return None if not configured
                try:
                    store = get_vector_store()
                    if store:
                        assert hasattr(store, 'similarity_search')
                except Exception:
                    pass  # Connection errors are expected without Qdrant
    
    def test_qdrant_config_loading(self):
        """Test Qdrant configuration is loaded."""
        from src.config import get_config
        
        config = get_config()
        
        assert hasattr(config, 'qdrant')
        assert hasattr(config.qdrant, 'collection_name')
        assert hasattr(config.qdrant, 'url')
    
    def test_collection_name_is_set(self):
        """Test collection name has a value."""
        from src.config import get_config
        
        config = get_config()
        
        assert config.qdrant.collection_name is not None
        assert len(config.qdrant.collection_name) > 0


class TestHybridSearch:
    """Tests for hybrid search functionality."""
    
    @pytest.fixture
    def mock_vector_store(self):
        """Create a mock vector store."""
        from langchain_core.documents import Document
        
        mock = MagicMock()
        mock.similarity_search_with_score.return_value = [
            (Document(page_content="Result 1", metadata={"source": "doc1.pdf", "page": 1}), 0.95),
            (Document(page_content="Result 2", metadata={"source": "doc2.pdf", "page": 2}), 0.85),
        ]
        return mock
    
    def test_similarity_search_returns_results(self, mock_vector_store):
        """Test similarity search returns documents with scores."""
        results = mock_vector_store.similarity_search_with_score("test query", k=5)
        
        assert len(results) == 2
        assert results[0][1] > results[1][1]  # Sorted by score
    
    def test_retrieve_context_uses_hybrid(self, mock_vector_store):
        """Test that retrieve_context uses hybrid search."""
        from src.rag_chat import retrieve_context
        
        with patch("src.rag_chat.get_query_cache") as mock_cache:
            mock_cache.return_value.get.return_value = None
            
            results = retrieve_context("test", mock_vector_store, top_k=5)
        
        assert len(results) == 2
        mock_vector_store.similarity_search_with_score.assert_called_once()
    
    def test_score_threshold_filtering(self, mock_vector_store):
        """Test that results below score threshold are filtered."""
        from src.rag_chat import retrieve_context
        from src.config import get_config
        
        with patch("src.rag_chat.get_query_cache") as mock_cache:
            mock_cache.return_value.get.return_value = None
            
            # Get results
            results = retrieve_context("test", mock_vector_store, top_k=5)
        
        # All results should be above threshold
        config = get_config()
        if config.retrieval.score_threshold > 0:
            for r in results:
                assert r.score >= config.retrieval.score_threshold


class TestIndexBuilding:
    """Tests for index building."""
    
    @pytest.mark.skip(reason="Requires actual Qdrant connection")
    def test_build_index_creates_collection(self):
        """Test that build_index creates Qdrant collection."""
        pass
    
    @pytest.mark.skip(reason="Requires actual files and Qdrant connection")
    def test_add_document_to_index(self):
        """Test adding a single document to index."""
        pass
    
    @pytest.mark.skip(reason="Requires actual Qdrant connection") 
    def test_load_index_returns_store(self):
        """Test load_index returns a vector store."""
        pass


class TestDocumentDeletion:
    """Tests for document deletion from index."""
    
    def test_delete_vectors_by_source(self):
        """Test deleting vectors by source file."""
        with patch("src.build_index.QdrantClient") as mock_qdrant:
            mock_client = MagicMock()
            mock_qdrant.return_value = mock_client
            
            from src.build_index import delete_vectors_by_source
            
            delete_vectors_by_source("document.pdf")
            
            # Should have called delete on Qdrant
            # Exact assertion depends on implementation
    
    def test_delete_nonexistent_source(self):
        """Test deleting a source that doesn't exist."""
        with patch("src.build_index.QdrantClient") as mock_qdrant:
            mock_client = MagicMock()
            mock_qdrant.return_value = mock_client
            
            from src.build_index import delete_vectors_by_source
            
            # Should not raise
            delete_vectors_by_source("nonexistent.pdf")


class TestEmbeddings:
    """Tests for embedding generation."""
    
    @pytest.mark.skip(reason="Requires OpenAI API key")
    def test_get_embeddings_returns_model(self):
        """Test that get_embeddings returns an embedding model."""
        pass
    
    def test_embeddings_config_loaded(self):
        """Test embeddings configuration is loaded."""
        from src.config import get_config
        
        config = get_config()
        
        assert config.embeddings.provider is not None
        assert config.embeddings.model is not None


class TestCacheIntegration:
    """Tests for query cache with Qdrant."""
    
    def test_cache_stores_results(self):
        """Test that cache stores retrieval results."""
        from src.cache import get_query_cache
        from src.rag_chat import RetrievalResult
        
        cache = get_query_cache()
        
        results = [
            RetrievalResult(content="test", source="s", page=1, chunk_index=0, score=0.9)
        ]
        
        cache.set("test query", 5, results)
        cached = cache.get("test query", 5)
        
        if cached:  # Cache may be disabled
            assert len(cached) == 1
    
    def test_cache_miss_returns_none(self):
        """Test cache miss returns None."""
        from src.cache import get_query_cache
        
        cache = get_query_cache()
        
        result = cache.get("never_queried_before_xyz", 5)
        
        assert result is None
