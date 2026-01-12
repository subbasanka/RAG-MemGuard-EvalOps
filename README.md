# RAG MemGuard EvalOps

A production-ready RAG (Retrieval-Augmented Generation) application with FastAPI backend and React frontend.

## Features

- **Document Ingestion**: Upload and process PDF, TXT, and MD files
- **Vector Search**: FAISS-powered semantic search with embeddings
- **AI Chat**: Query your documents using LLM via OpenRouter
- **Modern Frontend**: React + TypeScript + Tailwind CSS
- **Production Ready**: Caching, logging, and error handling

## Tech Stack

### Backend
- **FastAPI** - High-performance Python web framework
- **LangChain** - LLM orchestration
- **FAISS** - Vector similarity search
- **Pydantic** - Data validation
- **OpenRouter** - LLM API gateway

### Frontend
- **React 19** - UI framework
- **TypeScript** - Type safety
- **Vite** - Build tool
- **Tailwind CSS** - Styling
- **TanStack Query** - Data fetching

## Project Structure

```
├── backend/                # Python FastAPI backend
│   ├── src/               # Source code
│   │   ├── server.py      # FastAPI entry point
│   │   ├── routes/        # API endpoints
│   │   ├── rag_chat.py    # Core RAG logic
│   │   ├── build_index.py # FAISS index management
│   │   └── ingest.py      # Document processing
│   ├── config.yaml        # Application settings
│   ├── requirements.txt   # Python dependencies
│   └── .env               # Environment variables (git-ignored)
├── frontend/              # React frontend
│   ├── src/               # Source code
│   └── package.json       # Node dependencies
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- OpenRouter API key

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your OPENROUTER_API_KEY

# Run the server
python -m src.server

# Run the server with uvicorn reload
uvicorn src.server:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

## Configuration

### Environment Variables (`backend/.env`)

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENROUTER_API_KEY` | OpenRouter API key | Yes |
| `OPENAI_API_KEY` | OpenAI key (if using OpenAI embeddings) | No |
| `RAG_ENVIRONMENT` | `development` / `production` | No |

### Application Settings (`backend/config.yaml`)

- LLM model and parameters
- Chunking settings
- Embedding provider
- Retrieval parameters
- Logging configuration

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/api/query` | POST | Query documents |
| `/api/upload` | POST | Upload documents |

## License

MIT
