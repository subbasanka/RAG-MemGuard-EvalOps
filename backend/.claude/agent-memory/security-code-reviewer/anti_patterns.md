---
name: Recurring security anti-patterns
description: Anti-patterns and vulnerability patterns observed repeatedly in this codebase
type: project
---

Patterns found in this codebase that recur and should be checked in future reviews:

1. **Manual auth in route handlers** — upload.py, documents routes manually call `get_current_user` inside try/except and swallow HTTPException, making auth effectively optional. Pattern: `if authorization: try: user = await get_current_user(...)  except HTTPException: pass`. Should use FastAPI Depends with proper dependency.

2. **Unauthenticated admin-class endpoints** — `/index/rebuild` (POST) has zero auth, allows any caller to trigger resource-intensive background rebuild. `/guardrails/test` similarly unauthenticated.

3. **`_sanitize_user_id` collision risk** — strips `user_`, `-`, `_` and truncates to 16 chars before prepending `usr_`. Two different Clerk `sub` values can map to the same sanitized ID if they differ only in stripped chars or share a 16-char prefix. Check any new user_id handling code for this.

4. **f-string logging of PII-adjacent values** — `logger.info(f"User authenticated: {user.user_id}")`, `logger.info(f"Persisted chat interaction for user {user.user_id}")`. user_id is not PII but the pattern opens risk if content fields are logged similarly.

5. **No file size limit on upload** — `content = await file.read()` with no prior size check; entire file is read into memory before any limit is enforced.

6. **Exception masking in error handlers** — `except Exception as e: raise HTTPException(status_code=500, detail=f"Internal error: {e}")` leaks exception message strings to clients in query.py streaming route.

**Why:** Observed across upload.py, query.py, auth.py review on 2026-04-29.
**How to apply:** Flag these patterns immediately when seen in any new or modified file.
