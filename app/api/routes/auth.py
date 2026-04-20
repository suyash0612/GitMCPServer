"""
API routes for authentication and API key management
"""

import logging
import hashlib
import secrets
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session as DBSession
from datetime import datetime, timedelta
from typing import List
from uuid import UUID

from core.database import get_db
from core.config import settings
from api.middleware.auth import get_current_user
from api.schemas import APIKeyResponse, APIKeyListResponse, CreateAPIKeyRequest
from db.models import APIKey

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def generate_api_key() -> tuple[str, str]:
    """
    Generate a secure API key and its hash

    Returns:
        (full_key, key_hash) - Only return full key once to user
    """
    key_bytes = secrets.token_bytes(settings.api_key_length)
    key_str = secrets.token_urlsafe(32)
    full_key = f"{settings.api_key_prefix}{key_str}"
    key_hash = hashlib.sha256(full_key.encode()).hexdigest()
    return full_key, key_hash


@router.post("/keys", response_model=APIKeyResponse)
async def create_api_key(
    request: CreateAPIKeyRequest,
    user_id: UUID = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    """
    Create a new API key for the user

    ⚠️ **IMPORTANT**: The API key is only displayed once. Store it securely!

    - **name**: Optional friendly name
    - **expires_in_days**: Optional expiration (None = never expires)

    Returns the full API key only on creation. Use the key in Authorization header:
    ```
    Authorization: Bearer gitmcp_xxxxx
    ```
    """
    try:
        # Generate key
        full_key, key_hash = generate_api_key()
        key_preview = full_key[:20]  # First 20 chars for display

        # Calculate expiration
        expires_at = None
        if request.expires_in_days:
            expires_at = datetime.utcnow() + timedelta(days=request.expires_in_days)

        # Create API key record
        api_key = APIKey(
            user_id=user_id,
            key_hash=key_hash,
            key_preview=key_preview,
            created_at=datetime.utcnow(),
            expires_at=expires_at,
            status="active"
        )

        db.add(api_key)
        db.commit()
        db.refresh(api_key)

        logger.info(f"API key created for user {user_id}: {api_key.id}")

        return APIKeyResponse(
            id=api_key.id,
            key=full_key,  # Only shown once!
            key_preview=key_preview,
            name=request.name,
            created_at=api_key.created_at,
            expires_at=expires_at
        )

    except Exception as e:
        logger.error(f"Error creating API key: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to create API key")


@router.get("/keys", response_model=List[APIKeyListResponse])
async def list_api_keys(
    user_id: UUID = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    """
    List all API keys for the user

    ⚠️ **Note**: Full keys are not shown for security. Use the key from creation.
    """
    try:
        keys = db.query(APIKey).filter(APIKey.user_id == user_id).all()

        return [APIKeyListResponse.model_validate(k) for k in keys]

    except Exception as e:
        logger.error(f"Error listing API keys: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to list API keys")


@router.delete("/keys/{key_id}", response_model=dict)
async def revoke_api_key(
    key_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    """
    Revoke an API key (disable it permanently)

    ⚠️ **Warning**: This cannot be undone. Any integrations using this key will stop working.
    """
    try:
        api_key = db.query(APIKey).filter(
            APIKey.id == key_id,
            APIKey.user_id == user_id
        ).first()

        if not api_key:
            raise HTTPException(status_code=404, detail="API key not found")

        api_key.status = "revoked"
        db.commit()

        logger.info(f"API key revoked: {key_id} for user {user_id}")

        return {
            "status": "revoked",
            "key_id": str(key_id),
            "message": "API key has been revoked and cannot be used anymore"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error revoking API key: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to revoke API key")


@router.post("/keys/{key_id}/rotate", response_model=APIKeyResponse)
async def rotate_api_key(
    key_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    """
    Rotate an API key (revoke old, create new)

    This is useful if you think your key has been compromised.
    The old key will be revoked immediately.
    """
    try:
        old_key = db.query(APIKey).filter(
            APIKey.id == key_id,
            APIKey.user_id == user_id
        ).first()

        if not old_key:
            raise HTTPException(status_code=404, detail="API key not found")

        if old_key.status != "active":
            raise HTTPException(status_code=400, detail="Can only rotate active keys")

        # Revoke old key
        old_key.status = "revoked"

        # Create new key
        full_key, key_hash = generate_api_key()
        key_preview = full_key[:20]

        new_key = APIKey(
            user_id=user_id,
            key_hash=key_hash,
            key_preview=key_preview,
            created_at=datetime.utcnow(),
            expires_at=old_key.expires_at,
            status="active"
        )

        db.add(new_key)
        db.commit()
        db.refresh(new_key)

        logger.info(f"API key rotated for user {user_id}: {old_key.id} → {new_key.id}")

        return APIKeyResponse(
            id=new_key.id,
            key=full_key,
            key_preview=key_preview,
            name=old_key.key_preview,
            created_at=new_key.created_at,
            expires_at=new_key.expires_at
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rotating API key: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to rotate API key")
