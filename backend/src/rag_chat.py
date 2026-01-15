"""RAG Chat module for retrieval-augmented question answering.

Uses OpenRouter for LLM inference and Qdrant for hybrid document retrieval.
"""

import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from langchain_core.documents import Document
from langchain_openai import ChatOpenAI

from src.build_index import load_index, get_vector_store
from src.cache import get_query_cache
from src.config import Config, get_config, get_project_root
from src.exceptions import LLMError, RetrievalError, ErrorCode
from src.guardrails import GuardrailsManager, GuardrailsConfig, GuardrailAction
from src.logging_config import get_logger, configure_logging, RequestLogger
from src.retry import with_circuit_breaker, retry_with_backoff
from src.validation import validate_query

logger = get_logger(__name__)


@dataclass
class RetrievalResult:
    """Container for a single retrieval result."""
    
    content: str
    source: str
    page: int
    chunk_index: int
    score: float
    
    @property
    def citation(self) -> str:
        """Generate citation string."""
        return f"[source:{self.source}#page{self.page}|chunk{self.chunk_index}]"
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "content": self.content,
            "source": self.source,
            "page": self.page,
            "chunk_index": self.chunk_index,
            "score": self.score,
            "citation": self.citation,
        }
    
    def __str__(self) -> str:
        return f"{self.citation}: {self.content[:100]}..."


@dataclass
class RAGResponse:
    """Container for RAG response with answer and sources."""
    
    answer: str
    sources: List[RetrievalResult]
    query: str
    latency_ms: float = 0.0
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "answer": self.answer,
            "query": self.query,
            "sources": [s.to_dict() for s in self.sources],
            "latency_ms": self.latency_ms,
        }


def get_llm(config: Config | None = None) -> ChatOpenAI:
    """Initialize OpenRouter LLM client.
    
    Uses OpenAI-compatible API with OpenRouter endpoint.
    
    Args:
        config: Configuration object.
        
    Returns:
        ChatOpenAI instance configured for OpenRouter.
        
    Raises:
        LLMError: If API key is not configured.
    """
    if config is None:
        config = get_config()
    
    try:
        config.validate_for_chat()
    except Exception as e:
        raise LLMError(
            "OpenRouter API key not configured",
            code=ErrorCode.API_KEY_MISSING,
            cause=e,
        )
    
    return ChatOpenAI(
        model=config.llm.model_name,
        openai_api_key=config.openrouter_api_key,
        openai_api_base="https://openrouter.ai/api/v1",
        default_headers={
            "HTTP-Referer": "http://localhost",
            "X-Title": "RAG Assistant",
        },
        temperature=config.llm.temperature,
        max_tokens=config.llm.max_tokens,
        request_timeout=config.llm.timeout,
    )


def retrieve_context(
    query: str,
    vector_store,
    top_k: int | None = None,
    config: Config | None = None,
    use_cache: bool = True,
) -> List[RetrievalResult]:
    """Retrieve relevant document chunks for a query using Qdrant hybrid search.
    
    Args:
        query: User question.
        vector_store: Qdrant vector store.
        top_k: Number of chunks to retrieve.
        config: Configuration object.
        use_cache: Whether to use query cache.
        
    Returns:
        List of RetrievalResult objects with retrieved chunks.
        
    Raises:
        RetrievalError: If retrieval fails.
    """
    if config is None:
        config = get_config()
    
    if top_k is None:
        top_k = config.retrieval.top_k
    
    start_time = time.perf_counter()
    
    try:
        # Check cache
        if use_cache:
            cache = get_query_cache()
            cached = cache.get(query, top_k)
            if cached is not None:
                logger.debug("Query cache hit", query=query[:50])
                return cached
        
        # Use similarity search with scores (works with both dense and hybrid)
        results: List[Tuple[Document, float]] = vector_store.similarity_search_with_score(
            query, k=top_k
        )
        
        retrieval_results = []
        for doc, score in results:
            # Apply score threshold
            if score > config.retrieval.score_threshold or config.retrieval.score_threshold == 0:
                result = RetrievalResult(
                    content=doc.page_content,
                    source=doc.metadata.get("source", "unknown"),
                    page=doc.metadata.get("page", 1),
                    chunk_index=doc.metadata.get("chunk_index", 0),
                    score=float(score),
                )
                retrieval_results.append(result)
        
        # Update cache
        if use_cache:
            cache.set(query, top_k, retrieval_results)
        
        duration = time.perf_counter() - start_time
        
        logger.info(
            "Hybrid retrieval complete",
            query=query[:50],
            results=len(retrieval_results),
            duration_ms=round(duration * 1000, 2),
        )
        
        return retrieval_results
    
    except Exception as e:
        raise RetrievalError(
            f"Failed to retrieve documents: {e}",
            code=ErrorCode.RETRIEVAL_FAILED,
            cause=e,
        )


def build_prompt(query: str, sources: List[RetrievalResult]) -> str:
    """Build the prompt for the LLM with context and instructions.
    
    Args:
        query: User question.
        sources: Retrieved document chunks.
        
    Returns:
        Formatted prompt string.
    """
    if not sources:
        return f"""You are a helpful assistant. The user asked: "{query}"

No relevant documents were found in the knowledge base. 
- If this is a general question or greeting (e.g. "hi", "hello", "help"), answer it helpfully and politely.
- If this is a specific question about the documents or project that you cannot answer without context, say: "I don't find any relevant information in your uploaded documents to answer that."
"""
    
    # Build context section with citations
    context_parts = []
    for i, source in enumerate(sources, 1):
        citation = source.citation
        context_parts.append(f"[{i}] {citation}\n{source.content}")
    
    context = "\n\n---\n\n".join(context_parts)
    
    return f"""You are a helpful assistant that answers questions based on the provided document context.

IMPORTANT RULES:
1. PRIMARY GOAL: Use information from the provided context to answer the question.
2. CITATIONS: Include citations in your answer using this format: [source:filename#page|chunk]
3. MISSING CONTEXT: If the context doesn't contain enough information to answer the specific question, you may say "I don't know based on the provided documents," BUT you are allowed to handle general greetings and conversational pleasantries (like "Hello", "Thanks") normally.
4. HONESTY: NEVER fabricate citations or facts.

CONTEXT:
{context}

USER QUESTION: {query}

Output Structure: 
- Provide a clear, well-cited answer based on the context above.
- If the question is a generic greeting, answer politely without forcing a context check.
- Format your response using bullet points, tables, and headers as necessary."""



@with_circuit_breaker("openrouter", failure_threshold=5, recovery_timeout=60.0)
@retry_with_backoff(max_attempts=3, min_wait=1.0, max_wait=30.0)
def call_llm(prompt: str, llm: ChatOpenAI, model_name: str) -> str:
    """Call the LLM with retry and circuit breaker protection.
    
    Args:
        prompt: Formatted prompt.
        llm: LLM instance.
        model_name: Model name for logging.
        
    Returns:
        LLM response content.
        
    Raises:
        LLMError: If LLM call fails after retries.
    """
    start_time = time.perf_counter()
    
    try:
        response = llm.invoke(prompt)
        return response.content
    
    except Exception as e:
        raise LLMError(
            f"LLM request failed: {e}",
            code=ErrorCode.LLM_REQUEST_FAILED,
            cause=e,
        )


async def stream_llm(prompt: str, llm: ChatOpenAI, model_name: str):
    """Stream LLM response tokens.
    
    Args:
        prompt: Formatted prompt.
        llm: LLM instance.
        model_name: Model name for logging.
        
    Yields:
        String chunks as they're generated.
        
    Raises:
        LLMError: If LLM streaming fails.
    """
    try:
        async for chunk in llm.astream(prompt):
            if chunk.content:
                yield chunk.content
    
    except Exception as e:
        raise LLMError(
            f"LLM streaming failed: {e}",
            code=ErrorCode.LLM_REQUEST_FAILED,
            cause=e,
        )


def generate_answer(
    query: str,
    sources: List[RetrievalResult],
    llm: ChatOpenAI,
    config: Config | None = None,
) -> RAGResponse:
    """Generate an answer using the LLM with retrieved context.
    
    Args:
        query: User question.
        sources: Retrieved document chunks.
        llm: LLM instance.
        config: Configuration object.
        
    Returns:
        RAGResponse with answer and sources.
    """
    if config is None:
        config = get_config()
    
    start_time = time.perf_counter()
    
    # Build prompt
    prompt = build_prompt(query, sources)
    
    # Generate response
    answer = call_llm(prompt, llm, config.llm.model_name)
    
    latency_ms = (time.perf_counter() - start_time) * 1000
    
    logger.info(
        "Answer generated",
        query=query[:50],
        sources=len(sources),
        answer_length=len(answer),
        latency_ms=round(latency_ms, 2),
    )
    
    return RAGResponse(
        answer=answer,
        sources=sources,
        query=query,
        latency_ms=latency_ms,
    )


class RAGAssistant:
    """Main RAG Assistant class for interactive question answering with hybrid search."""
    
    def __init__(
        self,
        config: Config | None = None,
    ):
        """Initialize the RAG Assistant.
        
        Args:
            config: Configuration object.
        """
        self.config = config or get_config()
        self.project_root = get_project_root()
        
        # Configure logging if not already done
        configure_logging(
            log_dir=self.project_root / self.config.paths.logs_dir,
            log_level=self.config.logging.level,
            json_format=self.config.logging.json_format,
        )
        
        logger.info(
            "Initializing RAG Assistant with Qdrant",
            collection=self.config.qdrant.collection_name,
            hybrid=self.config.qdrant.use_hybrid,
        )
        
        # Load components
        self.vector_store = load_index(self.config)
        self.llm = get_llm(self.config)
        
        # Initialize guardrails
        guardrails_config = GuardrailsConfig(
            enabled=self.config.guardrails.enabled,
            block_prompt_injection=self.config.guardrails.block_prompt_injection,
            detect_pii_input=self.config.guardrails.detect_pii_input,
            block_toxic_input=self.config.guardrails.block_toxic_input,
            check_hallucination=self.config.guardrails.check_hallucination,
            redact_pii_output=self.config.guardrails.redact_pii_output,
            block_toxic_output=self.config.guardrails.block_toxic_output,
            toxicity_threshold=self.config.guardrails.toxicity_threshold,
            prompt_injection_threshold=self.config.guardrails.prompt_injection_threshold,
        )
        self.guardrails = GuardrailsManager(guardrails_config)
        
        logger.info(
            "RAG Assistant ready (Qdrant hybrid search)",
            guardrails_enabled=self.config.guardrails.enabled,
        )
    
    def ask(
        self,
        query: str,
        top_k: int | None = None,
        use_cache: bool = True,
    ) -> RAGResponse:
        """Ask a question and get an answer with sources.
        
        Args:
            query: User question.
            top_k: Number of chunks to retrieve.
            use_cache: Whether to use query caching.
            
        Returns:
            RAGResponse with answer and sources.
        """
        start_time = time.perf_counter()
        
        try:
            # Validate and sanitize query
            query = validate_query(query)
            
            # Run input guardrails
            input_result = self.guardrails.validate_input(query)
            if not input_result.passed and input_result.action == GuardrailAction.BLOCK:
                # Return blocked response
                latency_ms = (time.perf_counter() - start_time) * 1000
                return RAGResponse(
                    answer=f"⚠️ Query blocked: {input_result.reason}",
                    sources=[],
                    query=query,
                    latency_ms=latency_ms,
                )
            
            with RequestLogger(logger, "query", query=query[:50]):
                # Retrieve relevant chunks using hybrid search
                sources = retrieve_context(
                    query,
                    self.vector_store,
                    top_k=top_k,
                    config=self.config,
                    use_cache=use_cache,
                )
                
                # Generate answer
                response = generate_answer(
                    query, sources, self.llm, self.config
                )
                
                # Run output guardrails
                output_result = self.guardrails.validate_output(
                    response.answer,
                    [s.to_dict() for s in sources],
                )
                
                # Apply filtered content if PII was redacted
                if output_result.filtered_content:
                    response = RAGResponse(
                        answer=output_result.filtered_content,
                        sources=response.sources,
                        query=response.query,
                        latency_ms=response.latency_ms,
                    )
                
                # Add warnings to response if any
                if output_result.details.get("warnings"):
                    warnings_text = "\n\n⚠️ " + " | ".join(output_result.details["warnings"])
                    response = RAGResponse(
                        answer=response.answer + warnings_text,
                        sources=response.sources,
                        query=response.query,
                        latency_ms=response.latency_ms,
                    )
            
            return response
        
        except Exception as e:
            raise
    
    async def ask_stream(
        self,
        query: str,
        top_k: int | None = None,
        use_cache: bool = True,
    ):
        """Ask a question and stream the answer with sources.
        
        Args:
            query: User question.
            top_k: Number of chunks to retrieve.
            use_cache: Whether to use query caching.
            
        Yields:
            Dict with either 'chunk' (str) for content or 'sources' (list) at the end.
        """
        start_time = time.perf_counter()
        
        try:
            # Validate and sanitize query
            query = validate_query(query)
            
            # Run input guardrails
            input_result = self.guardrails.validate_input(query)
            if not input_result.passed and input_result.action == GuardrailAction.BLOCK:
                # Return blocked response
                yield {"chunk": f"⚠️ Query blocked: {input_result.reason}"}
                latency_ms = (time.perf_counter() - start_time) * 1000
                yield {
                    "sources": [],
                    "latency_ms": latency_ms,
                    "done": True,
                    "blocked": True,
                    "guardrail": input_result.to_dict(),
                }
                return
            
            # Retrieve relevant chunks using hybrid search (sync operation)
            sources = retrieve_context(
                query,
                self.vector_store,
                top_k=top_k,
                config=self.config,
                use_cache=use_cache,
            )
            
            # Build prompt
            prompt = build_prompt(query, sources)
            
            # Collect full response for output guardrails (buffer before sending)
            full_response = ""
            
            # Stream and buffer the answer
            async for chunk in stream_llm(prompt, self.llm, self.config.llm.model_name):
                full_response += chunk
                # Note: We intentionally buffer and don't stream here
                # because we need to run output guardrails (PII redaction) first
            
            # Run output guardrails on complete response BEFORE sending to client
            output_result = self.guardrails.validate_output(
                full_response,
                [s.to_dict() for s in sources],
            )
            
            # Use redacted content if PII was found, otherwise use original
            final_response = output_result.filtered_content or full_response
            
            # Send the (potentially redacted) response
            yield {"chunk": final_response}
            
            # Send warnings if any
            warnings = output_result.details.get("warnings", [])
            if warnings:
                yield {"chunk": "\n\n⚠️ " + " | ".join(warnings)}
            
            # Notify if PII was redacted
            if output_result.filtered_content:
                yield {"chunk": "\n\n🔒 Some sensitive information was automatically redacted for your protection."}
            
            # Send sources at the end
            latency_ms = (time.perf_counter() - start_time) * 1000
            yield {
                "sources": [s.to_dict() for s in sources],
                "latency_ms": latency_ms,
                "done": True,
                "guardrails": {
                    "input": input_result.to_dict(),
                    "output": output_result.to_dict(),
                },
            }
            
            logger.info(
                "Streaming answer complete",
                query=query[:50],
                sources=len(sources),
                latency_ms=round(latency_ms, 2),
                pii_redacted=bool(output_result.filtered_content),
            )
            
        except Exception as e:
            yield {"error": str(e)}
            raise
    
    def format_response(self, response: RAGResponse) -> str:
        """Format response for display.
        
        Args:
            response: RAGResponse object.
            
        Returns:
            Formatted string for display.
        """
        output_parts = [
            "\n" + "=" * 60,
            "ANSWER:",
            response.answer,
            "\n" + "-" * 60,
            f"SOURCES (latency: {response.latency_ms:.0f}ms):",
        ]
        
        for i, source in enumerate(response.sources, 1):
            output_parts.append(
                f"  [{i}] {source.citation} (similarity: {source.score:.4f})"
            )
        
        output_parts.append("=" * 60)
        
        return "\n".join(output_parts)
    
    def health_check(self) -> dict:
        """Perform health check.
        
        Returns:
            Health status dictionary.
        """
        return {
            "status": "healthy",
            "model": self.config.llm.model_name,
            "embeddings": f"{self.config.embeddings.provider}/{self.config.embeddings.model}",
            "vector_store": "qdrant",
            "collection": self.config.qdrant.collection_name,
            "hybrid_search": self.config.qdrant.use_hybrid,
            "index_loaded": self.vector_store is not None,
        }


def run_cli():
    """Run the interactive CLI chat loop."""
    configure_logging()
    
    print("=" * 60)
    print("RAG Assistant - Interactive Chat (Qdrant Hybrid Search)")
    print("=" * 60)
    print("Type 'quit' or 'exit' to end the session.")
    print("Type 'sources' to show sources from last answer.")
    print("Type 'health' to check system status.")
    print("=" * 60 + "\n")
    
    try:
        assistant = RAGAssistant()
    except Exception as e:
        logger.error(f"Failed to initialize assistant: {e}")
        print(f"\nError: {e}")
        return
    
    last_response: RAGResponse | None = None
    
    while True:
        try:
            query = input("\nYou: ").strip()
            
            if not query:
                continue
            
            if query.lower() in ("quit", "exit"):
                print("\nGoodbye!")
                break
            
            if query.lower() == "health":
                health = assistant.health_check()
                print("\nSystem Status:")
                for key, value in health.items():
                    print(f"  {key}: {value}")
                continue
            
            if query.lower() == "sources" and last_response:
                print("\nSources from last answer:")
                for i, source in enumerate(last_response.sources, 1):
                    print(f"\n[{i}] {source.citation}")
                    print(f"    Score: {source.score:.4f}")
                    print(f"    Content: {source.content[:200]}...")
                continue
            
            # Get answer
            response = assistant.ask(query)
            last_response = response
            
            # Display formatted response
            print(assistant.format_response(response))
            
        except KeyboardInterrupt:
            print("\n\nInterrupted. Goodbye!")
            break
        except Exception as e:
            logger.error(f"Query error: {e}")
            print(f"\nError: {e}")
            continue


if __name__ == "__main__":
    run_cli()
