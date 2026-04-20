"""
API routes for session management
"""

import logging
from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session as DBSession
from typing import List
from uuid import UUID
import redis

from core.database import get_db
from core.config import settings
from api.middleware.auth import get_current_user
from api.schemas import (
    StartSessionRequest, SessionResponse, SessionListResponse,
    EndSessionRequest
)
from core.session_manager import SessionManager
from core.container_manager import ContainerManager
from db.models import Session, Server, SessionStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/sessions", tags=["sessions"])

# Initialize clients
redis_client = redis.from_url(settings.redis_url)


@router.post("/start", response_model=SessionResponse)
async def start_session(
    request: StartSessionRequest,
    user_id: UUID = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    """
    Start a new session for a server

    This will:
    1. Create a session record
    2. Spawn an MCP server container
    3. Return connection details
    4. Schedule auto-cleanup based on timeout
    """
    try:
        # Verify server exists and belongs to user
        server = db.query(Server).filter(
            Server.id == request.server_id,
            Server.user_id == user_id
        ).first()

        if not server:
            raise HTTPException(status_code=404, detail="Server not found")

        # Check user's concurrent session limit
        active_sessions = db.query(Session).filter(
            Session.user_id == user_id,
            Session.status.in_([SessionStatus.RUNNING, SessionStatus.CREATED])
        ).count()

        if active_sessions >= settings.max_concurrent_sessions_per_user:
            raise HTTPException(
                status_code=429,
                detail=f"Maximum concurrent sessions ({settings.max_concurrent_sessions_per_user}) reached"
            )

        # Create session manager
        session_manager = SessionManager(db, redis_client)

        # Create session in database
        session = await session_manager.create_session(server.id, user_id)

        # Spawn container
        container_manager = ContainerManager()
        container_result = await container_manager.spawn_container(
            server_id=server.id,
            session_id=session.id,
            repo_url=server.repo_url,
            api_key=server.api_key.key_hash  # Use hashed key
        )

        if container_result["status"] != "running":
            raise HTTPException(
                status_code=500,
                detail=f"Failed to spawn container: {container_result.get('error')}"
            )

        # Start session (mark as running)
        public_url = f"http://localhost:3000/api/v1/mcp/{session.id}"
        session = await session_manager.start_session(
            session,
            container_result["container_id"],
            public_url
        )

        logger.info(f"Session started: {session.id} -> {container_result['container_id']}")

        return SessionResponse.model_validate(session)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting session: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to start session")


@router.get("", response_model=SessionListResponse)
async def list_sessions(
    user_id: UUID = Depends(get_current_user),
    db: DBSession = Depends(get_db),
    status: str = Query(None, regex="^(created|running|idle|terminating|terminated|error)$"),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100)
):
    """
    List sessions for the current user

    - **status**: Filter by session status
    - **skip**: Number of sessions to skip
    - **limit**: Maximum number of sessions to return
    """
    try:
        query = db.query(Session).filter(Session.user_id == user_id)

        if status:
            query = query.filter(Session.status == status)

        total = query.count()
        sessions = query.offset(skip).limit(limit).all()

        return SessionListResponse(
            sessions=[SessionResponse.model_validate(s) for s in sessions],
            total=total,
            page=skip // limit,
            limit=limit
        )

    except Exception as e:
        logger.error(f"Error listing sessions: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to list sessions")


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    """Get session details"""
    try:
        session = db.query(Session).filter(
            Session.id == session_id,
            Session.user_id == user_id
        ).first()

        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        return SessionResponse.model_validate(session)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get session")


@router.post("/{session_id}/end", response_model=SessionResponse)
async def end_session(
    session_id: UUID,
    request: EndSessionRequest,
    user_id: UUID = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    """
    End a session and cleanup resources

    - **reason**: Optional reason for ending (user_request, maintenance, etc.)
    """
    try:
        session = db.query(Session).filter(
            Session.id == session_id,
            Session.user_id == user_id
        ).first()

        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        if session.status == SessionStatus.TERMINATED:
            raise HTTPException(status_code=400, detail="Session already terminated")

        # Cleanup session
        session_manager = SessionManager(db, redis_client)
        reason = request.reason or "user_request"
        session = await session_manager.end_session(session_id, reason)

        logger.info(f"Session ended: {session_id} by user {user_id}")

        return SessionResponse.model_validate(session)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error ending session: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to end session")


@router.post("/{session_id}/heartbeat", response_model=SessionResponse)
async def session_heartbeat(
    session_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: DBSession = Depends(get_db)
):
    """
    Send heartbeat to keep session alive

    This resets the inactivity timeout. Call periodically to prevent auto-cleanup.
    """
    try:
        session = db.query(Session).filter(
            Session.id == session_id,
            Session.user_id == user_id
        ).first()

        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        if session.status != SessionStatus.RUNNING:
            raise HTTPException(status_code=400, detail="Session is not running")

        # Update activity
        session_manager = SessionManager(db, redis_client)
        session = await session_manager.update_activity(session_id)

        return SessionResponse.model_validate(session)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating session activity: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to update activity")
