# RAG MemGuard EvalOps Documentation

Welcome to the documentation for **RAG MemGuard EvalOps**, a production-ready RAG (Retrieval-Augmented Generation) application with robust security and evaluation features.

## Documentation Index

| Document | Description |
|----------|-------------|
| [Architecture](./architecture.md) | System overview, components, and data flow |
| [Authentication](./authentication.md) | Clerk setup, JWT verification, and user management |
| [Memory & Storage](./memory.md) | Supabase persistence for conversations and documents |
| [Guardrails](./guardrails.md) | Safety mechanisms (PII, Toxicity, Hallucination) |
| [API Reference](./api-reference.md) | Complete API documentation with examples |
| [Streaming Responses](./streaming-responses.md) | How real-time streaming works |

## Quick Start

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt

# Configure Environment
cp .env.example .env
# Edit .env with your keys:
# - CLERK_DOMAIN
# - SUPABASE_URL & KEY
# - OPENROUTER_API_KEY
# - QDRANT_URL & KEY

python -m src.server
```

### Frontend

```bash
cd frontend
npm install

# Configure Environment
cp .env.example .env.local
# Edit .env.local with:
# - VITE_CLERK_PUBLISHABLE_KEY

npm run dev
```

## Key Concepts

### RAG Pipeline

1.  **Document Ingestion** - PDF/TXT/MD files are uploaded to Supabase Storage.
2.  **Indexing** - Text is chunked, embedded, and stored in **Qdrant** (Vector DB).
3.  **Guardrails (Input)** - Query is checked for injection/toxicity.
4.  **Retrieval** - Hybrid search (dense + sparse) finds relevant chunks.
5.  **Generation** - LLM answers using context.
6.  **Guardrails (Output)** - Answer is checked for hallucinations and PII.

### Security features

- **Auth:** Request authentication via Clerk.
- **RLS:** Row Level Security in Supabase ensures data isolation.
- **Guardrails:** Real-time safety checks for inputs and outputs.
- **Memory:** Persistent chat history per user.

## Technology Stack

| Layer | Technology |
|-------|------------|
| Backend | FastAPI, LangChain, Qdrant |
| Frontend | React 19, TypeScript, Vite, Clerk |
| Database | Supabase (PostgreSQL), Supabase Storage |
| LLM | OpenRouter (GPT-4o-mini, etc.) |
| Embeddings | sentence-transformers |
