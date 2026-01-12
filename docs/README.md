# RAG MemGuard EvalOps Documentation

Welcome to the documentation for RAG MemGuard EvalOps, a production-ready RAG (Retrieval-Augmented Generation) application.

## Documentation Index

| Document | Description |
|----------|-------------|
| [Architecture](./architecture.md) | System overview, components, and data flow |
| [API Reference](./api-reference.md) | Complete API documentation with examples |
| [Streaming Responses](./streaming-responses.md) | How real-time streaming works |

## Quick Start

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env   # Add your OPENROUTER_API_KEY
python -m src.server
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Key Concepts

### RAG Pipeline

1. **Document Ingestion** - PDF/TXT/MD files are loaded and chunked
2. **Embedding** - Chunks are converted to vectors using sentence-transformers
3. **Indexing** - Vectors stored in FAISS for fast similarity search
4. **Query** - User question is embedded and matched against index
5. **Generation** - LLM generates answer using retrieved context

### Streaming

The application supports real-time streaming responses via Server-Sent Events (SSE), allowing users to see AI responses as they're generated.

## Technology Stack

| Layer | Technology |
|-------|------------|
| Backend | FastAPI, LangChain, FAISS |
| Frontend | React 19, TypeScript, Vite, Tailwind |
| LLM | OpenRouter (GPT-4o-mini) |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
