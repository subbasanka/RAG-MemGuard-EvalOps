# Streaming Responses in RAG MemGuard EvalOps

This document explains how real-time streaming responses work in the RAG application, allowing users to see AI responses as they're generated.

## Overview

Streaming provides a better user experience by showing text incrementally rather than waiting for the complete response. The implementation uses **Server-Sent Events (SSE)** to push data from the backend to the frontend.

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   OpenAI/    │     │   FastAPI    │     │   Browser    │     │    React     │
│  OpenRouter  │ ──► │   Backend    │ ──► │    Fetch     │ ──► │     UI       │
│              │     │              │     │              │     │              │
│  Token 1     │     │  SSE Event 1 │     │  Parse JSON  │     │  Render "H"  │
│  Token 2     │     │  SSE Event 2 │     │  Parse JSON  │     │  Render "He" │
│  Token 3     │     │  SSE Event 3 │     │  Parse JSON  │     │  Render "Hel"│
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
```

---

## Backend Implementation

### 1. LLM Streaming (LangChain)

**File**: `backend/src/rag_chat.py`

```python
async def stream_llm(prompt: str, llm: ChatOpenAI, model_name: str):
    """Stream LLM response tokens."""
    async for chunk in llm.astream(prompt):  # LangChain async streaming
        if chunk.content:
            yield chunk.content  # Yield each token as it arrives
```

**How it works**:
- `llm.astream()` is LangChain's async generator for streaming LLM responses
- Each iteration yields a small chunk of text (usually a few tokens)
- The `yield` keyword makes this a generator function

### 2. RAG Assistant Streaming

**File**: `backend/src/rag_chat.py`

```python
async def ask_stream(self, query: str, top_k: int | None = None):
    """Ask a question and stream the answer with sources."""
    
    # Step 1: Retrieve relevant documents (sync, happens first)
    sources = retrieve_context(query, self.vector_store, top_k=top_k)
    
    # Step 2: Build the prompt
    prompt = build_prompt(query, sources)
    
    # Step 3: Stream the LLM response
    async for chunk in stream_llm(prompt, self.llm, self.config.llm.model_name):
        yield {"chunk": chunk}  # Each chunk as JSON
    
    # Step 4: Send sources at the end
    yield {
        "sources": [s.to_dict() for s in sources],
        "latency_ms": latency_ms,
        "done": True,
    }
```

**Data format sent**:
- During streaming: `{"chunk": "partial text..."}`
- At completion: `{"sources": [...], "latency_ms": 1234, "done": true}`

### 3. FastAPI SSE Endpoint

**File**: `backend/src/routes/query.py`

```python
@router.post("/stream")
async def query_stream(request: QueryRequest, assistant: RAGAssistant = Depends(require_assistant)):
    """Stream the RAG assistant response as Server-Sent Events."""
    
    async def generate():
        async for data in assistant.ask_stream(request.query, top_k=request.top_k):
            # SSE format: "data: {json}\n\n"
            yield f"data: {json.dumps(data)}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",  # SSE content type
        headers={
            "Cache-Control": "no-cache",      # Don't cache responses
            "Connection": "keep-alive",        # Keep connection open
            "X-Accel-Buffering": "no",         # Disable nginx buffering
        }
    )
```

**Key concepts**:
- `StreamingResponse` sends data incrementally
- `text/event-stream` MIME type indicates SSE
- SSE messages must follow format: `data: {payload}\n\n`
- Special headers prevent caching and buffering

---

## Frontend Implementation

### 1. API Client (Fetch with ReadableStream)

**File**: `frontend/src/api/client.ts`

```typescript
queryStream: async function* (request: QueryRequest): AsyncGenerator<StreamChunk> {
    // Make POST request
    const response = await fetch(`${API_BASE_URL}/query/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
    });

    // Get the readable stream
    const reader = response.body?.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    // Read chunks as they arrive
    while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        // Decode bytes to string
        buffer += decoder.decode(value, { stream: true });
        
        // Parse SSE format
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';  // Keep incomplete line in buffer

        for (const line of lines) {
            if (line.startsWith('data: ')) {
                const chunk = JSON.parse(line.slice(6));  // Remove "data: " prefix
                yield chunk;  // Yield parsed JSON to consumer
            }
        }
    }
}
```

**Key concepts**:
- Uses native `fetch()` API with `ReadableStream`
- `getReader()` provides incremental access to response body
- `TextDecoder` converts bytes to string
- Buffer handles partial messages across chunks
- `yield` makes this an async generator

### 2. React Hook for State Management

**File**: `frontend/src/hooks/useRag.ts`

```typescript
export function useChat() {
    const [messages, setMessages] = useState<Message[]>([]);
    const [streamingContent, setStreamingContent] = useState('');
    const [isLoading, setIsLoading] = useState(false);

    const sendMessage = useCallback(async (content: string) => {
        setIsLoading(true);
        setStreamingContent('');
        
        let fullContent = '';
        let sources: Source[] = [];

        // Iterate over streaming generator
        for await (const chunk of ragApi.queryStream({ query: content })) {
            if (chunk.error) {
                throw new Error(chunk.error);
            }

            if (chunk.chunk) {
                fullContent += chunk.chunk;
                setStreamingContent(fullContent);  // Update UI incrementally
            }

            if (chunk.done && chunk.sources) {
                sources = chunk.sources;
            }
        }

        // Add complete message to history
        setMessages(prev => [...prev, {
            role: 'assistant',
            content: fullContent,
            sources,
        }]);
        
        setStreamingContent('');
        setIsLoading(false);
    }, []);

    return { messages, sendMessage, isLoading, streamingContent };
}
```

**Key concepts**:
- `streamingContent` state holds partial response
- `for await...of` iterates over async generator
- Each update triggers React re-render
- Final message added to history when complete

---

## SSE Protocol Format

Server-Sent Events follow a simple text protocol:

```
data: {"chunk": "Hello"}\n\n
data: {"chunk": " world"}\n\n
data: {"chunk": "!"}\n\n
data: {"sources": [...], "done": true}\n\n
```

**Rules**:
- Each message starts with `data: `
- Double newline (`\n\n`) separates messages
- Payload is typically JSON

---

## Error Handling

### Backend
```python
async def generate():
    try:
        async for data in assistant.ask_stream(request.query):
            yield f"data: {json.dumps(data)}\n\n"
    except Exception as e:
        yield f"data: {json.dumps({'error': str(e)})}\n\n"
```

### Frontend
```typescript
if (chunk.error) {
    throw new Error(chunk.error);
}
```

---

## Performance Tips

1. **Disable buffering**: Use `X-Accel-Buffering: no` header for nginx
2. **Keep-alive**: Set `Connection: keep-alive` to reuse connections
3. **No caching**: Set `Cache-Control: no-cache`
4. **Buffer management**: Handle partial messages in frontend buffer

---

## Related Files

| File | Purpose |
|------|---------|
| `backend/src/rag_chat.py` | `stream_llm()` and `ask_stream()` |
| `backend/src/routes/query.py` | SSE endpoint `/query/stream` |
| `frontend/src/api/client.ts` | `queryStream()` async generator |
| `frontend/src/hooks/useRag.ts` | `useChat()` React hook |
| `frontend/src/components/Chat.tsx` | UI rendering |
