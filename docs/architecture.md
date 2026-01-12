# RAG MemGuard EvalOps Architecture

This document provides an overview of the system architecture and how components interact.

## System Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          RAG MemGuard EvalOps                           │
├─────────────────────────────────┬───────────────────────────────────────┤
│           Frontend              │              Backend                  │
│  (React + TypeScript + Vite)    │      (FastAPI + LangChain)           │
├─────────────────────────────────┼───────────────────────────────────────┤
│  ┌─────────────────────────┐    │    ┌─────────────────────────┐       │
│  │      Components         │    │    │      FastAPI Server     │       │
│  │  - Chat.tsx             │◄───┼───►│  - /health              │       │
│  │  - FileUpload.tsx       │    │    │  - /query               │       │
│  │  - Sidebar.tsx          │    │    │  - /query/stream        │       │
│  └─────────────────────────┘    │    │  - /upload              │       │
│             │                   │    └─────────────────────────┘       │
│             ▼                   │                │                     │
│  ┌─────────────────────────┐    │                ▼                     │
│  │        Hooks            │    │    ┌─────────────────────────┐       │
│  │  - useChat()            │    │    │     RAG Assistant       │       │
│  │  - useUpload()          │    │    │  - retrieve_context()   │       │
│  │  - useHealth()          │    │    │  - generate_answer()    │       │
│  └─────────────────────────┘    │    │  - ask_stream()         │       │
│             │                   │    └─────────────────────────┘       │
│             ▼                   │                │                     │
│  ┌─────────────────────────┐    │                ▼                     │
│  │      API Client         │    │    ┌─────────────────────────┐       │
│  │  - ragApi.query()       │    │    │      FAISS Index        │       │
│  │  - ragApi.queryStream() │    │    │  (Vector Store)         │       │
│  │  - ragApi.upload()      │    │    └─────────────────────────┘       │
│  └─────────────────────────┘    │                │                     │
│                                 │                ▼                     │
│                                 │    ┌─────────────────────────┐       │
│                                 │    │    OpenRouter API       │       │
│                                 │    │  (LLM - GPT-4o-mini)    │       │
│                                 │    └─────────────────────────┘       │
└─────────────────────────────────┴───────────────────────────────────────┘
```

---

## Backend Architecture

### Directory Structure

```
backend/
├── src/
│   ├── server.py          # FastAPI app entry point
│   ├── routes/            # API endpoints
│   │   ├── health.py      # /health, /config
│   │   ├── query.py       # /query, /query/stream
│   │   └── upload.py      # /upload
│   ├── rag_chat.py        # Core RAG logic
│   ├── build_index.py     # FAISS index management
│   ├── ingest.py          # Document processing
│   ├── config.py          # Configuration loader
│   ├── dependencies.py    # Dependency injection
│   ├── cache.py           # Caching layer
│   ├── exceptions.py      # Custom exceptions
│   ├── logging_config.py  # Structured logging
│   ├── retry.py           # Retry with backoff
│   └── validation.py      # Input validation
├── config.yaml            # Application settings
├── requirements.txt       # Python dependencies
└── .env                   # API keys (git-ignored)
```

### Key Components

#### 1. RAGAssistant (`rag_chat.py`)

The core class that orchestrates the RAG pipeline:

```python
class RAGAssistant:
    def __init__(self):
        self.vector_store = load_index()  # Load FAISS index
        self.llm = get_llm()              # Initialize LLM client
    
    def ask(self, query: str) -> RAGResponse:
        sources = retrieve_context(query, self.vector_store)
        answer = generate_answer(query, sources, self.llm)
        return RAGResponse(answer=answer, sources=sources)
    
    async def ask_stream(self, query: str):
        # Streaming version for real-time responses
        ...
```

#### 2. Document Ingestion (`ingest.py`)

Processes documents into chunks:

```
PDF/TXT/MD  →  Load  →  Clean Text  →  Chunk  →  Documents with Metadata
```

Supported formats:
- PDF (via pypdf)
- Plain text (.txt)
- Markdown (.md)

#### 3. Index Building (`build_index.py`)

Creates and manages the FAISS vector store:

```
Documents  →  Embed (sentence-transformers)  →  FAISS Index  →  Save to disk
```

#### 4. Configuration (`config.py`)

Loads settings from two sources:
- `config.yaml` - Application settings (LLM, chunking, paths)
- `.env` - Secrets (API keys)

---

## Frontend Architecture

### Directory Structure

```
frontend/
├── src/
│   ├── App.tsx            # Main app component
│   ├── main.tsx           # Entry point
│   ├── index.css          # Global styles
│   ├── components/        # React components
│   │   ├── Chat.tsx       # Chat interface
│   │   ├── FileUpload.tsx # Document upload
│   │   └── Sidebar.tsx    # Navigation
│   ├── hooks/             # Custom hooks
│   │   └── useRag.ts      # useChat, useUpload, etc.
│   ├── api/               # API client
│   │   └── client.ts      # ragApi functions
│   ├── types/             # TypeScript types
│   │   └── api.ts         # API types
│   └── contexts/          # React contexts
├── package.json
├── vite.config.ts
└── tailwind.config.js
```

### Data Flow

```
User Input  →  useChat hook  →  ragApi.queryStream()  →  Backend
                    ↓
            setStreamingContent()  ←  SSE chunks  ←  /query/stream
                    ↓
            Chat component re-renders with partial text
                    ↓
            Final message added to messages state
```

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Server health check |
| `/config` | GET | Get current configuration |
| `/query` | POST | Query RAG (full response) |
| `/query/stream` | POST | Query RAG (streaming SSE) |
| `/upload` | POST | Upload document |

### Request/Response Examples

#### Query (Streaming)
```
POST /query/stream
{"query": "What is machine learning?"}

Response (SSE):
data: {"chunk": "Machine"}
data: {"chunk": " learning"}
data: {"chunk": " is..."}
data: {"sources": [...], "done": true}
```

---

## Configuration

### Environment Variables (`backend/.env`)

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENROUTER_API_KEY` | Yes | API key for LLM access |
| `OPENAI_API_KEY` | No | For OpenAI embeddings |
| `RAG_ENVIRONMENT` | No | `development` or `production` |

### Application Settings (`backend/config.yaml`)

```yaml
llm:
  model_name: "openai/gpt-4o-mini"
  temperature: 0.1
  max_tokens: 1024

chunking:
  chunk_size: 1000
  chunk_overlap: 200

embeddings:
  provider: "sentence-transformers"
  model: "all-MiniLM-L6-v2"
```

---

## Error Handling

The backend uses custom exception classes:

- `RAGException` - Base exception
- `DocumentError` - Document processing errors
- `IndexError` - FAISS index errors
- `LLMError` - LLM API errors
- `ValidationError` - Input validation errors

All exceptions include error codes for programmatic handling.
