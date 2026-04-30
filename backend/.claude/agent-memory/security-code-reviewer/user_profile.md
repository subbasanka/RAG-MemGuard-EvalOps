---
name: User profile
description: Developer role and collaboration preferences for security reviews
type: user
---

Developer building a production RAG/LLM product with FastAPI backend. Security-aware — proactively rewrites auth modules and fixes CORS. Expects:
- Structured reports with CWE numbers, evidence code quotes, and remediation code examples
- Explicit "No issues found in [domain]" statements for clean domains
- Coverage of both the modified files AND their call sites in routes
- Findings should distinguish between confirmed reachable vulnerabilities and theoretical risks requiring further review
- No false positives — verify reachability before reporting
