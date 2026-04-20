"""
API routes for server management
"""

import logging
from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from core.database import get_db
from api.middleware.auth import get_current_user
from api.schemas import (
    CreateServerRequest, ServerResponse, ServerListResponse,
    SetupInstructionsResponse, ErrorResponse
)
from db.models import Server, APIKey
from mcp_github_server import fetch_github_repo_info

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/servers", tags=["servers"])


@router.post("/create", response_model=ServerResponse)
async def create_server(
    request: CreateServerRequest,
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new MCP server for a GitHub repository

    - **github_url**: GitHub repository URL (e.g., https://github.com/facebook/react)
    - **name**: Optional friendly name for this server
    """
    try:
        # Verify repository exists
        repo_info = fetch_github_repo_info(str(request.github_url))
        if "error" in repo_info:
            raise HTTPException(status_code=400, detail=repo_info["error"])

        # Check if server already exists for this user
        existing = db.query(Server).filter(
            Server.user_id == user_id,
            Server.repo_url == str(request.github_url)
        ).first()

        if existing:
            raise HTTPException(status_code=400, detail="Server already exists for this repository")

        # Get user's API key
        api_key = db.query(APIKey).filter(
            APIKey.user_id == user_id,
            APIKey.status == "active"
        ).first()

        if not api_key:
            raise HTTPException(status_code=400, detail="No active API key found")

        # Create server
        server = Server(
            api_key_id=api_key.id,
            user_id=user_id,
            repo_url=str(request.github_url),
            repo_name=repo_info.get("repo"),
            repo_owner=repo_info.get("owner"),
            status="created",
            metadata=repo_info
        )

        db.add(server)
        db.commit()
        db.refresh(server)

        logger.info(f"Server created: {server.id} for user {user_id}")

        return ServerResponse.model_validate(server)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating server: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to create server")


@router.get("", response_model=ServerListResponse)
async def list_servers(
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100)
):
    """
    List all servers for the current user

    - **skip**: Number of servers to skip
    - **limit**: Maximum number of servers to return
    """
    try:
        query = db.query(Server).filter(Server.user_id == user_id)
        total = query.count()

        servers = query.offset(skip).limit(limit).all()

        return ServerListResponse(
            servers=[ServerResponse.model_validate(s) for s in servers],
            total=total,
            page=skip // limit,
            limit=limit
        )

    except Exception as e:
        logger.error(f"Error listing servers: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to list servers")


@router.get("/{server_id}", response_model=ServerResponse)
async def get_server(
    server_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get server details"""
    try:
        server = db.query(Server).filter(
            Server.id == server_id,
            Server.user_id == user_id
        ).first()

        if not server:
            raise HTTPException(status_code=404, detail="Server not found")

        return ServerResponse.model_validate(server)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting server: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get server")


@router.delete("/{server_id}", response_model=dict)
async def delete_server(
    server_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a server and all associated sessions"""
    try:
        server = db.query(Server).filter(
            Server.id == server_id,
            Server.user_id == user_id
        ).first()

        if not server:
            raise HTTPException(status_code=404, detail="Server not found")

        # TODO: Cleanup all active sessions for this server

        db.delete(server)
        db.commit()

        logger.info(f"Server deleted: {server_id}")

        return {"status": "deleted", "server_id": str(server_id)}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting server: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to delete server")


@router.get("/{server_id}/setup-instructions", response_model=SetupInstructionsResponse)
async def get_setup_instructions(
    server_id: UUID,
    platform: str = Query("claude-code", regex="^(claude-code|copilot-studio|windsurf|nimbalyst)$"),
    user_id: UUID = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get setup instructions for integrating with AI tools

    - **platform**: Target platform (claude-code, copilot-studio, windsurf, nimbalyst)
    """
    try:
        server = db.query(Server).filter(
            Server.id == server_id,
            Server.user_id == user_id
        ).first()

        if not server:
            raise HTTPException(status_code=404, detail="Server not found")

        # TODO: Generate platform-specific setup instructions

        return SetupInstructionsResponse(
            server_id=server.id,
            session_id="",  # Will be filled by session creation
            api_key="",  # Will be filled by session creation
            public_url="",  # Will be filled by session creation
            instructions={
                "platform": platform,
                "steps": ["TODO: Implement setup instructions"],
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting setup instructions: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get setup instructions")
