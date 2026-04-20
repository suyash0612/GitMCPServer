"""
MCP Protocol routes - handle MCP initialize, tool calls, resource listing
"""

import logging
import json
from fastapi import APIRouter, HTTPException, Depends, Header
from sqlalchemy.orm import Session as DBSession
from typing import Optional, Dict, Any
from uuid import UUID
import redis

from core.database import get_db
from core.config import settings
from api.schemas import MCPRequest, MCPResponse
from db.models import Session as SessionModel, Server
from mcp_github_server import fetch_github_repo_info, clone_and_analyze_repo

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/mcp", tags=["mcp"])

# Redis client for session tracking
redis_client = redis.from_url(settings.redis_url)


async def verify_session_token(
    session_token: str,
    db: DBSession
) -> tuple[SessionModel, Server]:
    """Verify session token and return session + server"""
    session = db.query(SessionModel).filter(
        SessionModel.session_token == session_token
    ).first()

    if not session:
        raise HTTPException(status_code=401, detail="Invalid session token")

    if session.status not in ["running", "idle"]:
        raise HTTPException(status_code=400, detail="Session is not active")

    # Get server
    server = db.query(Server).filter(Server.id == session.server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    return session, server


@router.post("/initialize", response_model=MCPResponse)
async def mcp_initialize(
    request: MCPRequest,
    x_session_token: str = Header(..., alias="X-Session-Token"),
    db: DBSession = Depends(get_db)
):
    """
    Initialize MCP connection

    Header: X-Session-Token: <session_token>

    Request body:
    ```json
    {
        "type": "initialize",
        "clientInfo": {
            "name": "Claude Code",
            "version": "1.0.0"
        },
        "capabilities": {
            "tools": {},
            "resources": {},
            "prompts": {}
        }
    }
    ```
    """
    try:
        session, server = await verify_session_token(x_session_token, db)

        # Verify request type
        if request.type != "initialize":
            raise HTTPException(status_code=400, detail="Invalid request type")

        # Update activity
        from datetime import datetime
        session.last_activity = datetime.utcnow()
        db.commit()

        # Return MCP capabilities
        response = MCPResponse(
            type="initialize",
            status="success",
            content=[
                {
                    "type": "text",
                    "text": json.dumps({
                        "serverInfo": {
                            "name": "GitHub Repository MCP Server",
                            "version": "1.0.0",
                        },
                        "capabilities": {
                            "tools": [
                                {
                                    "name": "analyze_repo",
                                    "description": "Analyze the repository structure and content",
                                    "inputSchema": {
                                        "type": "object",
                                        "properties": {
                                            "path": {
                                                "type": "string",
                                                "description": "File path to analyze (optional)"
                                            }
                                        }
                                    }
                                },
                                {
                                    "name": "list_files",
                                    "description": "List files in the repository",
                                    "inputSchema": {
                                        "type": "object",
                                        "properties": {
                                            "limit": {
                                                "type": "integer",
                                                "description": "Max files to return"
                                            }
                                        }
                                    }
                                },
                                {
                                    "name": "get_readme",
                                    "description": "Get the README.md content",
                                    "inputSchema": {"type": "object"}
                                }
                            ],
                            "resources": [],
                            "prompts": []
                        }
                    })
                }
            ]
        )

        logger.info(f"MCP initialize: session {session.id} from {request.clientInfo.get('name')}")
        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in MCP initialize: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to initialize MCP connection")


@router.post("/tools/call", response_model=MCPResponse)
async def mcp_call_tool(
    request: MCPRequest,
    x_session_token: str = Header(..., alias="X-Session-Token"),
    db: DBSession = Depends(get_db)
):
    """
    Call an MCP tool

    Header: X-Session-Token: <session_token>

    Request body:
    ```json
    {
        "type": "tools/call",
        "name": "analyze_repo",
        "arguments": {}
    }
    ```
    """
    try:
        session, server = await verify_session_token(x_session_token, db)

        # Verify request type
        if request.type != "tools/call":
            raise HTTPException(status_code=400, detail="Invalid request type")

        tool_name = request.name
        arguments = request.arguments or {}

        # Update activity
        from datetime import datetime
        session.last_activity = datetime.utcnow()

        # Log request
        from db.models import RequestLog
        log_entry = RequestLog(
            session_id=session.id,
            user_id=session.user_id,
            request_type="tools/call",
            request_body={
                "tool": tool_name,
                "arguments": arguments
            },
            response_status=200,
            timestamp=datetime.utcnow()
        )
        db.add(log_entry)
        db.commit()

        # Call the appropriate tool
        if tool_name == "analyze_repo":
            result = await _tool_analyze_repo(server.repo_url, arguments)
        elif tool_name == "list_files":
            result = await _tool_list_files(server.repo_url, arguments)
        elif tool_name == "get_readme":
            result = await _tool_get_readme(server.repo_url, arguments)
        else:
            raise HTTPException(status_code=400, detail=f"Unknown tool: {tool_name}")

        response = MCPResponse(
            type="tools/result",
            status="success",
            content=[
                {
                    "type": "text",
                    "text": json.dumps(result)
                }
            ]
        )

        logger.info(f"MCP tool call: {tool_name} in session {session.id}")
        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in MCP tool call: {e}", exc_info=True)
        return MCPResponse(
            type="tools/result",
            status="error",
            content=[
                {
                    "type": "text",
                    "text": f"Error calling tool: {str(e)}"
                }
            ]
        )


@router.get("/resources/list", response_model=MCPResponse)
async def mcp_list_resources(
    x_session_token: str = Header(..., alias="X-Session-Token"),
    db: DBSession = Depends(get_db)
):
    """
    List available resources for the repository

    Header: X-Session-Token: <session_token>
    """
    try:
        session, server = await verify_session_token(x_session_token, db)

        from datetime import datetime
        session.last_activity = datetime.utcnow()
        db.commit()

        response = MCPResponse(
            type="resources/list",
            status="success",
            content=[
                {
                    "type": "text",
                    "text": json.dumps({
                        "resources": [
                            {
                                "uri": f"repo://{server.repo_name}/README.md",
                                "name": "README",
                                "description": "Repository README file"
                            },
                            {
                                "uri": f"repo://{server.repo_name}/package.json",
                                "name": "Package.json",
                                "description": "Dependencies and metadata"
                            }
                        ]
                    })
                }
            ]
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing resources: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to list resources")


# ============ Tool Implementations ============

async def _tool_analyze_repo(repo_url: str, arguments: Dict[str, Any]) -> Dict:
    """Analyze repository structure"""
    try:
        repo_info = fetch_github_repo_info(repo_url)

        if "error" in repo_info:
            return {"error": repo_info["error"]}

        return {
            "status": "success",
            "repo_name": repo_info.get("repo"),
            "owner": repo_info.get("owner"),
            "description": repo_info.get("description"),
            "language": repo_info.get("language"),
            "stars": repo_info.get("stars"),
            "topics": repo_info.get("topics"),
            "readme_preview": repo_info.get("readme", "")[:500]
        }
    except Exception as e:
        return {"error": str(e)}


async def _tool_list_files(repo_url: str, arguments: Dict[str, Any]) -> Dict:
    """List files in repository"""
    try:
        limit = arguments.get("limit", 20)
        analysis = clone_and_analyze_repo(repo_url, max_files=limit)

        if "error" in analysis:
            return {"error": analysis["error"]}

        return {
            "status": "success",
            "file_count": analysis.get("file_count"),
            "sample_files": analysis.get("sample_files", []),
            "commits": analysis.get("commits")
        }
    except Exception as e:
        return {"error": str(e)}


async def _tool_get_readme(repo_url: str, arguments: Dict[str, Any]) -> Dict:
    """Get README content"""
    try:
        repo_info = fetch_github_repo_info(repo_url)

        if "error" in repo_info:
            return {"error": repo_info["error"]}

        return {
            "status": "success",
            "content": repo_info.get("readme", "No README found"),
            "repo_url": repo_url
        }
    except Exception as e:
        return {"error": str(e)}
