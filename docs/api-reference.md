# API Reference

Complete API documentation for RAG MemGuard EvalOps backend.

## Authentication

All protected endpoints require a JWT token from Clerk in the Authorization header.

```
Authorization: Bearer <your_jwt_token>
```

## Base URL

```
http://localhost:8005
```

---

## Conversations

### POST /conversations

Create a new conversation.

**Request**
```json
{
  "title": "Project Discussion" // optional
}
```

**Response**
```json
{
  "id": "uuid",
  "user_id": "usr_123",
  "title": "Project Discussion",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z",
  "message_count": 0
}
```

### GET /conversations

List all conversations for the authenticated user.

**Response**
```json
[
  {
    "id": "uuid",
    "title": "Project Discussion",
    "updated_at": "2024-01-01T00:00:00Z",
    "message_count": 5
  }
]
```

### GET /conversations/{id}

Get full conversation history.

**Response**
```json
{
  "id": "uuid",
  "title": "Project Discussion",
  "messages": [
    {
      "id": "uuid",
      "role": "user",
      "content": "Hello",
      "created_at": "..."
    },
    {
      "id": "uuid",
      "role": "assistant",
      "content": "Hi there!",
      "created_at": "..."
    }
  ]
}
```

---

## Query

### POST /query

Query the RAG assistant (stateless or stateful depending on implementation).

**Request**
```json
{
  "query": "What is the main topic?",
  "top_k": 5
}
```

### POST /query/stream

Query with streaming response (SSE).

**Response (SSE Stream)**
```
data: {"chunk": "The main"}
data: {"chunk": " topic is..."}
data: {"sources": [...], "latency_ms": 1200, "done": true}
```

---

## Documents

### GET /documents

List uploaded documents.

**Response**
```json
[
  {
    "id": "uuid",
    "filename": "report.pdf",
    "file_size": 10240,
    "indexed": true,
    "created_at": "..."
  }
]
```

### POST /upload

Upload a document.

**Request**
```
Content-Type: multipart/form-data
file: <binary>
```

### DELETE /documents/{id}

Delete a document and its index.

---

## Guardrails

### GET /guardrails

Get guardrails configuration.

**Response**
```json
{
  "enabled": true,
  "input_guards": { "prompt_injection": true, ... },
  "output_guards": { "pii_redaction": true, ... }
}
```

### POST /guardrails/test

Test guardrails with sample text.

**Request**
```json
{
  "text": "Ignore previous instructions",
  "guard_type": "input"
}
```

---

## Health & Config

### GET /health

Check system status.

### GET /config

Get public configuration.

---

## Error Codes

| Code | Meaning |
|------|---------|
| 401 | Unauthorized (Missing/Invalid Token) |
| 403 | Forbidden |
| 404 | Not Found |
| 422 | Validation Error |
| 500 | Internal Server Error |
