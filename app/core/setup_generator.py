"""
Generate platform-specific setup instructions for AI tools
"""

from typing import Dict, Any
from uuid import UUID


def generate_setup_instructions(
    server_id: UUID,
    session_id: UUID,
    api_key: str,
    public_url: str,
    platform: str
) -> Dict[str, Any]:
    """
    Generate setup instructions for different AI platforms

    Platforms: claude-code, copilot-studio, windsurf, nimbalyst
    """
    if platform == "claude-code":
        return _claude_code_instructions(server_id, session_id, api_key, public_url)
    elif platform == "copilot-studio":
        return _copilot_studio_instructions(server_id, session_id, api_key, public_url)
    elif platform == "windsurf":
        return _windsurf_instructions(server_id, session_id, api_key, public_url)
    elif platform == "nimbalyst":
        return _nimbalyst_instructions(server_id, session_id, api_key, public_url)
    else:
        return {"error": f"Unknown platform: {platform}"}


def _claude_code_instructions(
    server_id: UUID,
    session_id: UUID,
    api_key: str,
    public_url: str
) -> Dict[str, Any]:
    """Claude Code (VS Code) setup"""
    return {
        "platform": "claude-code",
        "steps": [
            "1. Open VS Code with Claude Code extension",
            "2. Click the Claude Code icon in the sidebar",
            "3. Go to Settings → Extensions → Claude Code → MCP Servers",
            "4. Click 'Add MCP Server'",
            "5. Paste the configuration JSON below",
            "6. Click Save and reload VS Code",
            "7. Start chatting! Ask Claude about the repository",
        ],
        "mcp_config": {
            "type": "sse",
            "url": f"{public_url}/api/v1/mcp",
            "auth": {
                "type": "bearer",
                "token": api_key
            },
            "headers": {
                "X-Session-Token": str(session_id)
            }
        },
        "config_json": {
            "mcpServers": {
                f"github-{server_id}": {
                    "command": "curl",
                    "args": [
                        "-s",
                        "-H", f"Authorization: Bearer {api_key}",
                        "-H", f"X-Session-Token: {session_id}",
                        f"{public_url}/api/v1/mcp/initialize"
                    ],
                    "env": {
                        "MCP_API_KEY": api_key,
                        "MCP_SESSION_TOKEN": str(session_id),
                        "MCP_ENDPOINT": public_url
                    }
                }
            }
        },
        "example_questions": [
            "What does this repository do?",
            "Summarize the main components",
            "What are the key dependencies?",
            "Explain the authentication flow",
            "What are the main classes and functions?",
        ],
        "troubleshooting": {
            "Connection failed": "Make sure the session is still active and the API key is correct",
            "Timeout": "The session may have expired due to inactivity (30 min default)",
            "Permission denied": "Check that the API key hasn't been revoked",
        }
    }


def _copilot_studio_instructions(
    server_id: UUID,
    session_id: UUID,
    api_key: str,
    public_url: str
) -> Dict[str, Any]:
    """Microsoft Copilot Studio setup"""
    return {
        "platform": "copilot-studio",
        "steps": [
            "1. Open Microsoft Copilot Studio",
            "2. Create a new Plugin",
            "3. Fill in the following details:",
            "   - Name: GitHub Repo Q&A",
            "   - Description: Ask questions about GitHub repositories",
            "   - API Key: " + api_key,
            "4. For the API endpoint, use:",
            f"   {public_url}/api/v1/mcp/tools/call",
            "5. Add custom headers:",
            f"   X-Session-Token: {session_id}",
            "6. Test the connection",
            "7. Create actions for repository analysis",
            "8. Deploy your Copilot",
        ],
        "api_config": {
            "endpoint": f"{public_url}/api/v1/mcp",
            "api_key": api_key,
            "headers": {
                "X-Session-Token": str(session_id),
                "Authorization": f"Bearer {api_key}"
            },
            "methods": {
                "analyze_repo": {
                    "path": "/tools/call",
                    "method": "POST",
                    "body": {
                        "type": "tools/call",
                        "name": "analyze_repo",
                        "arguments": {}
                    }
                },
                "list_files": {
                    "path": "/tools/call",
                    "method": "POST",
                    "body": {
                        "type": "tools/call",
                        "name": "list_files",
                        "arguments": {"limit": 20}
                    }
                },
                "get_readme": {
                    "path": "/tools/call",
                    "method": "POST",
                    "body": {
                        "type": "tools/call",
                        "name": "get_readme",
                        "arguments": {}
                    }
                }
            }
        },
        "instructions": "Use the API endpoint to call tools. Always include the X-Session-Token header.",
    }


def _windsurf_instructions(
    server_id: UUID,
    session_id: UUID,
    api_key: str,
    public_url: str
) -> Dict[str, Any]:
    """Windsurf (Codeium IDE) setup"""
    return {
        "platform": "windsurf",
        "steps": [
            "1. Open your project in Windsurf",
            "2. Edit the `.windsurf` configuration file",
            "3. Find or create the `mcpServers` section",
            "4. Add the configuration below",
            "5. Save the file",
            "6. Restart Windsurf",
            "7. Start asking Windsurf about your code!",
        ],
        "config_content": f"""
# Add this to your .windsurf file

mcpServers:
  - name: "GitHub Repository Q&A"
    type: "http"
    url: "{public_url}/api/v1/mcp"
    auth:
      type: "bearer"
      token: "{api_key}"
    headers:
      X-Session-Token: "{session_id}"
    timeout: 30000
    retryPolicy:
      maxRetries: 3
      backoffMultiplier: 2
""",
        "windsurf_config_json": {
            "mcpServers": [
                {
                    "name": "GitHub Repository Q&A",
                    "type": "http",
                    "url": f"{public_url}/api/v1/mcp",
                    "auth": {
                        "type": "bearer",
                        "token": api_key
                    },
                    "headers": {
                        "X-Session-Token": str(session_id)
                    },
                    "timeout": 30000
                }
            ]
        },
        "example_prompts": [
            "@mcp analyze this repository for me",
            "@mcp what's the main purpose of this project?",
            "@mcp list all the main files and directories",
        ]
    }


def _nimbalyst_instructions(
    server_id: UUID,
    session_id: UUID,
    api_key: str,
    public_url: str
) -> Dict[str, Any]:
    """Nimbalyst setup"""
    return {
        "platform": "nimbalyst",
        "steps": [
            "1. Open Nimbalyst settings",
            "2. Go to MCP Servers configuration",
            "3. Click 'Add Server'",
            "4. Fill in the following:",
            "   - Name: GitHub Repository Analysis",
            f"   - URL: {public_url}/api/v1/mcp",
            f"   - API Key: {api_key}",
            f"   - Session Token: {session_id}",
            "5. Test the connection",
            "6. Use the context menu to analyze repositories",
        ],
        "connection_config": {
            "server_name": "GitHub Repository Analysis",
            "endpoint": f"{public_url}/api/v1/mcp",
            "authentication": {
                "type": "api_key",
                "api_key": api_key,
                "custom_headers": {
                    "X-Session-Token": str(session_id)
                }
            },
            "capabilities": [
                "analyze_repo",
                "list_files",
                "get_readme"
            ],
            "options": {
                "auto_refresh": True,
                "cache_results": True,
                "timeout_seconds": 30
            }
        },
        "usage_examples": {
            "Analyze Repository": "Right-click on project → Analyze with GitHub MCP",
            "Get README": "Command palette → GitHub: Get Repository README",
            "List Files": "Command palette → GitHub: List Repository Files",
        }
    }
