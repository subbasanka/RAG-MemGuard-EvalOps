# RAG MemGuard EvalOps + Authentication

A production-ready RAG (Retrieval-Augmented Generation) system with **LLM Safety Guardrails**, **Persistent Memory**, and **Authentication**.

## 🚀 Features

- **🔐 Authentication**: Secure user access via [Clerk](https://clerk.com).
- **🛡️ Guardrails**: Input/Output safety checks (PII redaction, toxicity filtering, hallucination detection).
- **💾 Memory**: Persistent conversation history and document storage via [Supabase](https://supabase.com).
- **🧠 Advanced RAG**: Hybrid search using [Qdrant](https://qdrant.tech) (Dense + Sparse embeddings).
- **⚡ Streaming**: Real-time AI responses using Server-Sent Events (SSE).
- **📑 Document Processing**: Support for PDF, TXT, and Markdown ingestion.

## 🛠️ Tech Stack

### Backend
- **FastAPI**: High-performance Python web framework
- **LangChain**: LLM orchestration
- **Qdrant**: Vector database (Hybrid Search)
- **Supabase**: PostgreSQL (Conversations) + Storage (Documents)
- **Guardrails**: Custom safety pipeline

### Frontend
- **React 19**: Modern UI framework
- **TypeScript**: Type-safe development
- **Clerk**: Authentication & User Management
- **Tailwind CSS**: Styling
- **Vite**: Build tool

## 📁 Project Structure

```
├── backend/
│   ├── src/
│   │   ├── auth.py          # Clerk JWT Verification
│   │   ├── guardrails.py    # Safety Logic
│   │   ├── memory.py        # Supabase Integration
│   │   ├── rag_chat.py      # Main RAG Assistant
│   │   └── routes/          # API Endpoints
│   ├── config.yaml          # Settings
│   └── supabase_schema.sql  # Database Setup
├── frontend/
│   ├── src/
│   │   ├── api/             # API Client
│   │   ├── hooks/           # Auth & Chat Hooks
│   │   ├── pages/           # UI Pages
│   │   └── components/      # Shared Components
└── docs/                    # Detailed Documentation
```

## 📖 Documentation

Detailed documentation is available in the `docs/` directory:

- [**Setup Guide**](./docs/README.md)
- [**Authentication**](./docs/authentication.md)
- [**Guardrails**](./docs/guardrails.md)
- [**Memory & Storage**](./docs/memory.md)
- [**API Reference**](./docs/api-reference.md)

## 🚦 Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+
- Accounts: [Clerk](https://clerk.com), [Supabase](https://supabase.com), [OpenRouter](https://openrouter.ai), [Qdrant](https://qdrant.tech)

### 1. Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows

pip install -r requirements.txt
cp .env.example .env
```

**Edit `.env` with your keys:**
```env
OPENROUTER_API_KEY=sk-or-v1-...
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key
CLERK_DOMAIN=your-app.clerk.accounts.dev
QDRANT_URL=https://your-cluster.qdrant.tech
QDRANT_API_KEY=your-api-key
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

**Edit `.env.local`:**
```env
VITE_CLERK_PUBLISHABLE_KEY=pk_test_...
VITE_API_URL=http://localhost:8005
```

Run the app:
```bash
npm run dev
```

## 📄 License

MIT
