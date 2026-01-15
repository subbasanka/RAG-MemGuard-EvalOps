"""Query routes for RAG Assistant API."""

import json
import time
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.dependencies import require_assistant
from src.exceptions import RAGException, ValidationError
from src.logging_config import get_logger
from src.rag_chat import RAGAssistant

logger = get_logger(__name__)

router = APIRouter(prefix="/query", tags=["Query"])


# --- Pydantic Models ---

class Source(BaseModel):
    content: str
    source: str
    page: int
    score: float
    citation: str


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="The user's question")
    top_k: int | None = Field(None, ge=1, le=20, description="Number of documents to retrieve")


class QueryResponse(BaseModel):
    answer: str
    query: str
    sources: List[Source]
    latency_ms: float


# --- Routes ---

# Lazy-loaded memory
_memory = None

def get_memory():
    global _memory
    if _memory is None:
        from src.memory import ConversationMemory
        _memory = ConversationMemory()
    return _memory


@router.post("", response_model=QueryResponse)
async def query(
    request: QueryRequest, 
    assistant: RAGAssistant = Depends(require_assistant),
    authorization: str | None = None  # Auth header injected by FastAPI
):
    """Query the RAG assistant with a question."""
    from fastapi import Header
    # Note: We don't put Header(None) in the signature above to avoid Pydantic validation issues 
    # if it's not strictly required by dependants, but we could. 
    # Ideally, we should use a dependency or read from request.
    pass

@router.post("", response_model=QueryResponse)
async def query(
    request: QueryRequest, 
    assistant: RAGAssistant = Depends(require_assistant),
    authorization: str | None = Header(None)
):
    """Query the RAG assistant with a question."""
    try:
        # 1. Answer the question
        response = assistant.ask(request.query, top_k=request.top_k)
        
        # 2. Persist to memory if user is authenticated
        if authorization:
            try:
                from src.auth import get_current_user
                user = await get_current_user(authorization)
                memory = get_memory()
                
                if memory.enabled and user:
                    # Find existing conversation or create new one
                    # For simplicity in this stateless UI, we'll try to find the "latest" one
                    conversations = memory.list_conversations(user.user_id, limit=1)
                    if conversations:
                        conversation_id = conversations[0].id
                    else:
                        conv = memory.create_conversation(user.user_id, title="New Conversation")
                        conversation_id = conv.id
                    
                    # Store User Query
                    memory.add_message(conversation_id, "user", request.query)
                    
                    # Store AI Response
                    sources_meta = [s.to_dict() for s in response.sources]
                    memory.add_message(conversation_id, "assistant", response.answer, sources=sources_meta)
                    
                    logger.info(f"Persisted chat interaction for user {user.user_id}")
            except Exception as e:
                logger.warning(f"Failed to persist chat history: {e}")
        
        sources_data = [
            Source(
                content=s.content,
                source=s.source,
                page=s.page,
                score=s.score,
                citation=s.citation
            ) for s in response.sources
        ]
        
        return QueryResponse(
            answer=response.answer,
            query=response.query,
            sources=sources_data,
            latency_ms=response.latency_ms
        )
        
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RAGException as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.exception("Query failed")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.post("/stream")
async def query_stream(
    request: QueryRequest, 
    assistant: RAGAssistant = Depends(require_assistant),
    authorization: str | None = Header(None)
):
    """Stream the RAG assistant response as Server-Sent Events."""
    
    async def generate():
        full_answer = ""
        sources_list = []
        
        try:
            async for data in assistant.ask_stream(request.query, top_k=request.top_k):
                # Accumulate answer for persistence
                if "chunk" in data:
                    full_answer += data["chunk"]
                if "sources" in data:
                    sources_list = data["sources"]
                
                yield f"data: {json.dumps(data)}\n\n"
            
            # Persist after streaming completes
            if authorization and full_answer:
                try:
                    from src.auth import get_current_user
                    user = await get_current_user(authorization)
                    memory = get_memory()
                    
                    if memory.enabled and user:
                        # Find or create conversation (same logic as sync)
                        conversations = memory.list_conversations(user.user_id, limit=1)
                        if conversations:
                            conversation_id = conversations[0].id
                        else:
                            conv = memory.create_conversation(user.user_id, title="New Conversation")
                            conversation_id = conv.id
                        
                        # Store User Query
                        memory.add_message(conversation_id, "user", request.query)
                        
                        # Store AI Response
                        memory.add_message(conversation_id, "assistant", full_answer, sources=sources_list)
                        
                        logger.info(f"Persisted streamed chat for user {user.user_id}")
                except Exception as e:
                    logger.warning(f"Failed to persist streamed chat: {e}")

        except ValidationError as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        except RAGException as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        except Exception as e:
            logger.exception("Streaming query failed")
            yield f"data: {json.dumps({'error': f'Internal error: {e}'})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )

