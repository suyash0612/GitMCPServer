# Implementation Plan: GitHub MCP Server Platform

## Vision
Transform the CLI-based MCP server into a complete platform where users can:
1. Provide any GitHub URL
2. Get an instantly deployed, accessible MCP server
3. Integrate with AI tools (Claude, Copilot Studio, Windsurf, Nimbalyst, etc.)
4. Query the repository through AI agents

## Current State
- CLI tool for generating MCP configs
- MCP server that runs over stdio
- In-memory storage only
- Requires manual per-tool setup

## Target State
- HTTP API server exposing MCP functionality
- Persistent database for configurations and API keys
- Automatic deployment (ngrok for quick testing, Docker for production)
- Multi-tool integration support
- API key authentication and management

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│ AI Tools (Claude, Copilot Studio, Windsurf, Nimbalyst)│
└───────────────────┬─────────────────────────────────────┘
                    │
                    ▼ (HTTP + MCP Protocol)
        ┌───────────────────────────┐
        │  API Gateway (port 3000)  │
        │  (Flask/FastAPI)          │
        │  - Auth (API Key)         │
        │  - Request Routing        │
        │  - MCP Protocol Handler   │
        └───────┬───────────────────┘
                │
        ┌───────┴─────────────────────────┐
        ▼                                 ▼
    ┌─────────────────┐      ┌──────────────────────┐
    │  Config Store   │      │  MCP Server Pool     │
    │  (Database)     │      │  (One per repo)      │
    │  - Repos        │      │  - Process mgmt      │
    │  - API Keys     │      │  - GitHub Analysis   │
    │  - Settings     │      │  - Caching           │
    └─────────────────┘      └──────────────────────┘
```

## Implementation Phases

### Phase 1: HTTP API Server (Week 1)
**Goal:** Create web interface to existing functionality

**Tasks:**
1. Create Flask/FastAPI application listening on port 3000
2. Implement authentication middleware (API key validation)
3. Create endpoints:
   - `POST /api/v1/servers/create` - Create MCP server for GitHub URL
   - `GET /api/v1/servers/<id>` - Get server status
   - `GET /api/v1/servers` - List all servers
   - `DELETE /api/v1/servers/<id>` - Delete server
   - `POST /api/v1/mcp/initialize` - MCP initialize request
   - `POST /api/v1/mcp/tools/call` - MCP tool execution
4. Add request/response logging
5. API documentation (OpenAPI/Swagger)

### Phase 2: Database Layer (Week 1-2)
**Goal:** Persistent storage for configurations and API keys

**Tasks:**
1. Design database schema:
   - `servers` table (repo_url, server_id, api_key, status, created_at, etc.)
   - `api_keys` table (key, server_id, permissions, rate_limit, etc.)
   - `deployments` table (server_id, deployment_type, url, status)
   - `request_logs` table (server_id, request_type, timestamp, etc.)
2. Implement with SQLAlchemy + SQLite (or PostgreSQL)
3. Create models and migrations
4. Seed initial data

### Phase 3: Dynamic MCP Server Management (Week 2)
**Goal:** Spawn and manage individual MCP servers per repository

**Tasks:**
1. Create `ServerManager` class:
   - Spawn subprocess for each repo's MCP server
   - Monitor process health
   - Handle crash recovery
   - Resource cleanup
2. Modify `mcp_github_server.py` to accept:
   - `--repo-url` parameter
   - `--api-key` parameter
   - `--server-id` parameter
3. Implement inter-process communication (IPC) or HTTP wrapper
4. Add process pooling/caching

### Phase 4: Deployment & Networking (Week 2-3)
**Goal:** Make servers publicly accessible

**Tasks:**
1. **ngrok Integration** (for development):
   - Auto-start ngrok tunnel on server startup
   - Store public URL in database
   - Return to user for setup
2. **Docker Support** (for production):
   - Create Dockerfile
   - Docker Compose for full stack
   - Document cloud deployment (AWS, GCP, Azure)
3. **Configuration Management**:
   - Environment variables for deployment type
   - Secrets management (API keys, GitHub tokens)

### Phase 5: Frontend/CLI Setup Generator (Week 3)
**Goal:** Easy integration with AI tools

**Tasks:**
1. Create setup endpoint that returns:
   - Platform-specific MCP configuration (JSON)
   - Step-by-step integration instructions
   - API key and endpoint URL
2. CLI tool to generate and verify configurations
3. Optional: Web UI dashboard to manage servers

### Phase 6: Enhanced Features (Week 3-4)
**Goal:** Production-readiness

**Tasks:**
1. Rate limiting and quotas
2. Caching for frequently accessed data
3. Error handling and retry logic
4. Monitoring and analytics
5. Documentation and examples
6. Integration tests
7. Security hardening (CORS, input validation, etc.)

## Technology Stack

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| API Server | FastAPI | Fast, modern, built-in async support, auto docs |
| Database | PostgreSQL | Persistent, reliable, scalable |
| ORM | SQLAlchemy | Flexible, widely used |
| Process Manager | Python `subprocess` | Lightweight, built-in |
| Deployment | Docker | Containerized, portable |
| Public Access | ngrok/Cloud | Easy testing and deployment |

## API Design Example

```
# Create server
POST /api/v1/servers/create
{
  "github_url": "https://github.com/facebook/react"
}

Response:
{
  "server_id": "abc123",
  "api_key": "gitmcp_xxxxx",
  "public_url": "https://abc123.ngrok.io",
  "mcp_config": {
    "type": "stdio",
    "command": "curl",
    "args": ["https://api.../mcp", ...]
  },
  "setup_instructions": {...}
}

# MCP Protocol
POST /api/v1/mcp/initialize
Authorization: Bearer gitmcp_xxxxx
{
  "type": "initialize",
  "...": "..."
}
```

## Success Criteria
- [ ] HTTP API running on port 3000
- [ ] accessible via ngrok for testing
- [ ] Persistent database with configurations
- [ ] MCP servers spawned dynamically per repo
- [ ] API key authentication working
- [ ] Setup instructions for 3+ AI tools
- [ ] All tests passing
- [ ] Documentation complete

## Dependencies to Add
```
fastapi==0.104.0
uvicorn==0.24.0
sqlalchemy==2.0.0
psycopg2-binary==2.9.0  # PostgreSQL
pydantic==2.4.0
python-dotenv==1.0.0
```

## File Structure (After Implementation)
```
app/
├── api/
│   ├── __init__.py
│   ├── main.py          # FastAPI app
│   ├── routes/          # API endpoints
│   │   ├── __init__.py
│   │   ├── servers.py   # Server CRUD
│   │   └── mcp.py       # MCP protocol
│   ├── middleware/      # Auth, logging, etc.
│   ├── models/          # Pydantic models
│   └── schemas/         # Database schemas
├── core/
│   ├── config.py        # Settings
│   ├── database.py      # DB connection
│   └── server_manager.py # Process management
├── db/
│   ├── __init__.py
│   ├── models.py        # SQLAlchemy models
│   └── migrations/      # Alembic migrations
├── mcp/                 # Existing MCP framework
├── mcp_github_server.py # Modified for HTTP wrapper
├── requirements.txt     # Updated dependencies
└── main.py              # Server entry point
```

## Next Steps
1. Review and approve this plan
2. Start Phase 1 (HTTP API server)
3. Set up FastAPI with basic endpoints
4. Implement authentication
5. Test with ngrok
