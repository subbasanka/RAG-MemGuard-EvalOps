# Security Reviewer Agent Memory

- [Project architecture & auth patterns](project_architecture.md) — RAG app: Clerk JWT, Qdrant, Supabase RLS, OpenRouter; key auth anti-patterns found
- [Recurring security anti-patterns](anti_patterns.md) — Upload routes skip auth enforcement; unauthenticated admin endpoints; sanitize collision risk; f-string logging of PII
- [User profile](user_profile.md) — Developer building a RAG/LLM product; security-aware, writes structured reviews; wants CWE refs and remediation code
