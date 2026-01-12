# API Reference

Complete API documentation for RAG MemGuard EvalOps backend.

## Base URL

```
http://localhost:8000
```

---

## Health & Configuration

### GET /health

Check server health and readiness.

**Response**
```json
{
  "status": "healthy",
  "timestamp": 1704931200.123,
  "model": "openai/gpt-4o-mini",
  "embeddings": "sentence-transformers/all-MiniLM-L6-v2",
  "index_loaded": true
}
```

**Status Codes**
- `200` - Server is healthy
- `503` - Server is not ready (index not loaded)

---

### GET /config

Get current configuration (non-sensitive values).

**Response**
```json
{
  "llm": {
    "model_name": "openai/gpt-4o-mini",
    "temperature": 0.1,
    "max_tokens": 1024
  },
  "retrieval": {
    "top_k": 5
  },
  "embeddings": {
    "provider": "sentence-transformers",
    "model": "all-MiniLM-L6-v2"
  },
  "environment": "development"
}
```

---

## Query

### POST /query

Query the RAG assistant and receive complete response.

**Request**
```json
{
  "query": "What is the main topic of the documents?",
  "top_k": 5  // optional, default: 5
}
```

**Response**
```json
{
  "answer": "Based on the documents, the main topic is...",
  "query": "What is the main topic of the documents?",
  "sources": [
    {
      "content": "Document chunk text...",
      "source": "document.pdf",
      "page": 1,
      "score": 0.85,
      "citation": "[source:document.pdf#page1|chunk0]"
    }
  ],
  "latency_ms": 1234.56
}
```

**Status Codes**
- `200` - Success
- `400` - Invalid query
- `500` - Server error

---

### POST /query/stream

Query with streaming response using Server-Sent Events.

**Request**
```json
{
  "query": "What is the main topic?",
  "top_k": 5
}
```

**Response** (SSE Stream)
```
Content-Type: text/event-stream

data: {"chunk": "Based on"}

data: {"chunk": " the documents,"}

data: {"chunk": " the main topic is..."}

data: {"sources": [...], "latency_ms": 1234.56, "done": true}
```

**Chunk Types**
| Field | Type | Description |
|-------|------|-------------|
| `chunk` | string | Partial response text |
| `sources` | array | Document sources (sent last) |
| `latency_ms` | number | Total processing time |
| `done` | boolean | Indicates completion |
| `error` | string | Error message if failed |

---

## Upload

### POST /upload

Upload a document for indexing.

**Request**
```
Content-Type: multipart/form-data

file: <binary file>
auto_index: true  // optional, default: true
```

**Supported Formats**
- PDF (`.pdf`)
- Plain Text (`.txt`)
- Markdown (`.md`)

**Response**
```json
{
  "status": "success",
  "filename": "document.pdf",
  "message": "File uploaded and indexed successfully"
}
```

**Status Codes**
- `200` - Success
- `400` - Invalid file type
- `500` - Processing error

---

## Error Responses

All errors follow this format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

**Common Error Codes**
| Status | Meaning |
|--------|---------|
| `400` | Bad Request - Invalid input |
| `500` | Internal Server Error |
| `503` | Service Unavailable - Not initialized |

---

## TypeScript Types

```typescript
interface QueryRequest {
  query: string;
  top_k?: number;
}

interface Source {
  content: string;
  source: string;
  page: number;
  score: number;
  citation: string;
}

interface QueryResponse {
  answer: string;
  query: string;
  sources: Source[];
  latency_ms: number;
}

interface StreamChunk {
  chunk?: string;
  sources?: Source[];
  latency_ms?: number;
  done?: boolean;
  error?: string;
}

interface HealthResponse {
  status: string;
  timestamp: number;
  model: string;
  embeddings: string;
  index_loaded: boolean;
}
```

---

## Example Usage

### cURL

```bash
# Health check
curl http://localhost:8000/health

# Query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the document about?"}'

# Stream query
curl -X POST http://localhost:8000/query/stream \
  -H "Content-Type: application/json" \
  -d '{"query": "Summarize the document"}'

# Upload
curl -X POST http://localhost:8000/upload \
  -F "file=@document.pdf"
```

### Python

```python
import requests

# Query
response = requests.post(
    "http://localhost:8000/query",
    json={"query": "What is the document about?"}
)
print(response.json()["answer"])

# Streaming (using sseclient-py)
import sseclient

response = requests.post(
    "http://localhost:8000/query/stream",
    json={"query": "Summarize"},
    stream=True
)
client = sseclient.SSEClient(response)
for event in client.events():
    data = json.loads(event.data)
    if "chunk" in data:
        print(data["chunk"], end="", flush=True)
```

### JavaScript

```javascript
// Query
const response = await fetch('http://localhost:8000/query', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ query: 'What is this about?' })
});
const data = await response.json();
console.log(data.answer);

// Streaming
const response = await fetch('http://localhost:8000/query/stream', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ query: 'Summarize' })
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  console.log(decoder.decode(value));
}
```
