# 💾 Memory (Conversation History & Documents)

RAG MemGuard EvalOps uses Supabase to store conversation history and user documents.

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌──────────────────────┐
│   Frontend  │────▶│   Backend   │────▶│     Supabase         │
│  (React)    │     │  (FastAPI)  │     │  ┌────────────────┐  │
└─────────────┘     └─────────────┘     │  │ Storage (S3)   │  │
                                        │  │ - PDF files    │  │
                                        │  │ - Documents    │  │
                                        │  └────────────────┘  │
                                        │  ┌────────────────┐  │
                                        │  │ PostgreSQL     │  │
                                        │  │ - Conversations│  │
                                        │  │ - Messages     │  │
                                        │  │ - Doc metadata │  │
                                        │  └────────────────┘  │
                                        └──────────────────────┘
```

## Setup

### 1. Create Supabase Project

1. Go to [supabase.com](https://supabase.com) and create a project
2. Get your project URL and API key from Settings → API

### 2. Create Tables

Run the SQL in `backend/supabase_schema.sql` in your Supabase SQL Editor:

```sql
-- User Documents table (tracks uploaded files per user)
CREATE TABLE user_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    file_size INTEGER,
    file_type TEXT,
    storage_path TEXT,
    indexed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Conversations table
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    title TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Messages table  
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    sources JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_user_documents_user_id ON user_documents(user_id);
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
```

### 3. Create Storage Bucket

1. Go to **Storage** in your Supabase dashboard
2. Click **New bucket**
3. Name it `documents`
4. Set it to **Private** (files accessible only via signed URLs)

### 4. Configure Environment

Add to `backend/.env`:

```bash
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key
```

> Use the **service role key** for backend (not anon key) to bypass RLS.

## API Endpoints

All endpoints require authentication.

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/upload` | Upload document to Supabase Storage |
| GET | `/documents` | List user's documents |
| DELETE | `/documents/{filename}` | Delete document |
| POST | `/conversations` | Create new conversation |
| GET | `/conversations` | List user's conversations |
| GET | `/conversations/{id}` | Get conversation with messages |
| DELETE | `/conversations/{id}` | Delete conversation |
| PATCH | `/conversations/{id}/title` | Update title |

## Usage Examples

### Upload Document

```bash
curl -X POST http://localhost:8005/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@document.pdf"
```

### List Documents

```bash
curl http://localhost:8005/documents \
  -H "Authorization: Bearer $TOKEN"
```

### Create Conversation

```bash
curl -X POST http://localhost:8005/conversations \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "My Conversation"}'
```

## Data Models

### UserDocument

```json
{
  "id": "uuid",
  "user_id": "clerk_user_id",
  "filename": "abc123_document.pdf",
  "original_filename": "document.pdf",
  "file_size": 123456,
  "file_type": ".pdf",
  "storage_path": "user_id/abc123_document.pdf",
  "indexed": false,
  "created_at": "2026-01-14T00:00:00Z"
}
```

### Conversation

```json
{
  "id": "uuid",
  "user_id": "clerk_user_id",
  "title": "Conversation Title",
  "created_at": "2026-01-14T00:00:00Z",
  "updated_at": "2026-01-14T00:00:00Z"
}
```

### Message

```json
{
  "id": "uuid",
  "conversation_id": "uuid",
  "role": "user | assistant",
  "content": "Message text",
  "sources": [{"source": "doc.pdf", "chunk": "..."}],
  "created_at": "2026-01-14T00:00:00Z"
}
```

## Files

| File | Description |
|------|-------------|
| `backend/src/memory.py` | ConversationMemory class with Storage methods |
| `backend/src/routes/upload.py` | Document upload/delete endpoints |
| `backend/src/routes/conversations.py` | Conversation API endpoints |
| `backend/supabase_schema.sql` | Database schema |
