---
name: Project architecture and auth patterns
description: Core architecture facts and auth design decisions observed in this RAG codebase
type: project
---

RAG MemGuard EvalOps backend — FastAPI + Python. Key security-relevant facts:

- Auth: Clerk JWT RS256 via PyJWKClient. `get_current_user` raises 401 on failure. `get_optional_user` silently returns None on bad token (intentional design, verified by request focus area).
- `_sanitize_user_id` strips `user_`, `-`, `_` then truncates to 16 chars and prepends `usr_`. This creates a collision space between distinct Clerk sub claims.
- `verify_aud: False` is intentional — Clerk JWTs do not always include an `aud` claim for backend APIs. Risk is low if JWKS validation is on.
- Dev fallback: when `CLERK_DOMAIN` is unset, JWT signature is NOT verified. This is gated on env var (attacker-inaccessible in server context). Warning is logged.
- CORS: `allow_origins=["*"]` + `allow_credentials=False` is correct for Bearer-only auth — cookies are irrelevant.
- Upload route (`/upload`, `/documents`, `/documents/{filename}`) manually calls `get_current_user` and swallows HTTPException — effectively making auth optional on document management endpoints.
- `/index/rebuild` POST endpoint has no authentication at all.
- `/guardrails/test` POST has no authentication, exposes guardrail internals to any caller.
- Supabase RLS enforced by `user_id` scoping in application layer; service key used server-side.

**Why:** Captured from auth.py + server.py security audit (2026-04-29).
**How to apply:** Use these facts to avoid re-investigating settled questions and focus on open risk areas in future reviews.
