"""Qdrant index building and management for RAG Assistant.

Supports hybrid search combining dense (semantic) and sparse (BM25) vectors.
"""

import time
from pathlib import Path
from typing import List

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, SparseVectorParams, SparseIndexParams, PayloadSchemaType

from src.cache import get_embedding_cache, get_query_cache
from src.config import Config, get_config, get_project_root
from src.exceptions import EmbeddingError, IndexError, ErrorCode
from src.ingest import ingest_documents
from src.logging_config import get_logger, RequestLogger
from src.retry import retry_with_backoff

logger = get_logger(__name__)


class CachedEmbeddings(Embeddings):
    """Embeddings wrapper with caching support."""
    
    def __init__(
        self,
        base_embeddings: Embeddings,
        cache_enabled: bool = True,
        cache_dir: Path | None = None,
    ):
        self._base = base_embeddings
        self._cache_enabled = cache_enabled
        self._cache = get_embedding_cache(
            cache_dir=cache_dir,
            persist=cache_dir is not None,
        ) if cache_enabled else None
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of documents with caching."""
        if not self._cache_enabled or self._cache is None:
            return self._base.embed_documents(texts)
        
        results = []
        uncached_texts = []
        uncached_indices = []
        
        # Check cache for each text
        for i, text in enumerate(texts):
            cached = self._cache.get(text)
            if cached is not None:
                results.append((i, cached))
            else:
                uncached_texts.append(text)
                uncached_indices.append(i)
        
        # Embed uncached texts
        if uncached_texts:
            new_embeddings = self._base.embed_documents(uncached_texts)
            for idx, text, embedding in zip(uncached_indices, uncached_texts, new_embeddings):
                self._cache.set(text, embedding)
                results.append((idx, embedding))
        
        # Sort by original index
        results.sort(key=lambda x: x[0])
        return [emb for _, emb in results]
    
    def embed_query(self, text: str) -> List[float]:
        """Embed a query with caching."""
        if not self._cache_enabled or self._cache is None:
            return self._base.embed_query(text)
        
        cached = self._cache.get(text)
        if cached is not None:
            return cached
        
        embedding = self._base.embed_query(text)
        self._cache.set(text, embedding)
        return embedding


def get_embeddings(config: Config | None = None) -> Embeddings:
    """Get the configured embeddings model.
    
    Supports two providers:
    - sentence-transformers: Local embeddings using HuggingFace models (free)
    - openai: OpenAI embeddings API (requires OPENAI_API_KEY)
    
    Args:
        config: Configuration object. Uses default if None.
        
    Returns:
        Embeddings instance for the configured provider.
        
    Raises:
        EmbeddingError: If provider is unsupported or configuration is invalid.
    """
    if config is None:
        config = get_config()
    
    provider = config.embeddings.provider
    model = config.embeddings.model
    
    try:
        if provider == "sentence-transformers":
            from langchain_community.embeddings import HuggingFaceEmbeddings
            
            logger.info(
                "Initializing sentence-transformers embeddings",
                model=model,
            )
            
            base_embeddings = HuggingFaceEmbeddings(
                model_name=model,
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True},
            )
        
        elif provider == "openai":
            from langchain_openai import OpenAIEmbeddings
            
            config.validate_for_embeddings()
            
            logger.info(
                "Initializing OpenAI embeddings",
                model=model,
            )
            
            base_embeddings = OpenAIEmbeddings(
                model=model,
                openai_api_key=config.openai_api_key,
            )
        
        else:
            raise EmbeddingError(
                f"Unsupported embeddings provider: {provider}",
                code=ErrorCode.EMBEDDING_PROVIDER_ERROR,
                details={"provider": provider, "supported": ["sentence-transformers", "openai"]},
            )
        
        # Wrap with caching
        project_root = get_project_root()
        cache_dir = project_root / config.paths.cache_dir
        
        return CachedEmbeddings(
            base_embeddings=base_embeddings,
            cache_enabled=True,
            cache_dir=cache_dir,
        )
    
    except EmbeddingError:
        raise
    except Exception as e:
        raise EmbeddingError(
            f"Failed to initialize embeddings: {e}",
            code=ErrorCode.EMBEDDING_FAILED,
            cause=e,
        )


def get_qdrant_client(config: Config | None = None) -> QdrantClient:
    """Get Qdrant client instance.
    
    Args:
        config: Configuration object.
        
    Returns:
        QdrantClient instance.
    """
    if config is None:
        config = get_config()
    
    logger.info(
        "Connecting to Qdrant",
        url=config.qdrant.url,
        collection=config.qdrant.collection_name,
    )
    
    # Check if using cloud (has API key)
    if config.qdrant.api_key:
        return QdrantClient(
            url=config.qdrant.url,
            api_key=config.qdrant.api_key,
        )
    else:
        return QdrantClient(url=config.qdrant.url)


def get_vector_store(config: Config | None = None):
    """Get Qdrant vector store with hybrid search support.
    
    Args:
        config: Configuration object.
        
    Returns:
        QdrantVectorStore instance.
    """
    if config is None:
        config = get_config()
    
    from langchain_qdrant import QdrantVectorStore, FastEmbedSparse, RetrievalMode
    
    embeddings = get_embeddings(config)
    client = get_qdrant_client(config)
    
    # Configure retrieval mode based on hybrid setting
    if config.qdrant.use_hybrid:
        logger.info("Using hybrid search mode (dense + sparse vectors)")
        sparse_embeddings = FastEmbedSparse(model_name="Qdrant/bm25")
        retrieval_mode = RetrievalMode.HYBRID
    else:
        logger.info("Using dense-only search mode")
        sparse_embeddings = None
        retrieval_mode = RetrievalMode.DENSE
    
    return QdrantVectorStore(
        client=client,
        collection_name=config.qdrant.collection_name,
        embedding=embeddings,
        sparse_embedding=sparse_embeddings,
        retrieval_mode=retrieval_mode,
    )


@retry_with_backoff(max_attempts=3, min_wait=1.0, max_wait=30.0)
def build_index(
    chunks: List[Document],
    config: Config | None = None,
):
    """Build a Qdrant index from document chunks.
    
    Args:
        chunks: List of Document objects to index.
        config: Configuration object.
        
    Returns:
        QdrantVectorStore instance.
        
    Raises:
        IndexError: If index building fails.
    """
    if config is None:
        config = get_config()
    
    start_time = time.perf_counter()
    
    try:
        with RequestLogger(logger, "index_building", chunks=len(chunks)):
            from langchain_qdrant import QdrantVectorStore, FastEmbedSparse, RetrievalMode
            
            embeddings = get_embeddings(config)
            client = get_qdrant_client(config)
            
            # Delete existing collection if exists
            try:
                client.delete_collection(config.qdrant.collection_name)
                logger.info(f"Deleted existing collection: {config.qdrant.collection_name}")
            except Exception:
                pass  # Collection doesn't exist
            
            # Configure sparse embeddings for hybrid search
            if config.qdrant.use_hybrid:
                logger.info("Building hybrid index with dense + sparse vectors")
                sparse_embeddings = FastEmbedSparse(model_name="Qdrant/bm25")
                retrieval_mode = RetrievalMode.HYBRID
            else:
                sparse_embeddings = None
                retrieval_mode = RetrievalMode.DENSE
            
            # Create collection and add documents
            vector_store = QdrantVectorStore.from_documents(
                documents=chunks,
                embedding=embeddings,
                sparse_embedding=sparse_embeddings,
                url=config.qdrant.url,
                api_key=config.qdrant.api_key or None,
                collection_name=config.qdrant.collection_name,
                retrieval_mode=retrieval_mode,
            )
            
            # Log success
            duration = time.perf_counter() - start_time
            
            logger.info(
                "Qdrant index built successfully",
                chunks=len(chunks),
                collection=config.qdrant.collection_name,
                hybrid=config.qdrant.use_hybrid,
                duration_seconds=round(duration, 2),
            )
            
            return vector_store
    
    except Exception as e:
        raise IndexError(
            f"Failed to build Qdrant index: {e}",
            code=ErrorCode.INDEX_BUILD_FAILED,
            cause=e,
        )


def load_index(config: Config | None = None):
    """Load existing Qdrant index.
    
    Args:
        config: Configuration object.
        
    Returns:
        QdrantVectorStore instance.
        
    Raises:
        IndexError: If index doesn't exist or loading fails.
    """
    if config is None:
        config = get_config()
    
    try:
        client = get_qdrant_client(config)
        
        # Check if collection exists
        collections = client.get_collections().collections
        collection_names = [c.name for c in collections]
        
        if config.qdrant.collection_name not in collection_names:
            raise IndexError(
                f"Qdrant collection not found: {config.qdrant.collection_name}",
                code=ErrorCode.INDEX_NOT_FOUND,
                details={"collection": config.qdrant.collection_name},
            )
        
        logger.info(
            "Loading Qdrant index",
            collection=config.qdrant.collection_name,
        )
        
        vector_store = get_vector_store(config)
        
        logger.info("Qdrant index loaded successfully")
        return vector_store
    
    except IndexError:
        raise
    except Exception as e:
        raise IndexError(
            f"Failed to load Qdrant index: {e}",
            code=ErrorCode.INDEX_LOAD_FAILED,
            cause=e,
        )


def build_and_save_index(
    documents_dir: str | Path | None = None,
    config: Config | None = None,
):
    """Full pipeline: ingest documents and build Qdrant index.
    
    Args:
        documents_dir: Path to documents directory.
        config: Configuration object.
        
    Returns:
        QdrantVectorStore instance.
    """
    if config is None:
        config = get_config()
        
    project_root = get_project_root()
    if documents_dir is None:
        documents_dir = project_root / config.paths.documents_dir
    else:
        documents_dir = Path(documents_dir)
        
    # Ensure documents directory exists
    documents_dir.mkdir(parents=True, exist_ok=True)
    
    # --- Supabase Synchronization ---
    # Download documents from Supabase Storage to local documents_dir
    try:
        from src.memory import ConversationMemory
        
        # Initialize memory (wraps Supabase client)
        memory = ConversationMemory()
        
        if memory.enabled:
            logger.info("Syncing documents from Supabase Storage...")
            
            # Fetch all document metadata
            all_docs = memory.list_all_documents()
            logger.info(f"Found {len(all_docs)} documents in Supabase metadata")
            
            download_count = 0
            for doc in all_docs:
                # Determine local path
                # Use original filename if possible, otherwise use stored filename or ID
                safe_filename = doc.original_filename or doc.filename
                local_path = documents_dir / safe_filename
                
                # Check if file exists; if not, download it
                # NOTE: For now, we skip if it exists. Ideally, we'd check timestamps/hashes.
                if not local_path.exists():
                    logger.info(f"Downloading {safe_filename} from storage...")
                    
                    # Determine storage path
                    # storage_path might be stored in DB, otherwise construct it
                    # Format: {user_id}/{filename} or just {filename} depending on upload logic
                    storage_path = doc.storage_path
                    if not storage_path:
                        # Fallback construction (match upload.py logic)
                        storage_path = f"{doc.user_id}/{doc.filename}"
                    
                    file_content = memory.download_file(storage_path)
                    
                    if file_content:
                        with open(local_path, "wb") as f:
                            f.write(file_content)
                        download_count += 1
                        logger.info(f"Saved {safe_filename} to {local_path}")
                    else:
                        logger.warning(f"Failed to download content for {safe_filename}")
                else:
                    logger.debug(f"File {safe_filename} already exists locally")
            
            logger.info(f"Supabase sync complete. Downloaded {download_count} new files.")
        else:
            logger.warning("Supabase memory not enabled. Skipping sync.")
            
    except Exception as e:
        logger.error(f"Failed to sync documents from Supabase: {e}")
        # Continue execution? Or fail? 
        # For now, log and continue, assuming maybe local files are enough or it's a temp connection issue.
    
    logger.info(
        "Starting Qdrant index build pipeline",
        embeddings_provider=config.embeddings.provider,
        embeddings_model=config.embeddings.model,
        chunk_size=config.chunking.chunk_size,
        chunk_overlap=config.chunking.chunk_overlap,
        collection=config.qdrant.collection_name,
        hybrid=config.qdrant.use_hybrid,
    )
    
    # Ingest documents
    # Now that files are locally present, ingest_documents will find them
    chunks = ingest_documents(documents_dir, config=config)
    
    # Build index (automatically saves to Qdrant)
    vector_store = build_index(chunks, config)
    
    logger.info("Qdrant index build pipeline complete")
    
    return vector_store


def add_document_to_index(
    file_path: Path,
    config: Config | None = None,
):
    """Add a single document to the existing Qdrant index.
    
    Args:
        file_path: Path to the document file.
        config: Configuration object.
        
    Returns:
        QdrantVectorStore instance.
    """
    if config is None:
        config = get_config()
        
    from src.ingest import ingest_single_document
    from langchain_qdrant import QdrantVectorStore, FastEmbedSparse, RetrievalMode
    
    # Ingest only the new file
    chunks = ingest_single_document(file_path, config=config)
    
    if not chunks:
        logger.warning(f"No chunks to add for {file_path.name}")
        return None

    embeddings = get_embeddings(config)
    client = get_qdrant_client(config)
    
    # Configure sparse embeddings for hybrid search
    if config.qdrant.use_hybrid:
        sparse_embeddings = FastEmbedSparse(model_name="Qdrant/bm25")
        retrieval_mode = RetrievalMode.HYBRID
    else:
        sparse_embeddings = None
        retrieval_mode = RetrievalMode.DENSE
        
    # Get existing vector store wrapper
    vector_store = QdrantVectorStore(
        client=client,
        collection_name=config.qdrant.collection_name,
        embedding=embeddings,
        sparse_embedding=sparse_embeddings,
        retrieval_mode=retrieval_mode,
    )
    
    # Add documents (chunks) to the existing index
    vector_store.add_documents(chunks)
    
    logger.info(
        "Added document to index", 
        file=file_path.name,
        chunks=len(chunks)
    )
    
    return vector_store


def ensure_payload_index_exists(
    client: QdrantClient,
    collection_name: str,
    field_name: str = "metadata.source",
) -> None:
    """Ensure a payload index exists on the specified field.
    
    Qdrant Cloud requires payload indexes for filtering operations.
    This function creates the index if it doesn't exist.
    
    Args:
        client: Qdrant client instance.
        collection_name: Name of the collection.
        field_name: Field to create index on.
    """
    try:
        # Attempt to create the payload index
        # If it already exists, Qdrant will handle it gracefully
        client.create_payload_index(
            collection_name=collection_name,
            field_name=field_name,
            field_schema=PayloadSchemaType.KEYWORD,
        )
        logger.info(f"Created payload index on '{field_name}' for collection '{collection_name}'")
    except Exception as e:
        # Index might already exist, which is fine
        error_str = str(e).lower()
        if "already exists" in error_str or "already indexed" in error_str:
            logger.debug(f"Payload index on '{field_name}' already exists")
        else:
            logger.warning(f"Could not create payload index on '{field_name}': {e}")


def delete_vectors_by_source(
    source_filename: str,
    config: Config | None = None,
) -> int:
    """Delete all vectors associated with a source document from Qdrant.
    
    Args:
        source_filename: The filename/source to delete vectors for.
        config: Configuration object.
        
    Returns:
        Number of points deleted (approximate).
    """
    if config is None:
        config = get_config()
    
    try:
        from qdrant_client.models import Filter, FieldCondition, MatchValue
        
        client = get_qdrant_client(config)
        
        # Check if collection exists
        collections = client.get_collections().collections
        collection_names = [c.name for c in collections]
        
        if config.qdrant.collection_name not in collection_names:
            logger.warning(f"Collection {config.qdrant.collection_name} not found, nothing to delete")
            return 0
        
        # Ensure payload index exists for filtering (required by Qdrant Cloud)
        ensure_payload_index_exists(client, config.qdrant.collection_name, "metadata.source")
        
        # Delete all points where metadata.source matches the filename
        result = client.delete(
            collection_name=config.qdrant.collection_name,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="metadata.source",
                        match=MatchValue(value=source_filename),
                    )
                ]
            ),
        )
        
        logger.info(
            "Deleted vectors from Qdrant",
            source=source_filename,
            collection=config.qdrant.collection_name,
        )
        
        # Invalidate query cache to prevent stale results being returned
        query_cache = get_query_cache()
        query_cache.invalidate()
        logger.info("Query cache invalidated after vector deletion")
        
        return 1  # Return 1 to indicate success
        
    except Exception as e:
        logger.error(f"Failed to delete vectors for {source_filename}: {e}")
        raise


if __name__ == "__main__":
    import sys
    from src.logging_config import configure_logging
    
    configure_logging()
    
    try:
        build_and_save_index()
    except (IndexError, EmbeddingError) as e:
        logger.error(f"Index build failed: {e}")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        sys.exit(1)
