"""Clerk authentication module for FastAPI.

Provides JWT verification for Clerk-authenticated requests.
Verifies RS256 signatures via Clerk's JWKS endpoint when CLERK_DOMAIN is set.
Falls back to unverified decode in development (clerk.enabled = False) with a warning.
"""

import base64
import json
from datetime import datetime
from typing import Optional

import jwt
from jwt import PyJWKClient, InvalidTokenError

from fastapi import Depends, HTTPException, Header, status
from pydantic import BaseModel

from src.logging_config import get_logger
from src.memory import get_supabase_client

logger = get_logger(__name__)

_jwks_client: Optional[PyJWKClient] = None


def _get_jwks_client() -> Optional[PyJWKClient]:
    global _jwks_client
    if _jwks_client is None:
        from src.config import get_config
        config = get_config()
        if config.clerk.enabled and config.clerk.domain:
            jwks_url = f"https://{config.clerk.domain}/.well-known/jwks.json"
            _jwks_client = PyJWKClient(jwks_url, cache_keys=True)
    return _jwks_client


class ClerkUser(BaseModel):
    """Authenticated user from Clerk JWT."""
    user_id: str
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None


def _sanitize_user_id(raw: str) -> str:
    clean = raw.replace("user_", "").replace("-", "").replace("_", "")[:16]
    return f"usr_{clean}"


def _verify_token(token: str) -> dict:
    """Verify JWT signature and return payload.

    When Clerk is configured: full RS256 cryptographic verification via JWKS.
    When Clerk is not configured (dev mode): decode without signature check,
    logging a prominent warning so the gap is never silent.
    """
    client = _get_jwks_client()
    if client is not None:
        signing_key = client.get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            options={"verify_aud": False},
        )

    # Dev / no-Clerk path — decode only, never in production
    logger.warning(
        "CLERK_DOMAIN not configured — JWT signature is NOT verified. "
        "Set CLERK_DOMAIN in .env before deploying to production."
    )
    parts = token.split(".")
    if len(parts) < 2:
        raise InvalidTokenError("Malformed JWT: expected at least two segments")
    padded = parts[1] + "=" * (4 - len(parts[1]) % 4)
    return json.loads(base64.urlsafe_b64decode(padded))


def get_user_id_from_header(authorization: Optional[str]) -> str:
    """Extract and return a sanitized user ID from the Authorization header.

    Raises HTTPException (401) if the header is absent, the token is malformed,
    or the 'sub' claim is missing.
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization[len("Bearer "):]
    try:
        payload = _verify_token(token)
    except InvalidTokenError as exc:
        logger.warning("JWT verification failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    raw_id = payload.get("sub") or payload.get("user_id")
    if not raw_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing subject claim",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return _sanitize_user_id(raw_id)


def get_or_create_user_in_db(user_id: str) -> dict:
    """Get user from Supabase or create if doesn't exist.
    
    Args:
        user_id: The user ID to look up or create
        
    Returns:
        User dict from database
    """
    client = get_supabase_client()
    if not client:
        logger.warning("Supabase not configured, skipping user DB operations")
        return {"user_id": user_id}
    
    try:
        # Try to get user from database
        result = client.table("users").select("*").eq("user_id", user_id).execute()
        
        if result.data and len(result.data) > 0:
            logger.debug(f"User found in database: {user_id}")
            return result.data[0]
        
        # Create new user if doesn't exist
        logger.info(f"User not found, creating new user: {user_id}")
        new_user = {
            "user_id": user_id,
            "clerk_user_id": user_id,
            "email": "",
            "display_name": "User",
            "auth_provider": "clerk",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }
        
        result = client.table("users").insert(new_user).execute()
        logger.info(f"Successfully created new user: {user_id}")
        return result.data[0] if result.data else new_user
        
    except Exception as e:
        logger.error(f"Error with user DB operation for {user_id}: {e}", exc_info=True)
        # Return basic user dict even if DB fails
        return {"user_id": user_id}


async def get_current_user(authorization: Optional[str] = Header(None)) -> ClerkUser:
    """FastAPI dependency — requires a valid authenticated user."""
    user_id = get_user_id_from_header(authorization)
    db_user = get_or_create_user_in_db(user_id)
    logger.info("Authenticated user: %s", user_id)
    return ClerkUser(user_id=user_id)


async def get_optional_user(
    authorization: Optional[str] = Header(None),
) -> Optional[ClerkUser]:
    """FastAPI dependency — returns None when no Authorization header is present."""
    if not authorization:
        return None
    try:
        user_id = get_user_id_from_header(authorization)
    except HTTPException:
        logger.warning("Optional auth: invalid token, treating as anonymous")
        return None
    logger.info("Authenticated user (optional): %s", user_id)
    return ClerkUser(user_id=user_id)


def require_auth():
    """Dependency that requires authentication.
    
    Usage in router:
        router = APIRouter(dependencies=[Depends(require_auth())])
    """
    return Depends(get_current_user)
