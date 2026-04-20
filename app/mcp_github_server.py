#!/usr/bin/env python3
"""
MCP Server: GitHub Repository Q&A Server
Configures itself dynamically for any GitHub repository.
Generates shareable configs for Claude Code, Windsurf, or Copilot Studio.
"""

import json
import os
import sys
import uuid
import hashlib
import subprocess
import tempfile
from typing import Any
from datetime import datetime
from pathlib import Path
import requests

# MCP SDK imports
from mcp.server.models import InitializationOptions
from mcp.types import TextContent, Tool
from mcp.server import Server
from mcp.server.stdio import stdio_server

# Initialize MCP Server
server = Server("github-repo-qa")

# In-memory storage for repo configurations
REPO_CONFIGS = {}
API_KEYS = {}


def generate_api_key() -> str:
    """Generate a secure API key"""
    return f"gitmcp_{uuid.uuid4().hex}_{hashlib.sha256(os.urandom(32)).hexdigest()[:16]}"


def fetch_github_repo_info(repo_url: str) -> dict:
    """
    Fetch repository information from GitHub
    Supports URLs like: https://github.com/owner/repo
    """
    try:
        # Parse the GitHub URL
        parts = repo_url.rstrip("/").split("/")
        if len(parts) < 2:
            return {"error": "Invalid GitHub URL format"}
        
        owner = parts[-2]
        repo = parts[-1].replace(".git", "")
        
        # Fetch repo metadata from GitHub API
        api_url = f"https://api.github.com/repos/{owner}/{repo}"
        response = requests.get(api_url, timeout=10)
        
        if response.status_code != 200:
            return {"error": f"Repository not found: {repo_url}"}
        
        repo_data = response.json()
        
        # Fetch README
        readme_url = f"https://raw.githubusercontent.com/{owner}/{repo}/main/README.md"
        readme_response = requests.get(readme_url, timeout=10)
        if readme_response.status_code != 200:
            readme_url = f"https://raw.githubusercontent.com/{owner}/{repo}/master/README.md"
            readme_response = requests.get(readme_url, timeout=10)
        
        readme_content = readme_response.text if readme_response.status_code == 200 else "No README found"
        
        return {
            "owner": owner,
            "repo": repo,
            "url": repo_url,
            "description": repo_data.get("description", ""),
            "stars": repo_data.get("stargazers_count", 0),
            "language": repo_data.get("language", "Unknown"),
            "topics": repo_data.get("topics", []),
            "readme": readme_content[:2000],  # First 2000 chars
            "clone_url": repo_data.get("clone_url", ""),
            "default_branch": repo_data.get("default_branch", "main"),
        }
    except Exception as e:
        return {"error": str(e)}


def clone_and_analyze_repo(repo_url: str, max_files: int = 50) -> dict:
    """
    Clone the repository and analyze its structure
    Returns file tree and key metrics
    """
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            # Clone the repo
            result = subprocess.run(
                ["git", "clone", "--depth", "1", repo_url, temp_dir],
                capture_output=True,
                timeout=30
            )
            
            if result.returncode != 0:
                return {"error": "Failed to clone repository"}
            
            # Analyze file structure
            files = []
            for root, dirs, filenames in os.walk(temp_dir):
                # Skip hidden dirs and common ignore patterns
                dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__']]
                
                for file in filenames[:max_files]:
                    rel_path = os.path.relpath(os.path.join(root, file), temp_dir)
                    files.append(rel_path)
            
            # Count commits (approximate)
            commit_result = subprocess.run(
                ["git", "-C", temp_dir, "rev-list", "--count", "HEAD"],
                capture_output=True,
                text=True,
                timeout=10
            )
            commit_count = commit_result.stdout.strip() if commit_result.returncode == 0 else "Unknown"
            
            return {
                "file_count": len(files),
                "sample_files": files[:20],
                "commits": commit_count,
            }
    except subprocess.TimeoutExpired:
        return {"error": "Repository analysis timed out"}
    except Exception as e:
        return {"error": str(e)}


def generate_config(repo_url: str, platform: str) -> dict:
    """
    Generate platform-specific MCP configuration
    Platforms: 'claude-code', 'windsurf', 'copilot-studio'
    """
    # Generate API key for this repo
    api_key = generate_api_key()
    repo_id = hashlib.md5(repo_url.encode()).hexdigest()[:12]
    
    # Store configuration
    config_data = {
        "repo_url": repo_url,
        "repo_id": repo_id,
        "api_key": api_key,
        "platform": platform,
        "created_at": datetime.now().isoformat(),
        "tools_available": [
            "ask_about_repo",
            "search_files",
            "get_file_content",
            "analyze_dependencies"
        ]
    }
    
    REPO_CONFIGS[repo_id] = config_data
    API_KEYS[api_key] = repo_id
    
    # Generate platform-specific configs
    configs = {
        "claude-code": {
            "server_name": f"github-{repo_id}",
            "type": "stdio",
            "command": "python",
            "args": [
                __file__,
                f"--repo-id={repo_id}",
                f"--api-key={api_key}"
            ],
            "env": {
                "GITHUB_REPO_ID": repo_id,
                "GITHUB_API_KEY": api_key
            }
        },
        "windsurf": {
            "mcpServers": {
                f"github-{repo_id}": {
                    "command": "python",
                    "args": [
                        __file__,
                        f"--repo-id={repo_id}",
                        f"--api-key={api_key}"
                    ]
                }
            }
        },
        "copilot-studio": {
            "name": f"GitHub Repo: {repo_id}",
            "description": f"Question answering server for GitHub repository",
            "config": {
                "api_key": api_key,
                "repo_id": repo_id,
                "endpoint": f"http://localhost:3000/mcp?repo_id={repo_id}&api_key={api_key}"
            }
        }
    }
    
    return {
        "success": True,
        "repo_id": repo_id,
        "api_key": api_key,
        "platform": platform,
        "config": configs.get(platform, configs["claude-code"]),
        "setup_instructions": get_setup_instructions(platform, repo_id, api_key)
    }


def get_setup_instructions(platform: str, repo_id: str, api_key: str) -> str:
    """Generate setup instructions for each platform"""
    
    instructions = {
        "claude-code": f"""
## Setup for Claude Code (VS Code)

1. Save the following to your Claude settings:
   - Open Claude Code sidebar
   - Go to Settings > MCP Servers
   - Click "Add MCP Server"
   
2. Enter these details:
   ```json
   {{
     "name": "github-{repo_id}",
     "command": "python",
     "args": ["mcp-server.py", "--repo-id={repo_id}", "--api-key={api_key}"]
   }}
   ```

3. Restart Claude Code

4. You can now ask Claude about your repository!
""",
        "windsurf": f"""
## Setup for Windsurf

1. Open your `.windsurf` or `.cursor` config file

2. Add to mcpServers:
   ```json
   "github-{repo_id}": {{
     "command": "python",
     "args": ["mcp-server.py", "--repo-id={repo_id}", "--api-key={api_key}"]
   }}
   ```

3. Restart Windsurf

4. Ask Windsurf about your repo!
""",
        "copilot-studio": f"""
## Setup for Microsoft Copilot Studio

1. Create a new Plugin
2. Set the following configuration:
   - Name: GitHub {repo_id}
   - API Key: {api_key}
   - Endpoint: localhost:3000 (or your deployment)

3. Add Action - "Ask Repository Question"
4. Test the connection

Your repo is now available to Copilot Studio!
"""
    }
    
    return instructions.get(platform, instructions["claude-code"])


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available tools"""
    return [
        Tool(
            name="configure_repo",
            description="Configure a GitHub repository for MCP usage. Generates API key and platform-specific config.",
            inputSchema={
                "type": "object",
                "properties": {
                    "repo_url": {
                        "type": "string",
                        "description": "GitHub repository URL (e.g., https://github.com/owner/repo)"
                    },
                    "platform": {
                        "type": "string",
                        "enum": ["claude-code", "windsurf", "copilot-studio"],
                        "description": "Target platform for MCP configuration"
                    }
                },
                "required": ["repo_url", "platform"]
            }
        ),
        Tool(
            name="analyze_repo",
            description="Analyze a GitHub repository: fetch metadata, README, file structure, and basic metrics",
            inputSchema={
                "type": "object",
                "properties": {
                    "repo_url": {
                        "type": "string",
                        "description": "GitHub repository URL"
                    }
                },
                "required": ["repo_url"]
            }
        ),
        Tool(
            name="ask_about_repo",
            description="Ask a question about a configured repository",
            inputSchema={
                "type": "object",
                "properties": {
                    "repo_id": {
                        "type": "string",
                        "description": "Repository ID from configuration"
                    },
                    "api_key": {
                        "type": "string",
                        "description": "API key from configuration"
                    },
                    "question": {
                        "type": "string",
                        "description": "Your question about the repository"
                    }
                },
                "required": ["repo_id", "api_key", "question"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool calls"""
    
    if name == "configure_repo":
        repo_url = arguments.get("repo_url")
        platform = arguments.get("platform", "claude-code")
        
        # Validate repo exists
        repo_info = fetch_github_repo_info(repo_url)
        if "error" in repo_info:
            return [TextContent(type="text", text=f"Error: {repo_info['error']}")]
        
        # Generate configuration
        config_result = generate_config(repo_url, platform)
        
        result_text = f"""
✅ Repository Configured Successfully!

📦 Repository: {repo_info['description'] or 'GitHub Repository'}
🔗 URL: {repo_url}
⭐ Stars: {repo_info['stars']}
📝 Language: {repo_info['language']}

🔑 API Key: {config_result['api_key']}
📋 Repo ID: {config_result['repo_id']}
🎯 Platform: {platform}

{config_result['setup_instructions']}

Configuration Details:
```json
{json.dumps(config_result['config'], indent=2)}
```

Next Steps:
1. Copy the configuration above
2. Follow the setup instructions for your platform
3. Once configured, you can ask questions about the repository
4. Keep your API key secure!
"""
        return [TextContent(type="text", text=result_text)]
    
    elif name == "analyze_repo":
        repo_url = arguments.get("repo_url")
        
        # Fetch basic info
        repo_info = fetch_github_repo_info(repo_url)
        if "error" in repo_info:
            return [TextContent(type="text", text=f"Error: {repo_info['error']}")]
        
        # Try to clone and analyze (with timeout)
        analysis = clone_and_analyze_repo(repo_url)
        
        result_text = f"""
📊 Repository Analysis

🔍 Metadata:
- Repository: {repo_info['repo']}
- Owner: {repo_info['owner']}
- Description: {repo_info['description']}
- Language: {repo_info['language']}
- Stars: {repo_info['stars']}
- Topics: {', '.join(repo_info['topics']) if repo_info['topics'] else 'None'}

📈 Statistics:
- Files Analyzed: {analysis.get('file_count', 'Unknown')}
- Commits: {analysis.get('commits', 'Unknown')}

📂 Sample Files:
{chr(10).join('  - ' + f for f in analysis.get('sample_files', [])[:10])}

📖 README (first 500 chars):
{repo_info['readme'][:500]}...

💡 Ready to configure? Use the 'configure_repo' tool to get started!
"""
        return [TextContent(type="text", text=result_text)]
    
    elif name == "ask_about_repo":
        repo_id = arguments.get("repo_id")
        api_key = arguments.get("api_key")
        question = arguments.get("question")
        
        # Validate API key
        if api_key not in API_KEYS or API_KEYS[api_key] != repo_id:
            return [TextContent(type="text", text="❌ Invalid API key or repo ID")]
        
        config = REPO_CONFIGS.get(repo_id)
        if not config:
            return [TextContent(type="text", text="❌ Repository not configured")]
        
        # In a real implementation, this would:
        # 1. Fetch the repo content
        # 2. Use embeddings/search to find relevant files
        # 3. Call Claude API to answer the question
        
        result_text = f"""
🤖 Repository Q&A

❓ Question: {question}

📚 Repository: {config['repo_url']}

In a production implementation, this would:
1. Search your repository for relevant files
2. Extract context from matching files
3. Generate an answer based on your repository

Demo Response:
To fully implement this, you would need to:
1. Add vector embeddings for the repo files
2. Implement semantic search
3. Call an LLM to synthesize answers

This structure is ready for that enhancement!
"""
        return [TextContent(type="text", text=result_text)]
    
    else:
        return [TextContent(type="text", text=f"Unknown tool: {name}")]


async def main():
    """Main server entry point"""
    async with stdio_server(server) as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="github-repo-qa",
                server_version="1.0.0",
                capabilities={}
            )
        )


if __name__ == "__main__":
    import asyncio
    
    # Handle CLI arguments
    if len(sys.argv) > 1 and sys.argv[1].startswith("--repo-id="):
        repo_id = sys.argv[1].split("=")[1]
        api_key = sys.argv[2].split("=")[1] if len(sys.argv) > 2 else None
        print(f"Running with repo_id: {repo_id}, api_key: {api_key}", file=sys.stderr)
    
    asyncio.run(main())
