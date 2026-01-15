# RAG MemGuard EvalOps Architecture

This document provides an overview of the system architecture and how components interact.

## System Overview

```
┌────────────────────────────────────────────────────────────────────────┐
│                        RAG MemGuard EvalOps                            │
├───────────────────────────────┬────────────────────────────────────────┤
│          Frontend             │               Backend                  │
│  (React + Clerk Auth)         │     (FastAPI + LangChain + Supabase)   │
├───────────────────────────────┼────────────────────────────────────────┤
│  ┌───────────────────────┐    │    ┌──────────────────────────┐        │
│  │   Components          │    │    │      FastAPI Server      │        │
│  │  - ChatPage.tsx       │◄───┼───►│  - /auth                 │        │
│  │  - DocumentsPage.tsx  │    │    │  - /conversations        │        │
│  │  - Sidebar.tsx        │    │    │  - /guardrails           │        │
│  └───────────────────────┘    │    └──────────────────────────┘        │
│             │                 │                 │                      │
│             ▼                 │                 ▼                      │
│  ┌───────────────────────┐    │    ┌──────────────────────────┐        │
│  │      Hooks            │    │    │       RAG Engine         │        │
│  │  - useAuth()          │    │    │  - GuardrailsManager     │        │
│  │  - useRag()           │    │    │  - ConversationMemory    │        │
│  └───────────────────────┘    │    └──────────────────────────┘        │
│             │                 │                 │                      │
│             ▼                 │                 ▼                      │
│  ┌───────────────────────┐    │    ┌──────────────────────────┐        │
│  │     API Client        │    │    │      Integrations        │        │
│  │  (Axios Interceptor)  │    │    │  - Qdrant (Vectors)      │        │
│  └───────────────────────┘    │    │  - Supabase (DB/Storage) │        │
│                               │    │  - OpenRouter (LLM)      │        │
│                               │    └──────────────────────────┘        │
└───────────────────────────────┴────────────────────────────────────────┘
```

---

## Backend Architecture

### Directory Structure

```
backend/
├── src/
│   ├── routes/            # API endpoints
│   │   ├── conversations.py # Chat history
│   │   ├── guardrails.py    # Safety settings
│   │   ├── query.py         # RAG Inference
│   │   └── upload.py        # Document management
│   ├── auth.py            # Clerk JWT Verification
│   ├── memory.py          # Supabase Logic (DB & Storage)
│   ├── guardrails.py      # Safety Logic (PII, Toxicity)
│   ├── rag_chat.py        # Core RAG Orchestrator
│   ├── build_index.py     # Qdrant Indexing
│   ├── ingest.py          # Document Parser
│   └── config.py          # Settings
├── supabase_schema.sql    # Database Schema
└── config.yaml            # App Configuration
```

### Key Components

#### 1. Authentication (`auth.py`)
- Verifies Clerk JWT tokens from the `Authorization` header.
- Extracts `user_id` and ensures user exists in Supabase `users` table.

#### 2. Memory & Storage (`memory.py`)
- **Database:** Uses Supabase (PostgreSQL) to store:
    - Tables: `conversations`, `messages`, `user_documents`.
    - RLS Policies ensure users only access their own data.
- **File Storage:** Uses Supabase Storage for uploaded PDFs.

#### 3. Guardrails (`guardrails.py`)
- **Input:** Detects prompt injection, PII, and toxicity before processing.
- **Output:** Checks for hallucinations and redacts PII from responses.

#### 4. RAG Assistant (`rag_chat.py`)
- Orchestrates the pipeline:
    1.  Guardrails (Input)
    2.  Hybrid Search (Qdrant)
    3.  LLM Generation (OpenRouter)
    4.  Guardrails (Output)

---

## Frontend Architecture

### Directory Structure

```
frontend/
├── src/
│   ├── pages/
│   │   ├── ChatPage.tsx       # Main Chat UI
│   │   ├── DocumentsPage.tsx  # File Management
│   ├── hooks/
│   │   ├── useAuth.ts         # Clerk Token Sync
│   │   ├── useRag.ts          # Chat Logic
│   ├── api/
│   │   └── client.ts          # Axios with Auth Interceptor
│   └── contexts/
```

### Authentication Flow
1.  User signs in via Clerk (`<SignIn />`).
2.  `clerk-react` provides a JWT.
3.  `useAuthSetup` hook syncs this token to the API client.
4.  All outgoing requests include `Authorization: Bearer <token>`.

---

## Configuration

### Environment Variables

**Backend (`.env`)**
```bash
CLERK_DOMAIN=...                # Clerk Auth Domain
SUPABASE_URL=...                # Supabase Project URL
SUPABASE_KEY=...                # Service Role Key
OPENROUTER_API_KEY=...          # LLM Provider
QDRANT_URL=...                  # Vector DB
QDRANT_API_KEY=...
```

**Frontend (`.env.local`)**
```bash
VITE_CLERK_PUBLISHABLE_KEY=...  # Clerk Public Key
VITE_API_URL=http://localhost:8005
```
