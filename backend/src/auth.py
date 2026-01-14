"""Clerk authentication module for FastAPI.

Provides JWT verification for Clerk-authenticated requests.
"""

import os
from typing import Optional
from functools import lru_cache

import jwt
from jwt import PyJWKClient
from fastapi import Depends, HTTPException, Header, status
from pydantic import BaseModel

from src.logging_config import get_logger

logger = get_logger(__name__)


class ClerkUser(BaseModel):
    """Authenticated user from Clerk JWT."""
    user_id: str
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None


class ClerkAuthConfig(BaseModel):
    """Clerk authentication configuration."""
    enabled: bool = True
    publishable_key: str = ""
    secret_key: str = ""
    jwks_url: str = ""


@lru_cache(maxsize=1)
def get_clerk_config() -> ClerkAuthConfig:
    """Get Clerk configuration from environment."""
    publishable_key = os.getenv("CLERK_PUBLISHABLE_KEY", "")
    
    # Extract domain from publishable key if available
    # Format: pk_test_xxx or pk_live_xxx
    jwks_url = ""
    if publishable_key:
        # Clerk JWKS URL format
        # For frontend API keys, we need to use the Clerk domain
        clerk_domain = os.getenv("CLERK_DOMAIN", "")
        if clerk_domain:
            jwks_url = f"https://{clerk_domain}/.well-known/jwks.json"
    
    return ClerkAuthConfig(
        enabled=bool(publishable_key),
        publishable_key=publishable_key,
        secret_key=os.getenv("CLERK_SECRET_KEY", ""),
        jwks_url=jwks_url,
    )


@lru_cache(maxsize=1)
def get_jwks_client() -> Optional[PyJWKClient]:
    """Get cached JWKS client for Clerk."""
    config = get_clerk_config()
    if not config.jwks_url:
        return None
    return PyJWKClient(config.jwks_url, cache_keys=True)


def verify_clerk_token(token: str) -> dict:
    """Verify a Clerk JWT token.
    
    Args:
        token: JWT token from Authorization header.
        
    Returns:
        Decoded token payload.
        
    Raises:
        HTTPException: If token is invalid.
    """
    config = get_clerk_config()
    jwks_client = get_jwks_client()
    
    if not jwks_client:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication not configured (missing CLERK_DOMAIN)",
        )
    
    try:
        # Get signing key from JWKS
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        
        # Decode and verify token
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            options={"verify_aud": False},  # Clerk doesn't always set audience
        )
        
        return payload
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError as e:
        logger.warning("Invalid token", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    authorization: str = Header(None, description="Bearer token"),
) -> ClerkUser:
    """FastAPI dependency to get authenticated user.
    
    Usage:
        @app.get("/protected")
        async def protected_route(user: ClerkUser = Depends(get_current_user)):
            return {"user_id": user.user_id}
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Extract token from "Bearer <token>"
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format. Use: Bearer <token>",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = parts[1]
    payload = verify_clerk_token(token)
    
    # Extract user info from Clerk JWT claims
    return ClerkUser(
        user_id=payload.get("sub", ""),
        email=payload.get("email"),
        first_name=payload.get("first_name"),
        last_name=payload.get("last_name"),
    )


async def get_optional_user(
    authorization: str = Header(None, description="Bearer token"),
) -> Optional[ClerkUser]:
    """FastAPI dependency for optional authentication.
    
    Returns None if no token provided, user if valid token.
    
    Usage:
        @app.get("/public-or-private")
        async def route(user: Optional[ClerkUser] = Depends(get_optional_user)):
            if user:
                return {"message": f"Hello {user.user_id}"}
            return {"message": "Hello anonymous"}
    """
    if not authorization:
        return None
    
    try:
        return await get_current_user(authorization)
    except HTTPException:
        return None


def require_auth():
    """Dependency that requires authentication.
    
    Usage in router:
        router = APIRouter(dependencies=[Depends(require_auth())])
    """
    return Depends(get_current_user)
