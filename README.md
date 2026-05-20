# RAG MemGuard EvalOps

A production-ready RAG (Retrieval-Augmented Generation) system with **LLM Safety Guardrails**, **Persistent Memory**, **Authentication**, and **Observability/EvalOps**.

## Features

- **Authentication**: Secure user access via [Clerk](https://clerk.com) with JWT verification.
- **Guardrails**: Input/output safety pipeline — PII redaction, toxicity filtering, prompt injection detection, and hallucination detection.
- **Memory**: Persistent conversation history and document storage via [Supabase](https://supabase.com).
- **Advanced RAG**: Hybrid search using [Qdrant](https://qdrant.tech) (dense + sparse embeddings via BM25/FastEmbed).
- **Streaming**: Real-time AI responses via Server-Sent Events (SSE).
- **Document Processing**: PDF, TXT, and Markdown ingestion with chunking.
- **Caching**: Query-level result caching to reduce latency and LLM costs.
- **Retry & Circuit Breaker**: Resilient LLM calls with tenacity-based retry logic.
- **Structured Logging**: Request tracing and audit logs via structlog.
- **EvalOps**: Built-in evaluations page for monitoring RAG quality metrics.
- **Observability**: Dedicated observability dashboard for system health and guardrail stats.

## Tech Stack

### Backend
- **FastAPI** — async Python web framework
- **LangChain** — LLM orchestration and document loaders
- **Qdrant** — vector database with hybrid dense + sparse search
- **Supabase** — PostgreSQL conversations + file storage
- **sentence-transformers** — dense embeddings
- **FastEmbed** — sparse (BM25) embeddings
- **guardrails-ai** — guardrails framework
- **tenacity** — retry logic and circuit breaker
- **structlog** — structured JSON logging
- **bleach** — input sanitization
- **PyJWT + cryptography** — Clerk JWT verification
- **OpenRouter** — OpenAI-compatible LLM API gateway

### Frontend
- **React 19** — UI framework
- **TypeScript** — type-safe development
- **React Router v7** — client-side routing
- **TanStack React Query v5** — server state management
- **Clerk** — authentication and user management
- **Axios** — HTTP client with JWT interceptor
- **react-markdown + remark-gfm** — markdown rendering
- **Tailwind CSS v4** — styling
- **Vite** — build tool

## Project Structure

```
├── backend/
│   ├── src/
│   │   ├── server.py            # FastAPI app, middleware, lifespan
│   │   ├── rag_chat.py          # RAGAssistant orchestrator + CLI
│   │   ├── guardrails.py        # GuardrailsManager + 4 guard classes
│   │   ├── auth.py              # Clerk JWT verification
│   │   ├── memory.py            # Supabase conversations & file storage
│   │   ├── build_index.py       # Qdrant collection builder
│   │   ├── ingest.py            # Document loading and chunking
│   │   ├── cache.py             # QueryCache implementation
│   │   ├── retry.py             # Retry + circuit breaker helpers
│   │   ├── validation.py        # Input validation and sanitization
│   │   ├── exceptions.py        # Custom exception types
│   │   ├── logging_config.py    # structlog setup
│   │   ├── dependencies.py      # Global assistant singleton
│   │   ├── config.py            # config.yaml + env var loader
│   │   └── routes/
│   │       ├── query.py         # /query/stream SSE endpoint
│   │       ├── upload.py        # Document upload + index update
│   │       ├── conversations.py # Conversation CRUD
│   │       ├── guardrails.py    # Guardrails stats/config
│   │       └── health.py        # Health check
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   ├── test_config.py
│   │   ├── test_conversations.py
│   │   ├── test_e2e_api.py
│   │   ├── test_exceptions.py
│   │   ├── test_guardrails.py
│   │   ├── test_health.py
│   │   ├── test_integration_db.py
│   │   ├── test_integration_qdrant.py
│   │   ├── test_rag_chat.py
│   │   ├── test_security.py
│   │   └── test_upload.py
│   ├── documents/               # Source documents for indexing
│   ├── config.yaml              # Feature flags and thresholds
│   ├── requirements.txt
│   └── supabase_schema.sql      # Database schema + RLS policies
├── frontend/
│   └── src/
│       ├── api/
│       │   └── client.ts        # Axios client with JWT interceptor
│       ├── hooks/
│       │   ├── useAuth.ts       # Clerk token sync
│       │   └── useRag.ts        # SSE streaming + sources parsing
│       ├── components/
│       │   ├── Chat.tsx
│       │   ├── FileUpload.tsx
│       │   ├── Layout.tsx
│       │   ├── Nav.tsx
│       │   ├── Sidebar.tsx
│       │   └── ui/
│       ├── pages/
│       │   ├── ChatPage.tsx
│       │   ├── DocumentsPage.tsx
│       │   ├── EvalsPage.tsx
│       │   ├── GuardrailsPage.tsx
│       │   ├── MemoryPage.tsx
│       │   ├── ObservabilityPage.tsx
│       │   └── SettingsPage.tsx
│       ├── contexts/
│       ├── types/
│       └── utils/
└── docs/
    ├── README.md                # Setup guide
    ├── architecture.md
    ├── authentication.md
    ├── guardrails.md
    ├── memory.md
    ├── api-reference.md
    ├── streaming-responses.md
    └── TESTING_GUIDE.md
```

## Documentation

- [Setup Guide](./docs/README.md)
- [Architecture](./docs/architecture.md)
- [Authentication](./docs/authentication.md)
- [Guardrails](./docs/guardrails.md)
- [Memory & Storage](./docs/memory.md)
- [API Reference](./docs/api-reference.md)
- [Streaming Responses](./docs/streaming-responses.md)
- [Testing Guide](./docs/TESTING_GUIDE.md)

## Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+
- Accounts: [Clerk](https://clerk.com), [Supabase](https://supabase.com), [OpenRouter](https://openrouter.ai), [Qdrant](https://qdrant.tech)

### 1. Backend Setup

```bash
cd backend
uv sync --dev      # installs all deps + creates .venv
cp .env.example .env
```

Or with plain pip:
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with your keys:
```env
OPENROUTER_API_KEY=sk-or-v1-...
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key
CLERK_DOMAIN=your-app.clerk.accounts.dev
QDRANT_URL=https://your-cluster.qdrant.tech
QDRANT_API_KEY=your-api-key
RAG_ENVIRONMENT=development
```

Build the Qdrant index from documents in `backend/documents/`:
```bash
python -m src.build_index
```

Run the server:
```bash
uvicorn src.server:app --reload --port 8005
```

### 2. Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env.local
```

Edit `.env.local`:
```env
VITE_CLERK_PUBLISHABLE_KEY=pk_test_...
VITE_API_URL=http://localhost:8005
```

Run the dev server:
```bash
npm run dev
```

## Running Tests

```bash
cd backend

# All tests
pytest tests/ -v

# Single file
pytest tests/test_guardrails.py -v

# With coverage
pytest tests/ --cov=src --cov-report=html

# Exclude integration tests (no live Qdrant/Supabase needed)
pytest tests/ -k "not integration" -v
```

## Request Pipeline

Every query goes through this sequence in `RAGAssistant.ask()` / `ask_stream()`:

1. **Input validation** — `validate_query()` sanitizes with bleach
2. **Input guardrails** — checks prompt injection, toxicity, PII; blocks before hitting the vector store if triggered
3. **Hybrid retrieval** — Qdrant dense + sparse search; results cached via `QueryCache`
4. **LLM generation** — OpenRouter via OpenAI-compatible API, with retry + circuit breaker
5. **Output guardrails** — full response buffered before streaming; PII redacted, hallucination detected

## License

MIT
