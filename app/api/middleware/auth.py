"""
Authentication middleware for API key validation
"""

import hashlib
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthCredentials
from sqlalchemy.orm import Session
from typing import Optional, Tuple
from uuid import UUID
from datetime import datetime

from core.database import get_db
from db.models import APIKey


security = HTTPBearer()


async def verify_api_key(
    credentials: HTTPAuthCredentials,
    db: Session = Depends(get_db)
) -> Tuple[UUID, APIKey]:
    """
    Verify API key and return user_id and key record

    Expected header format:
    Authorization: Bearer gitmcp_xxxxx
    """
    api_key = credentials.credentials

    if not api_key.startswith("gitmcp_"):
        raise HTTPException(status_code=401, detail="Invalid API key format")

    # Hash the key to look up in database
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()

    # Find key in database
    db_key = db.query(APIKey).filter(
        APIKey.key_hash == key_hash,
        APIKey.status == "active"
    ).first()

    if not db_key:
        raise HTTPException(status_code=401, detail="API key not found or revoked")

    # Check expiration
    if db_key.expires_at and db_key.expires_at < datetime.utcnow():
        raise HTTPException(status_code=401, detail="API key expired")

    # Update last_used
    db_key.last_used = datetime.utcnow()
    db.commit()

    return db_key.user_id, db_key


def get_current_user(
    credentials: HTTPAuthCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> UUID:
    """Dependency to get current authenticated user"""
    user_id, _ = verify_api_key(credentials, db)
    return user_id


async def get_current_user_with_key(
    credentials: HTTPAuthCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> Tuple[UUID, APIKey]:
    """Dependency to get current user and API key record"""
    return await verify_api_key(credentials, db)
