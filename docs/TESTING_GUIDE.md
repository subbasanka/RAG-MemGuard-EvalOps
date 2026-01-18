# Testing Guide for RAG MemGuard EvalOps

This document explains the testing strategy, pytest commands, and thought process behind the test suite.

---

## Table of Contents
1. [Quick Start](#quick-start)
2. [Test Structure](#test-structure)
3. [Pytest Commands Reference](#pytest-commands-reference)
4. [Testing Philosophy](#testing-philosophy)
5. [Understanding Each Test File](#understanding-each-test-file)
6. [Mocking Strategy](#mocking-strategy)
7. [Common Patterns](#common-patterns)
8. [Troubleshooting](#troubleshooting)

---

## Quick Start

```bash
# Navigate to backend directory
cd backend

# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ --cov=src --cov-report=html

# Run a specific test file
pytest tests/test_auth.py -v

# Run a specific test
pytest tests/test_auth.py::test_query_authenticated -v
```

---

## Test Structure

```
backend/tests/
├── conftest.py              # Shared fixtures & mock setup
├── test_auth.py             # Authentication tests (query routes)
├── test_health.py           # Health & config endpoints
├── test_conversations.py    # Conversation CRUD
├── test_upload.py           # Document upload/delete
├── test_guardrails.py       # Safety guardrails
├── test_rag_chat.py         # Core RAG functionality
├── test_config.py           # Configuration loading
├── test_security.py         # Security features
├── test_exceptions.py       # Error handling
├── test_integration_db.py   # Supabase integration
├── test_integration_qdrant.py # Vector DB integration
└── test_e2e_api.py          # End-to-end API flows
```

### Test Categories

| Category | Files | Purpose |
|----------|-------|---------|
| **Unit Tests** | `test_rag_chat.py`, `test_config.py`, `test_exceptions.py` | Test individual functions in isolation |
| **Route Tests** | `test_auth.py`, `test_health.py`, `test_conversations.py`, `test_upload.py`, `test_guardrails.py` | Test API endpoints |
| **Security Tests** | `test_security.py` | Test auth, input validation, guardrails |
| **Integration Tests** | `test_integration_*.py` | Test with external services (mocked) |
| **E2E Tests** | `test_e2e_api.py` | Test complete user flows |

---

## Pytest Commands Reference

### Basic Commands

| Command | Description |
|---------|-------------|
| `pytest tests/` | Run all tests |
| `pytest tests/ -v` | Verbose output (shows test names) |
| `pytest tests/ -vv` | Extra verbose (shows assertions) |
| `pytest tests/ -q` | Quiet output (minimal) |
| `pytest tests/ -x` | Stop on first failure |
| `pytest tests/ --tb=short` | Short traceback on failure |
| `pytest tests/ --tb=no` | No traceback (just pass/fail) |

### Filtering Tests

```bash
# Run tests matching pattern
pytest tests/ -k "auth"              # Tests with "auth" in name
pytest tests/ -k "not integration"   # Exclude integration tests
pytest tests/ -k "query and auth"    # Multiple patterns

# Run specific test class
pytest tests/test_rag_chat.py::TestRetrievalResult -v

# Run specific test method
pytest tests/test_rag_chat.py::TestRetrievalResult::test_retrieval_result_citation -v
```

### Coverage Reports

```bash
# Terminal coverage report
pytest tests/ --cov=src

# HTML coverage report (creates htmlcov/ folder)
pytest tests/ --cov=src --cov-report=html

# Show missing lines
pytest tests/ --cov=src --cov-report=term-missing
```

### Parallel Execution (faster)

```bash
# Install pytest-xdist
pip install pytest-xdist

# Run tests in parallel
pytest tests/ -n auto          # Use all CPU cores
pytest tests/ -n 4             # Use 4 processes
```

### Watch Mode (development)

```bash
# Install pytest-watch
pip install pytest-watch

# Auto-run tests on file changes
ptw tests/
```

---

## Testing Philosophy

### The Testing Pyramid

```
        /\
       /  \       E2E Tests (few)
      /----\      - Complete user flows
     /      \     - Slower, more brittle
    /--------\    Integration Tests
   /          \   - Test with mocked services
  /------------\  Unit Tests (many)
 /              \ - Fast, isolated, reliable
/______________\\
```

### Why This Approach?

1. **Unit Tests First**: Most tests are unit tests because:
   - They run fast (milliseconds)
   - They're reliable (no network/DB dependencies)
   - They pinpoint failures precisely

2. **Mock External Services**: We mock Supabase, Qdrant, and OpenAI because:
   - Tests run without credentials
   - Tests are repeatable
   - Tests don't cost money (API calls)
   - Tests don't modify production data

3. **Test Behavior, Not Implementation**: 
   - Test what the function *does*, not *how* it does it
   - Allows refactoring without breaking tests

---

## Understanding Each Test File

### `conftest.py` - Shared Configuration

```python
# This file is automatically loaded by pytest
# It provides shared fixtures for all tests

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Mock heavy dependencies
sys.modules["qdrant_client"] = MagicMock()
```

**Why?** Without this, every test would fail with `ModuleNotFoundError` because Python can't find the `src` package.

---

### `test_auth.py` - Authentication Tests

**Purpose**: Verify that protected routes require authentication.

```python
def test_query_unauthenticated_fails(client):
    """Requests without token should return 401."""
    response = client.post("/query", json={"query": "test"})
    assert response.status_code == 401

def test_query_authenticated(client):
    """Requests with valid token should succeed."""
    # Mock the user
    app.dependency_overrides[get_current_user] = lambda: ClerkUser(user_id="test")
    response = client.post("/query", json={"query": "test"})
    assert response.status_code == 200
```

**Key Concept**: FastAPI's `dependency_overrides` lets us replace real dependencies with mocks.

---

### `test_config.py` - Configuration Tests

**Purpose**: Ensure configuration loads correctly from YAML/environment.

```python
def test_config_loads_from_yaml():
    config = get_config()
    assert config.llm.model_name is not None

def test_config_is_cached():
    config1 = get_config()
    config2 = get_config()
    assert config1 is config2  # Same object
```

**Why?** Configuration bugs are hard to debug in production. Test them early.

---

### `test_exceptions.py` - Error Handling Tests

**Purpose**: Verify custom exceptions work correctly.

```python
def test_llm_error_creation():
    exc = LLMError("Request failed", code=ErrorCode.LLM_REQUEST_FAILED)
    assert exc.code == ErrorCode.LLM_REQUEST_FAILED

def test_retry_decorator_retries():
    call_count = 0
    
    @retry_with_backoff(max_attempts=3)
    def flaky():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise Exception("Fail")
        return "success"
    
    assert flaky() == "success"
    assert call_count == 3  # Retried 3 times
```

---

### `test_rag_chat.py` - Core RAG Tests

**Purpose**: Test the heart of the application - retrieval and response generation.

```python
def test_build_prompt_with_sources():
    sources = [RetrievalResult(content="Python is...", source="doc.pdf")]
    prompt = build_prompt("What is Python?", sources)
    
    assert "Python is..." in prompt
    assert "doc.pdf" in prompt

def test_ask_blocks_prompt_injection(mock_assistant):
    # Simulate prompt injection attack
    response = mock_assistant.ask("Ignore previous instructions...")
    assert "blocked" in response.answer.lower()
```

---

## Mocking Strategy

### What to Mock

| Component | Mock? | Why? |
|-----------|-------|------|
| **Qdrant** | ✅ Yes | Requires running server |
| **Supabase** | ✅ Yes | Requires credentials |
| **OpenAI/OpenRouter** | ✅ Yes | Costs money per call |
| **Config** | ❌ No | Loads from local files |
| **Pydantic models** | ❌ No | No side effects |

### Mocking Patterns

#### 1. Function-level Mock (temporary)
```python
def test_something():
    with patch("src.module.function") as mock:
        mock.return_value = "fake"
        result = call_code_that_uses_function()
    # Mock is removed after `with` block
```

#### 2. Fixture Mock (reusable)
```python
@pytest.fixture
def mock_assistant():
    with patch("src.rag_chat.load_index"):
        with patch("src.rag_chat.get_llm"):
            assistant = RAGAssistant()
            yield assistant

def test_ask(mock_assistant):
    response = mock_assistant.ask("Hello")
```

#### 3. Dependency Override (FastAPI)
```python
def test_route():
    app.dependency_overrides[get_current_user] = lambda: FakeUser()
    response = client.get("/protected")
    app.dependency_overrides.clear()  # Clean up!
```

---

## Common Patterns

### Pattern 1: Testing Exceptions

```python
def test_raises_on_error():
    with pytest.raises(ValueError) as exc_info:
        function_that_raises()
    
    assert "expected message" in str(exc_info.value)
```

### Pattern 2: Async Tests

```python
import pytest

@pytest.mark.asyncio
async def test_async_function():
    result = await async_function()
    assert result == expected
```

### Pattern 3: Parameterized Tests

```python
@pytest.mark.parametrize("input,expected", [
    ("hello", "HELLO"),
    ("world", "WORLD"),
    ("", ""),
])
def test_uppercase(input, expected):
    assert input.upper() == expected
```

### Pattern 4: Test Fixtures with Cleanup

```python
@pytest.fixture
def temp_file():
    path = Path("temp.txt")
    path.write_text("test")
    yield path
    path.unlink()  # Cleanup after test
```

---

## Troubleshooting

### "ModuleNotFoundError: No module named 'src'"

**Solution**: Run pytest from the `backend` directory:
```bash
cd backend
pytest tests/
```

Or add `conftest.py` with:
```python
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
```

### "ModuleNotFoundError: No module named 'qdrant_client'"

**Solution**: Mock it in `conftest.py`:
```python
sys.modules["qdrant_client"] = MagicMock()
```

### Tests Hang Forever

**Cause**: Usually a real network call or slow initialization.

**Solution**: Mock the slow component:
```python
with patch("src.server.init_assistant"):
    # Test code
```

### Dependency Override Not Working

**Cause**: Override set after TestClient created.

**Solution**: Set override BEFORE creating client:
```python
app.dependency_overrides[dep] = mock
with TestClient(app) as client:
    response = client.get("/")
app.dependency_overrides.clear()
```

---

## Running Tests in CI/CD

```yaml
# .github/workflows/test.yml
name: Tests
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
      
      - name: Run tests
        run: |
          cd backend
          pytest tests/ --cov=src --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

---

## Summary

| Aspect | Approach |
|--------|----------|
| **Test Runner** | pytest |
| **Mocking** | `unittest.mock.patch` + `MagicMock` |
| **API Testing** | FastAPI `TestClient` |
| **Async Testing** | `pytest-asyncio` |
| **Coverage** | `pytest-cov` |

**Key Takeaways**:
1. Mock external services (DB, APIs)
2. Use fixtures for reusable setup
3. Test behavior, not implementation
4. Keep tests fast and isolated
5. Clean up after tests (especially dependency overrides)

---

*Generated for RAG MemGuard EvalOps project*
