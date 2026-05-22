# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Backend

```bash
cd backend

# Install dependencies (preferred)
uv sync --dev

# Activate the uv-managed virtualenv (Windows)
.venv\Scripts\activate

# Legacy: activate manually created venv
# venv\Scripts\activate
# pip install -r requirements.txt

# Run server (development)
uvicorn src.server:app --reload --port 8005

# Build/rebuild Qdrant index from documents/
python -m src.build_index

# Run all tests
pytest tests/ -v

# Run a single test file
pytest tests/test_guardrails.py -v

# Run a single test
pytest tests/test_auth.py::test_query_authenticated -v

# Run tests with coverage
pytest tests/ --cov=src --cov-report=html

# Exclude integration tests
pytest tests/ -k "not integration" -v
```

### Frontend

```bash
cd frontend
npm install
npm run dev       # Dev server
npm run build     # Production build (tsc + vite)
npm run lint      # ESLint
```

## Environment Variables

**Backend** (`backend/.env`, see `.env.example`):
- `OPENROUTER_API_KEY` — required for LLM inference
- `QDRANT_URL` / `QDRANT_API_KEY` — required for vector search
- `SUPABASE_URL` / `SUPABASE_KEY` — optional, enables conversation memory & file storage
- `CLERK_DOMAIN` — optional, enables JWT auth (`clerk.enabled: true` in `config.yaml`)
- `RAG_ENVIRONMENT` — `development` / `production` / `testing`

**Frontend** (`frontend/.env.local`):
- `VITE_CLERK_PUBLISHABLE_KEY` — Clerk public key
- `VITE_API_URL` — backend URL (default `http://localhost:8005`)

## Architecture

### Request Pipeline

Every query goes through this sequence in `RAGAssistant.ask()` / `ask_stream()` (`src/rag_chat.py`):

1. **Input validation** — `validate_query()` sanitizes with bleach
2. **Input guardrails** — `GuardrailsManager.validate_input()` checks prompt injection, toxicity, and PII; returns a BLOCK result before touching the vector store if triggered
3. **Hybrid retrieval** — `retrieve_context()` uses Qdrant with dense (sentence-transformers) + sparse (BM25 via FastEmbed) vectors; results cached via `QueryCache`
4. **LLM generation** — `call_llm()` / `stream_llm()` via OpenRouter's OpenAI-compatible API, wrapped with retry + circuit breaker
5. **Output guardrails** — full response is buffered before streaming so PII can be redacted and hallucination can be detected

### Key Modules

| File | Role |
|------|------|
| `src/server.py` | FastAPI app, middleware, route registration, lifespan |
| `src/rag_chat.py` | `RAGAssistant` orchestrator + standalone `run_cli()` |
| `src/build_index.py` | Builds/loads Qdrant collection; `build_and_save_index()` syncs from Supabase Storage first |
| `src/ingest.py` | PDF/TXT/MD document loading and chunking |
| `src/guardrails.py` | `GuardrailsManager` + four guard classes (injection, PII, toxicity, hallucination) |
| `src/memory.py` | `ConversationMemory` — Supabase CRUD for conversations, messages, and user_documents; also wraps Supabase Storage |
| `src/auth.py` | Decodes Clerk JWT (`sub` claim → `usr_<id>`); `get_optional_user` / `get_current_user` FastAPI dependencies |
| `src/dependencies.py` | Holds global `_assistant` singleton; `init_assistant()` called at startup, returns `None` gracefully if no Qdrant collection exists |
| `src/config.py` | Loads `config.yaml` + env vars; `get_config()` is cached |
| `src/routes/` | `query.py`, `upload.py`, `conversations.py`, `guardrails.py`, `health.py` |

### Singleton and Startup Behaviour

- The server starts without crashing when no Qdrant collection exists — `init_assistant()` returns `None` and query routes return 503 until a collection is created.
- The global `_assistant` is initialized once at startup in `lifespan()` and reused by all requests via `require_assistant()`.
- After uploading a document via `/upload`, the upload route calls `add_document_to_index()` to add chunks to the existing collection incrementally without rebuilding it.

### Guardrails Configuration

Guardrails are toggled per-feature in `backend/config.yaml` under the `guardrails:` key. `GuardrailsConfig` in `src/guardrails.py` maps these flags directly. The `toxicity_threshold` and `prompt_injection_threshold` float parameters control sensitivity. The current toxicity implementation uses simple regex patterns; the comment in `guardrails.py:113` notes a trained ML model should replace it in production.

### Test Setup

All tests live in `backend/tests/` and must be run from the `backend/` directory. `conftest.py` pre-mocks `qdrant_client`, `fastembed`, and `langchain_qdrant` at import time so tests never need a live Qdrant server. External services (Supabase, OpenRouter) are mocked at the function level using `unittest.mock.patch`. FastAPI's `dependency_overrides` is used to inject fake users in route tests — always `.clear()` overrides after each test.

### Frontend Data Flow

1. Clerk `<SignInButton>` → JWT stored by `@clerk/clerk-react`
2. `useAuth` hook syncs the Clerk token into the Axios `client.ts` interceptor
3. `useRag` hook calls `/query/stream` (SSE) and parses chunks / the final `sources` payload
4. React Query (`@tanstack/react-query`) manages conversation list fetching and cache invalidation

### Database Schema

The Supabase schema is in `backend/supabase_schema.sql`. Three tables: `conversations`, `messages` (FK → conversations with CASCADE delete), `user_documents`. Row-Level Security policies enforce user isolation using `request.jwt.claims` → `sub`. The service role key in `SUPABASE_KEY` bypasses RLS for server-side operations.


## Portfolio & Career Context

This project is being polished as a flagship portfolio piece for an AI Engineer job transition.

### Key improvements in progress:
- [ ] Deploy backend on Railway/Render, frontend on Vercel — get a live demo URL
- [ ] Add LangSmith tracing as an optional observability layer alongside existing EvalOps
- [ ] Record a Loom walkthrough of the guardrails dashboard and observability page
- [ ] Add this project as a featured project on portfolio site

### What makes this project stand out (use in READMEs, descriptions):
- Production-grade RAG with hybrid search (dense + sparse BM25 via Qdrant)
- Full guardrails pipeline: PII redaction, toxicity filtering, prompt injection, hallucination detection
- Auth (Clerk + JWT), persistent memory (Supabase), query caching, circuit breaker
- React 19 + TypeScript frontend with streaming SSE responses
- 13 test files covering unit, integration, and e2e

### Hiring target context:
- Role: AI/LLM Application Developer + MLOps
- Target companies: AI startups (Series A/B), life sciences AI (Veeva, IQVIA, Tempus, Flatiron)
- Avoid: roles titled "ML Engineer" (skews classical ML)