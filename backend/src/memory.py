"""Conversation memory module using Supabase.

Provides persistent storage for conversations and messages.
"""

import os
from typing import Optional, List
from datetime import datetime
from functools import lru_cache
import uuid

from supabase import create_client, Client
from pydantic import BaseModel, Field

from src.logging_config import get_logger

logger = get_logger(__name__)


class Message(BaseModel):
    """A single message in a conversation."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    conversation_id: str
    role: str  # 'user' or 'assistant'
    content: str
    sources: Optional[List[dict]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Conversation(BaseModel):
    """A conversation with its messages."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    messages: List[Message] = Field(default_factory=list)


class UserDocument(BaseModel):
    """A document uploaded by a user."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    filename: str
    original_filename: str
    file_size: Optional[int] = None
    file_type: Optional[str] = None
    storage_path: Optional[str] = None
    indexed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# Module-level cache for Supabase client
_supabase_client: Optional[Client] = None
_supabase_initialized: bool = False


def get_supabase_client() -> Optional[Client]:
    """Get Supabase client (lazy initialization)."""
    global _supabase_client, _supabase_initialized
    
    if _supabase_initialized:
        return _supabase_client
    
    url = os.getenv("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_KEY", "")
    
    if not url or not key:
        logger.warning("Supabase not configured (missing SUPABASE_URL or SUPABASE_KEY)")
        _supabase_client = None
    else:
        _supabase_client = create_client(url, key)
        logger.info("Supabase client initialized", url=url[:30] + "...")
    
    _supabase_initialized = True
    return _supabase_client


# Storage bucket for user documents
DOCUMENTS_BUCKET = "documents"


class ConversationMemory:
    """Manages conversation history and document storage with Supabase."""
    
    def __init__(self):
        self.client = get_supabase_client()
        self.enabled = self.client is not None
        self.bucket = DOCUMENTS_BUCKET
        
        if self.enabled:
            logger.info("ConversationMemory initialized with Supabase")
        else:
            logger.warning("ConversationMemory disabled (Supabase not configured)")
    
    def create_conversation(self, user_id: str, title: Optional[str] = None) -> Optional[Conversation]:
        """Create a new conversation for a user."""
        if not self.enabled:
            return None
        
        conversation_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        try:
            result = self.client.table("conversations").insert({
                "id": conversation_id,
                "user_id": user_id,
                "title": title or "New Conversation",
                "created_at": now,
                "updated_at": now,
            }).execute()
            
            if result.data:
                logger.info("Created conversation", conversation_id=conversation_id, user_id=user_id)
                return Conversation(
                    id=conversation_id,
                    user_id=user_id,
                    title=title or "New Conversation",
                    created_at=datetime.fromisoformat(now),
                    updated_at=datetime.fromisoformat(now),
                )
            return None
        except Exception as e:
            logger.error("Failed to create conversation", error=str(e))
            return None
    
    def get_conversation(self, conversation_id: str, user_id: str) -> Optional[Conversation]:
        """Get a conversation with its messages."""
        if not self.enabled:
            return None
        
        try:
            # Get conversation
            conv_result = self.client.table("conversations").select("*").eq(
                "id", conversation_id
            ).eq("user_id", user_id).single().execute()
            
            if not conv_result.data:
                return None
            
            # Get messages
            msg_result = self.client.table("messages").select("*").eq(
                "conversation_id", conversation_id
            ).order("created_at").execute()
            
            messages = [
                Message(
                    id=m["id"],
                    conversation_id=m["conversation_id"],
                    role=m["role"],
                    content=m["content"],
                    sources=m.get("sources"),
                    created_at=datetime.fromisoformat(m["created_at"].replace("Z", "+00:00")),
                )
                for m in (msg_result.data or [])
            ]
            
            conv = conv_result.data
            return Conversation(
                id=conv["id"],
                user_id=conv["user_id"],
                title=conv.get("title"),
                created_at=datetime.fromisoformat(conv["created_at"].replace("Z", "+00:00")),
                updated_at=datetime.fromisoformat(conv["updated_at"].replace("Z", "+00:00")),
                messages=messages,
            )
        except Exception as e:
            logger.error("Failed to get conversation", error=str(e), conversation_id=conversation_id)
            return None
    
    def list_conversations(self, user_id: str, limit: int = 50) -> List[Conversation]:
        """List all conversations for a user."""
        if not self.enabled:
            return []
        
        try:
            result = self.client.table("conversations").select("*").eq(
                "user_id", user_id
            ).order("updated_at", desc=True).limit(limit).execute()
            
            return [
                Conversation(
                    id=c["id"],
                    user_id=c["user_id"],
                    title=c.get("title"),
                    created_at=datetime.fromisoformat(c["created_at"].replace("Z", "+00:00")),
                    updated_at=datetime.fromisoformat(c["updated_at"].replace("Z", "+00:00")),
                )
                for c in (result.data or [])
            ]
        except Exception as e:
            logger.error("Failed to list conversations", error=str(e), user_id=user_id)
            return []
    
    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        sources: Optional[List[dict]] = None,
    ) -> Optional[Message]:
        """Add a message to a conversation."""
        if not self.enabled:
            return None
        
        message_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        try:
            # Insert message
            result = self.client.table("messages").insert({
                "id": message_id,
                "conversation_id": conversation_id,
                "role": role,
                "content": content,
                "sources": sources,
                "created_at": now,
            }).execute()
            
            # Update conversation timestamp
            self.client.table("conversations").update({
                "updated_at": now,
            }).eq("id", conversation_id).execute()
            
            if result.data:
                return Message(
                    id=message_id,
                    conversation_id=conversation_id,
                    role=role,
                    content=content,
                    sources=sources,
                    created_at=datetime.fromisoformat(now),
                )
            return None
        except Exception as e:
            logger.error("Failed to add message", error=str(e), conversation_id=conversation_id)
            return None
    
    def get_history(self, conversation_id: str, limit: int = 10) -> List[Message]:
        """Get recent messages from a conversation for context."""
        if not self.enabled:
            return []
        
        try:
            result = self.client.table("messages").select("*").eq(
                "conversation_id", conversation_id
            ).order("created_at", desc=True).limit(limit).execute()
            
            messages = [
                Message(
                    id=m["id"],
                    conversation_id=m["conversation_id"],
                    role=m["role"],
                    content=m["content"],
                    sources=m.get("sources"),
                    created_at=datetime.fromisoformat(m["created_at"].replace("Z", "+00:00")),
                )
                for m in (result.data or [])
            ]
            
            # Return in chronological order
            return list(reversed(messages))
        except Exception as e:
            logger.error("Failed to get history", error=str(e), conversation_id=conversation_id)
            return []
    
    def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        """Delete a conversation and its messages."""
        if not self.enabled:
            return False
        
        try:
            # Verify ownership
            conv = self.client.table("conversations").select("id").eq(
                "id", conversation_id
            ).eq("user_id", user_id).single().execute()
            
            if not conv.data:
                return False
            
            # Delete messages first (foreign key)
            self.client.table("messages").delete().eq(
                "conversation_id", conversation_id
            ).execute()
            
            # Delete conversation
            self.client.table("conversations").delete().eq(
                "id", conversation_id
            ).execute()
            
            logger.info("Deleted conversation", conversation_id=conversation_id)
            return True
        except Exception as e:
            logger.error("Failed to delete conversation", error=str(e), conversation_id=conversation_id)
            return False
    
    def update_title(self, conversation_id: str, user_id: str, title: str) -> bool:
        """Update conversation title."""
        if not self.enabled:
            return False
        
        try:
            result = self.client.table("conversations").update({
                "title": title,
                "updated_at": datetime.utcnow().isoformat(),
            }).eq("id", conversation_id).eq("user_id", user_id).execute()
            
            return bool(result.data)
        except Exception as e:
            logger.error("Failed to update title", error=str(e), conversation_id=conversation_id)
            return False
    
    # --- Document Methods ---
    
    def add_document(
        self,
        user_id: str,
        filename: str,
        original_filename: str,
        file_size: Optional[int] = None,
        file_type: Optional[str] = None,
        storage_path: Optional[str] = None,
    ) -> Optional[UserDocument]:
        """Add a document record for a user."""
        if not self.enabled:
            return None
        
        doc_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        try:
            result = self.client.table("user_documents").insert({
                "id": doc_id,
                "user_id": user_id,
                "filename": filename,
                "original_filename": original_filename,
                "file_size": file_size,
                "file_type": file_type,
                "storage_path": storage_path,
                "indexed": False,
                "created_at": now,
                "updated_at": now,
            }).execute()
            
            if result.data:
                logger.info("Added document", doc_id=doc_id, filename=filename, user_id=user_id)
                return UserDocument(
                    id=doc_id,
                    user_id=user_id,
                    filename=filename,
                    original_filename=original_filename,
                    file_size=file_size,
                    file_type=file_type,
                    storage_path=storage_path,
                    indexed=False,
                    created_at=datetime.fromisoformat(now),
                    updated_at=datetime.fromisoformat(now),
                )
            return None
        except Exception as e:
            logger.error("Failed to add document", error=str(e), filename=filename)
            return None
    
    def list_documents(self, user_id: str, limit: int = 100) -> List[UserDocument]:
        """List all documents for a user."""
        if not self.enabled:
            return []
        
        try:
            result = self.client.table("user_documents").select("*").eq(
                "user_id", user_id
            ).order("created_at", desc=True).limit(limit).execute()
            
            return [
                UserDocument(
                    id=d["id"],
                    user_id=d["user_id"],
                    filename=d["filename"],
                    original_filename=d["original_filename"],
                    file_size=d.get("file_size"),
                    file_type=d.get("file_type"),
                    storage_path=d.get("storage_path"),
                    indexed=d.get("indexed", False),
                    created_at=datetime.fromisoformat(d["created_at"].replace("Z", "+00:00")),
                    updated_at=datetime.fromisoformat(d["updated_at"].replace("Z", "+00:00")),
                )
                for d in (result.data or [])
            ]
        except Exception as e:
            logger.error("Failed to list documents", error=str(e), user_id=user_id)
            return []

    def list_all_documents(self) -> List[UserDocument]:
        """List ALL documents in the system (for indexing)."""
        if not self.enabled:
            return []
        
        try:
            # Fetch all documents, ordered by creation
            result = self.client.table("user_documents").select("*").order("created_at", desc=True).execute()
            
            return [
                UserDocument(
                    id=d["id"],
                    user_id=d["user_id"],
                    filename=d["filename"],
                    original_filename=d["original_filename"],
                    file_size=d.get("file_size"),
                    file_type=d.get("file_type"),
                    storage_path=d.get("storage_path"),
                    indexed=d.get("indexed", False),
                    created_at=datetime.fromisoformat(d["created_at"].replace("Z", "+00:00")),
                    updated_at=datetime.fromisoformat(d["updated_at"].replace("Z", "+00:00")),
                )
                for d in (result.data or [])
            ]
        except Exception as e:
            logger.error("Failed to list all documents", error=str(e))
            return []
    
    def get_document(self, doc_id: str, user_id: str) -> Optional[UserDocument]:
        """Get a document by ID."""
        if not self.enabled:
            return None
        
        try:
            result = self.client.table("user_documents").select("*").eq(
                "id", doc_id
            ).eq("user_id", user_id).single().execute()
            
            if not result.data:
                return None
            
            d = result.data
            return UserDocument(
                id=d["id"],
                user_id=d["user_id"],
                filename=d["filename"],
                original_filename=d["original_filename"],
                file_size=d.get("file_size"),
                file_type=d.get("file_type"),
                storage_path=d.get("storage_path"),
                indexed=d.get("indexed", False),
                created_at=datetime.fromisoformat(d["created_at"].replace("Z", "+00:00")),
                updated_at=datetime.fromisoformat(d["updated_at"].replace("Z", "+00:00")),
            )
        except Exception as e:
            logger.error("Failed to get document", error=str(e), doc_id=doc_id)
            return None
    
    def delete_document(self, doc_id: str, user_id: str) -> bool:
        """Delete a document record."""
        if not self.enabled:
            return False
        
        try:
            # Verify ownership first
            result = self.client.table("user_documents").delete().eq(
                "id", doc_id
            ).eq("user_id", user_id).execute()
            
            if result.data:
                logger.info("Deleted document", doc_id=doc_id)
                return True
            return False
        except Exception as e:
            logger.error("Failed to delete document", error=str(e), doc_id=doc_id)
            return False
    
    def update_document_indexed(self, doc_id: str, indexed: bool = True) -> bool:
        """Mark a document as indexed."""
        if not self.enabled:
            return False
        
        try:
            result = self.client.table("user_documents").update({
                "indexed": indexed,
                "updated_at": datetime.utcnow().isoformat(),
            }).eq("id", doc_id).execute()
            
            return bool(result.data)
        except Exception as e:
            logger.error("Failed to update document indexed status", error=str(e), doc_id=doc_id)
            return False
    
    # --- Storage Methods (Supabase Storage / S3-compatible) ---
    
    def upload_file(self, user_id: str, filename: str, file_content: bytes, content_type: str = "application/octet-stream") -> Optional[str]:
        """Upload a file to Supabase Storage.
        
        Args:
            user_id: User ID for organizing files
            filename: Name of the file
            file_content: File content as bytes
            content_type: MIME type of the file
            
        Returns:
            Storage path if successful, None otherwise
        """
        if not self.enabled:
            return None
        
        # Create storage path: {user_id}/{filename}
        storage_path = f"{user_id}/{filename}"
        
        try:
            # Upload to Supabase Storage
            result = self.client.storage.from_(self.bucket).upload(
                path=storage_path,
                file=file_content,
                file_options={"content-type": content_type}
            )
            
            logger.info("File uploaded to storage", storage_path=storage_path)
            return storage_path
        except Exception as e:
            # If file already exists, try to update it
            if "Duplicate" in str(e) or "already exists" in str(e).lower():
                try:
                    self.client.storage.from_(self.bucket).update(
                        path=storage_path,
                        file=file_content,
                        file_options={"content-type": content_type}
                    )
                    logger.info("File updated in storage", storage_path=storage_path)
                    return storage_path
                except Exception as update_error:
                    logger.error("Failed to update file in storage", error=str(update_error))
                    return None
            logger.error("Failed to upload file to storage", error=str(e))
            return None
    
    def download_file(self, storage_path: str) -> Optional[bytes]:
        """Download a file from Supabase Storage.
        
        Args:
            storage_path: Path to the file in storage
            
        Returns:
            File content as bytes if successful, None otherwise
        """
        if not self.enabled:
            return None
        
        try:
            result = self.client.storage.from_(self.bucket).download(storage_path)
            logger.info("File downloaded from storage", storage_path=storage_path)
            return result
        except Exception as e:
            logger.error("Failed to download file from storage", error=str(e), storage_path=storage_path)
            return None
    
    def delete_file(self, storage_path: str) -> bool:
        """Delete a file from Supabase Storage.
        
        Args:
            storage_path: Path to the file in storage
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False
        
        try:
            self.client.storage.from_(self.bucket).remove([storage_path])
            logger.info("File deleted from storage", storage_path=storage_path)
            return True
        except Exception as e:
            logger.error("Failed to delete file from storage", error=str(e), storage_path=storage_path)
            return False
    
    def get_file_url(self, storage_path: str, expires_in: int = 3600) -> Optional[str]:
        """Get a signed URL for a file in storage.
        
        Args:
            storage_path: Path to the file in storage
            expires_in: URL expiration time in seconds (default 1 hour)
            
        Returns:
            Signed URL if successful, None otherwise
        """
        if not self.enabled:
            return None
        
        try:
            result = self.client.storage.from_(self.bucket).create_signed_url(
                storage_path, expires_in
            )
            return result.get("signedURL")
        except Exception as e:
            logger.error("Failed to get file URL", error=str(e), storage_path=storage_path)
            return None


SUPABASE_SCHEMA = """
-- Conversations table
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    title TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Messages table
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    sources JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON conversations(user_id);
CREATE INDEX IF NOT EXISTS idx_conversations_updated_at ON conversations(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages(created_at);

-- Enable Row Level Security
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;

-- Policies (users can only access their own data)
CREATE POLICY "Users can view own conversations" ON conversations
    FOR SELECT USING (user_id = current_setting('request.jwt.claims', true)::json->>'sub');

CREATE POLICY "Users can insert own conversations" ON conversations
    FOR INSERT WITH CHECK (user_id = current_setting('request.jwt.claims', true)::json->>'sub');

CREATE POLICY "Users can delete own conversations" ON conversations
    FOR DELETE USING (user_id = current_setting('request.jwt.claims', true)::json->>'sub');

CREATE POLICY "Users can view messages in own conversations" ON messages
    FOR SELECT USING (
        conversation_id IN (
            SELECT id FROM conversations WHERE user_id = current_setting('request.jwt.claims', true)::json->>'sub'
        )
    );

CREATE POLICY "Users can insert messages in own conversations" ON messages
    FOR INSERT WITH CHECK (
        conversation_id IN (
            SELECT id FROM conversations WHERE user_id = current_setting('request.jwt.claims', true)::json->>'sub'
        )
    );
"""
