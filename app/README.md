# GitHub Repository Q&A MCP Server

A self-configuring MCP server that analyzes GitHub repositories and generates platform-specific configurations for Claude Code, Windsurf, and Microsoft Copilot Studio.

## Features

✨ **One-Command Configuration**
- Paste a GitHub URL
- Get platform-specific config automatically
- No manual setup required

🔑 **Secure API Keys**
- Auto-generated unique API keys
- Per-repository isolation
- Easy to share and revoke

🎯 **Multi-Platform Support**
- Claude Code (VS Code Extension)
- Windsurf (Codeium IDE)
- Microsoft Copilot Studio

📊 **Repository Analysis**
- Fetch metadata and README
- Analyze file structure
- Count commits and get statistics

## Installation

### Prerequisites
- Python 3.9+
- Git
- pip

### Setup

```bash
# Clone or download this repository
cd github-repo-qa-mcp

# Install dependencies
pip install -r requirements.txt

# Make the script executable
chmod +x mcp-github-server.py
```

## Quick Start

### 1. Run the Server (as a tool/testing mode)

```bash
python mcp-github-server.py
```

### 2. Configure a Repository

You can interact with the server programmatically:

```python
import json
from mcp_github_server import generate_config, fetch_github_repo_info

# Step 1: Analyze the repo
repo_url = "https://github.com/openai/gpt-4"
repo_info = fetch_github_repo_info(repo_url)
print(json.dumps(repo_info, indent=2))

# Step 2: Generate configuration for your platform
config = generate_config(repo_url, platform="claude-code")
print(f"API Key: {config['api_key']}")
print(f"Repo ID: {config['repo_id']}")
print(config['setup_instructions'])
```

## Available Tools

### `configure_repo`
Generates a complete MCP configuration for a GitHub repository.

**Inputs:**
- `repo_url` (string): GitHub repository URL
- `platform` (string): Target platform - "claude-code", "windsurf", or "copilot-studio"

**Output:**
- API Key for authentication
- Repository ID
- Platform-specific configuration
- Setup instructions

### `analyze_repo`
Analyzes a GitHub repository without configuration.

**Inputs:**
- `repo_url` (string): GitHub repository URL

**Output:**
- Repository metadata
- File structure analysis
- Commit statistics
- README preview

### `ask_about_repo`
Ask questions about a configured repository (Q&A functionality).

**Inputs:**
- `repo_id` (string): Repository ID from configuration
- `api_key` (string): API key from configuration
- `question` (string): Your question about the repository

## Platform-Specific Setup

### Claude Code (VS Code Extension)

After running `configure_repo`, you'll get a config like:

```json
{
  "server_name": "github-abc123",
  "type": "stdio",
  "command": "python",
  "args": ["mcp-github-server.py", "--repo-id=abc123", "--api-key=gitmcp_..."]
}
```

**Steps:**
1. Open VS Code with Claude Code extension
2. Go to Claude Settings → MCP Servers
3. Click "Add Server"
4. Paste the configuration
5. Restart Claude

### Windsurf

The generated config for Windsurf looks like:

```json
{
  "mcpServers": {
    "github-abc123": {
      "command": "python",
      "args": ["mcp-github-server.py", "--repo-id=abc123", "--api-key=gitmcp_..."]
    }
  }
}
```

**Steps:**
1. Open `.windsurf` config (in your project root)
2. Add the `mcpServers` block
3. Restart Windsurf
4. Windsurf will now have repo access

### Copilot Studio

For Copilot Studio, you get a cloud-ready configuration:

```json
{
  "name": "GitHub Repo: abc123",
  "description": "Question answering server for GitHub repository",
  "config": {
    "api_key": "gitmcp_...",
    "repo_id": "abc123",
    "endpoint": "http://localhost:3000/mcp?repo_id=abc123&api_key=gitmcp_..."
  }
}
```

**Steps:**
1. Create a new Plugin in Copilot Studio
2. Enter the API configuration
3. Point to your MCP server endpoint
4. Test and save

## Architecture

```
User Input (GitHub URL)
        ↓
[Parse & Validate URL]
        ↓
[Fetch Repo Metadata] → GitHub API
        ↓
[Generate Config] → Create API Key
        ↓
[Output Configuration] → Platform-specific format
        ↓
[User configures MCP] → On their platform
        ↓
[MCP Server Ready] → Can answer questions about repo
```

## API Key Format

Generated API keys follow this format:
```
gitmcp_{uuid}_{random_hash}
```

This ensures:
- **Uniqueness**: UUID guarantees no collisions
- **Security**: SHA256 hash adds entropy
- **Identifiable**: Prefix "gitmcp_" makes origin clear

## Example Workflow

```bash
# User has a GitHub repo
# https://github.com/anthropics/anthropic-sdk-python

# Step 1: Run the configuration tool
python mcp-github-server.py

# Step 2: Use the configure_repo tool with inputs:
# - repo_url: https://github.com/anthropics/anthropic-sdk-python
# - platform: claude-code

# Step 3: Receive output:
# - API Key: gitmcp_a1b2c3d4_ef5g6h7i
# - Repo ID: abc123def456
# - Configuration JSON for Claude Code

# Step 4: Add config to Claude Code settings
# Step 5: Restart Claude Code
# Step 6: Ask Claude: "What does the client.py file do?"
# Step 7: Claude uses the MCP server to read your repo and answer!
```

## Production Deployment

For production use, consider:

1. **Hosting**: Deploy the MCP server on a cloud platform
   - AWS Lambda (with WebSocket support)
   - Google Cloud Run
   - Azure Container Instances
   - Self-hosted server

2. **Database**: Replace in-memory storage with persistent DB
   - PostgreSQL for configurations
   - Redis for API key validation

3. **Enhanced Q&A**: Implement semantic search
   - Vector embeddings (e.g., OpenAI Embeddings)
   - Pinecone or Weaviate for vector storage
   - Claude API for answering questions

4. **Security**:
   - API key hashing (bcrypt)
   - Rate limiting
   - Input validation and sanitization
   - CORS configuration

5. **Monitoring**:
   - API usage logging
   - Error tracking (Sentry)
   - Performance metrics

## Example Enhanced Q&A Implementation

```python
import openai
from pinecone import Pinecone

async def answer_repository_question(repo_id: str, question: str) -> str:
    """
    Enhanced version that searches repo and provides context-aware answers
    """
    config = REPO_CONFIGS[repo_id]
    
    # 1. Get vector embedding of question
    question_embedding = openai.Embedding.create(
        input=question,
        model="text-embedding-3-small"
    )
    
    # 2. Search repo embeddings
    pinecone_index = Pinecone(api_key=PINECONE_KEY)[f"repo-{repo_id}"]
    search_results = pinecone_index.query(
        vector=question_embedding['data'][0]['embedding'],
        top_k=5,
        include_metadata=True
    )
    
    # 3. Extract file content from search results
    file_context = "\n".join([
        f"File: {match['metadata']['path']}\n{match['metadata']['content']}"
        for match in search_results['matches']
    ])
    
    # 4. Ask Claude with context
    response = openai.ChatCompletion.create(
        model="gpt-4",
        messages=[
            {
                "role": "system",
                "content": f"You are answering questions about a GitHub repository. Here's relevant context:\n{file_context}"
            },
            {
                "role": "user",
                "content": question
            }
        ]
    )
    
    return response['choices'][0]['message']['content']
```

## Troubleshooting

**"Invalid GitHub URL format"**
- Ensure URL is in format: `https://github.com/owner/repo`

**"Repository not found"**
- Verify the repository is public
- Check spelling of owner and repo name
- Ensure you have internet connectivity

**"API key validation failed"**
- Verify API key hasn't been modified
- Repo ID must match configuration
- Keys are case-sensitive

**"MCP server won't connect"**
- Ensure Python path is correct in config
- Verify dependencies installed: `pip install -r requirements.txt`
- Check file permissions on mcp-github-server.py

## Contributing

Contributions welcome! Areas to enhance:

- [ ] Vector embeddings for semantic search
- [ ] Support for private repositories (via GitHub token)
- [ ] Caching layer for faster queries
- [ ] Support for more platforms (Continue.dev, etc.)
- [ ] Web UI for configuration management
- [ ] Webhook support for repo updates

## License

MIT License - See LICENSE file for details

## Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing documentation
- Review troubleshooting section

## Disclaimer

This is a demonstration of MCP capabilities. For production use:
- Implement proper security measures
- Add authentication and authorization
- Use persistent storage
- Implement rate limiting
- Monitor API usage

---

**Ready to get started?** Run `python mcp-github-server.py` and configure your first repository!
