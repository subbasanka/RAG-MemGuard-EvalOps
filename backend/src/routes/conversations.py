"""Conversation API routes.

Provides endpoints for managing conversations and chat history.
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from src.auth import get_current_user, get_optional_user, ClerkUser
from src.memory import ConversationMemory, Conversation, Message

router = APIRouter(prefix="/conversations", tags=["conversations"])

# Initialize memory
memory = ConversationMemory()


class CreateConversationRequest(BaseModel):
    """Request to create a new conversation."""
    title: Optional[str] = None


class ConversationResponse(BaseModel):
    """Conversation response model."""
    id: str
    user_id: str
    title: Optional[str]
    created_at: str
    updated_at: str
    message_count: int = 0


class MessageResponse(BaseModel):
    """Message response model."""
    id: str
    role: str
    content: str
    sources: Optional[List[dict]] = None
    created_at: str


class ConversationWithMessagesResponse(BaseModel):
    """Conversation with full message history."""
    id: str
    user_id: str
    title: Optional[str]
    created_at: str
    updated_at: str
    messages: List[MessageResponse]


class UpdateTitleRequest(BaseModel):
    """Request to update conversation title."""
    title: str


@router.post("", response_model=ConversationResponse)
async def create_conversation(
    request: CreateConversationRequest,
    user: ClerkUser = Depends(get_current_user),
) -> ConversationResponse:
    """Create a new conversation."""
    if not memory.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Memory service not configured",
        )
    
    conversation = memory.create_conversation(user.user_id, request.title)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create conversation",
        )
    
    return ConversationResponse(
        id=conversation.id,
        user_id=conversation.user_id,
        title=conversation.title,
        created_at=conversation.created_at.isoformat(),
        updated_at=conversation.updated_at.isoformat(),
        message_count=0,
    )


@router.get("", response_model=List[ConversationResponse])
async def list_conversations(
    user: ClerkUser = Depends(get_current_user),
    limit: int = 50,
) -> List[ConversationResponse]:
    """List all conversations for the current user."""
    if not memory.enabled:
        return []
    
    conversations = memory.list_conversations(user.user_id, limit)
    
    return [
        ConversationResponse(
            id=conv.id,
            user_id=conv.user_id,
            title=conv.title,
            created_at=conv.created_at.isoformat(),
            updated_at=conv.updated_at.isoformat(),
            message_count=len(conv.messages),
        )
        for conv in conversations
    ]


@router.get("/{conversation_id}", response_model=ConversationWithMessagesResponse)
async def get_conversation(
    conversation_id: str,
    user: ClerkUser = Depends(get_current_user),
) -> ConversationWithMessagesResponse:
    """Get a conversation with its messages."""
    if not memory.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Memory service not configured",
        )
    
    conversation = memory.get_conversation(conversation_id, user.user_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    return ConversationWithMessagesResponse(
        id=conversation.id,
        user_id=conversation.user_id,
        title=conversation.title,
        created_at=conversation.created_at.isoformat(),
        updated_at=conversation.updated_at.isoformat(),
        messages=[
            MessageResponse(
                id=msg.id,
                role=msg.role,
                content=msg.content,
                sources=msg.sources,
                created_at=msg.created_at.isoformat(),
            )
            for msg in conversation.messages
        ],
    )


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    user: ClerkUser = Depends(get_current_user),
) -> dict:
    """Delete a conversation."""
    if not memory.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Memory service not configured",
        )
    
    success = memory.delete_conversation(conversation_id, user.user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found or already deleted",
        )
    
    return {"status": "success", "message": "Conversation deleted"}


@router.patch("/{conversation_id}/title")
async def update_conversation_title(
    conversation_id: str,
    request: UpdateTitleRequest,
    user: ClerkUser = Depends(get_current_user),
) -> dict:
    """Update conversation title."""
    if not memory.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Memory service not configured",
        )
    
    success = memory.update_title(conversation_id, user.user_id, request.title)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    return {"status": "success", "message": "Title updated"}


@router.get("/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_messages(
    conversation_id: str,
    user: ClerkUser = Depends(get_current_user),
    limit: int = 50,
) -> List[MessageResponse]:
    """Get messages from a conversation."""
    if not memory.enabled:
        return []
    
    # Verify ownership first
    conversation = memory.get_conversation(conversation_id, user.user_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    messages = memory.get_history(conversation_id, limit)
    
    return [
        MessageResponse(
            id=msg.id,
            role=msg.role,
            content=msg.content,
            sources=msg.sources,
            created_at=msg.created_at.isoformat(),
        )
        for msg in messages
    ]
