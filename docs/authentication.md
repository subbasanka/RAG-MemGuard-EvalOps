# 🔐 Authentication Documentation

RAG MemGuard EvalOps uses [Clerk](https://clerk.com) for user authentication.

## Overview

```
┌─────────────┐    JWT Token    ┌─────────────┐
│   Frontend  │ ─────────────▶  │   Backend   │
│  (Clerk UI) │                 │  (Verify)   │
└─────────────┘                 └─────────────┘
```

## Setup

### 1. Create Clerk Account

1. Go to [clerk.com](https://clerk.com) and create an account
2. Create a new application
3. Get your API keys from the [Dashboard](https://dashboard.clerk.com/last-active?path=api-keys)

### 2. Frontend Configuration

Add to `frontend/.env.local`:

```bash
VITE_CLERK_PUBLISHABLE_KEY=pk_test_xxxxxxxxxxxxx
```

### 3. Backend Configuration

Add to `backend/.env`:

```bash
CLERK_DOMAIN=your-app.clerk.accounts.dev
```

> Find your domain in Clerk Dashboard → Settings → Domains

## Frontend Components

### ClerkProvider (main.tsx)

Wraps the app with Clerk context:

```tsx
import { ClerkProvider } from '@clerk/clerk-react';

<ClerkProvider publishableKey={PUBLISHABLE_KEY}>
  <App />
</ClerkProvider>
```

### Sign-In Page (App.tsx)

Shows sign-in/sign-up when user is not authenticated:

```tsx
import { SignedIn, SignedOut, SignInButton, SignUpButton } from '@clerk/clerk-react';

<SignedOut>
  <SignInButton mode="modal">Sign In</SignInButton>
  <SignUpButton mode="modal">Create Account</SignUpButton>
</SignedOut>
<SignedIn>
  <AuthenticatedApp />
</SignedIn>
```

### UserButton (Layout.tsx)

Displays user avatar with dropdown menu:

```tsx
import { UserButton } from '@clerk/clerk-react';

<UserButton afterSignOutUrl="/" />
```

### Token Sync (useAuth.ts)

Automatically syncs Clerk JWT with API client:

```tsx
import { useAuthSetup } from './hooks/useAuth';

function App() {
  useAuthSetup(); // Syncs token with API client
  return <YourApp />;
}
```

## Backend Authentication

### auth.py Module

| Function | Description |
|----------|-------------|
| `get_current_user()` | FastAPI dependency - requires auth |
| `get_optional_user()` | FastAPI dependency - optional auth |
| `verify_clerk_token()` | Verifies JWT signature |
| `ClerkUser` | User model with user_id, email, etc. |

### Usage in Routes

**Required authentication:**

```python
from src.auth import get_current_user, ClerkUser
from fastapi import Depends

@router.post("/protected")
async def protected_route(user: ClerkUser = Depends(get_current_user)):
    return {"user_id": user.user_id}
```

**Optional authentication:**

```python
from src.auth import get_optional_user, ClerkUser
from typing import Optional

@router.get("/public")
async def public_route(user: Optional[ClerkUser] = Depends(get_optional_user)):
    if user:
        return {"message": f"Hello {user.user_id}"}
    return {"message": "Hello anonymous"}
```

**Router-level auth:**

```python
from src.auth import require_auth

router = APIRouter(dependencies=[require_auth()])
```

## API Request Format

Frontend sends JWT in Authorization header:

```
POST /query/stream
Headers:
  Content-Type: application/json
  Authorization: Bearer eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...
Body:
  {"query": "your question"}
```

## JWT Claims

Clerk JWT contains:

| Claim | Description |
|-------|-------------|
| `sub` | User ID (e.g., `user_2abc123`) |
| `email` | User's email |
| `first_name` | First name |
| `last_name` | Last name |

## Files

| File | Purpose |
|------|---------|
| `frontend/src/main.tsx` | ClerkProvider wrapper |
| `frontend/src/App.tsx` | Sign-in/sign-out UI |
| `frontend/src/hooks/useAuth.ts` | Token sync hook |
| `frontend/src/api/client.ts` | API client with auth headers |
| `frontend/src/components/Layout.tsx` | UserButton component |
| `backend/src/auth.py` | JWT verification |
| `backend/src/config.py` | ClerkSettings |

## Troubleshooting

### "Clerk not configured" warning

Missing `VITE_CLERK_PUBLISHABLE_KEY` in frontend. App works without auth.

### "Authentication not configured (missing CLERK_DOMAIN)"

Missing `CLERK_DOMAIN` in backend `.env`.

### Token expired

Tokens auto-refresh every 60 seconds via `useAuthSetup()`.
