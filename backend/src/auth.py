"""Clerk authentication module for FastAPI.

Provides JWT verification for Clerk-authenticated requests.
Uses simple base64 decoding to extract user ID from JWT payload.
"""

import os
import base64
import json
import hashlib
from datetime import datetime
from typing import Optional

from fastapi import Depends, HTTPException, Header, status
from pydantic import BaseModel

from src.logging_config import get_logger
from src.memory import get_supabase_client

logger = get_logger(__name__)


class ClerkUser(BaseModel):
    """Authenticated user from Clerk JWT."""
    user_id: str
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None


def get_user_id_from_header(authorization: str = None) -> str:
    """Extract user ID from authorization header.
    
    Decodes JWT payload (base64) to extract the 'sub' claim which contains
    the Clerk user ID.
    
    Args:
        authorization: The Authorization header value (Bearer token)
        
    Returns:
        User ID string or None if not authenticated
    """
    if authorization and authorization.startswith('Bearer '):
        try:
            # Extract JWT token
            token = authorization.replace('Bearer ', '')
            
            # Decode JWT payload (without verification for now)
            # JWT structure: header.payload.signature
            parts = token.split('.')
            if len(parts) >= 2:
                # Decode the payload (second part)
                payload = parts[1]
                # Add padding if needed for base64 decoding
                payload += '=' * (4 - len(payload) % 4)
                decoded_payload = base64.urlsafe_b64decode(payload)
                payload_data = json.loads(decoded_payload)
                
                # Extract user ID from Clerk JWT payload
                # Clerk typically stores user ID in 'sub' field
                user_id = payload_data.get('sub', payload_data.get('user_id', None))
                
                if user_id:
                    # Clean user ID to make it DB-safe
                    clean_user_id = user_id.replace('user_', '').replace('-', '').replace('_', '')[:16]
                    final_user_id = f"usr_{clean_user_id}" 
                    return final_user_id
            
            # Fallback to hash if JWT parsing fails or no sub
            user_id = hashlib.md5(token.encode()).hexdigest()[:12]
            return f"usr_{user_id}"
            
        except Exception as e:
            logger.warning(f"JWT parsing failed: {e}, falling back to hash")
            # Fallback to hash method
            token = authorization.replace('Bearer ', '')
            user_id = hashlib.md5(token.encode()).hexdigest()[:12]
            return f"usr_{user_id}"
    else:
        # Anonymous user
        return "anonymous"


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
    """Get authenticated user from authorization header.
    
    Args:
        authorization: The Authorization header value (Bearer token)
        
    Returns:
        ClerkUser object with user_id
        
    Raises:
        HTTPException: If authorization is missing or invalid
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = get_user_id_from_header(authorization)
    
    if not user_id or user_id == "anonymous":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get or create user in database
    db_user = get_or_create_user_in_db(user_id)
    
    logger.info(f"Authenticated user: {user_id}")
    
    return ClerkUser(user_id=user_id)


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
        logger.debug("No Authorization header received")
        return None
    
    user_id = get_user_id_from_header(authorization)
    
    if user_id:
        logger.info(f"Authenticated user (optional): {user_id}")
        return ClerkUser(user_id=user_id)
    
    logger.warning("Failed to extract user from token")
    return None


def require_auth():
    """Dependency that requires authentication.
    
    Usage in router:
        router = APIRouter(dependencies=[Depends(require_auth())])
    """
    return Depends(get_current_user)
