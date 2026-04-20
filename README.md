# GitHub MCP Server Platform

A **production-ready, self-configuring platform** that enables AI tools (Claude Code, Windsurf, Copilot Studio, etc.) to analyze and interact with GitHub repositories through the Model Context Protocol (MCP).

## 🎯 What This Project Does

This platform automates the process of integrating GitHub repositories with AI assistants. Instead of manual configuration, users simply:

1. **Provide a GitHub URL** → System analyzes the repository
2. **Choose their platform** → Claude Code, Windsurf, Copilot Studio, etc.
3. **Get configuration automatically** → Copy-paste ready setup instructions
4. **Start asking AI about their code** → "What does this function do?", "Explain the authentication flow", etc.

The platform includes:
- **MCP Server Framework** - Implements Model Context Protocol for AI integration
- **Repository Analysis Engine** - Fetches metadata, structure, and README from GitHub
- **Auto-Configuration Generator** - Creates platform-specific configurations
- **Enterprise Architecture** - Cloud-native backend with session management and automatic resource cleanup
- **CLI Tool** - Interactive configuration wizard for easy onboarding

---

## 🚀 Quick Start

### 1. Basic Setup (5 minutes)

```bash
cd app/
python3 cli.py
```

Follow the interactive prompts:
- Enter a GitHub repository URL (e.g., `https://github.com/facebook/react`)
- Select your platform (1 = Claude Code, 2 = Windsurf, 3 = Copilot Studio)
- Receive API key and configuration

### 2. Platform Integration (2-5 minutes)

After getting your configuration:
- **Claude Code**: Settings → Extensions → Claude Code → MCP Servers → Add Server
- **Windsurf**: Edit `.windsurf` file, add configuration to `mcpServers` section
- **Copilot Studio**: Create new Plugin, enter API key and endpoint

### 3. Start Using It

Once configured, ask your AI assistant:
```
"What's the main purpose of this repository?"
"Explain the authentication flow"
"Show me error handling patterns"
"How does the virtual DOM work?"
```

The AI will use your MCP server to access and analyze the repository.

---

## 📚 Documentation Guide

### For Quick Setup
👉 **[GETTING_STARTED.md](./GETTING_STARTED.md)** - 5-minute setup and core concepts

### For Step-by-Step Integration
👉 **[app/QUICK_START.md](./app/QUICK_START.md)** - Platform-specific integration guides

### For Platform Configuration
👉 **[app/SETUP.md](./app/SETUP.md)** - Development environment setup

### For Complete API & Feature Documentation
👉 **[app/README.md](./app/README.md)** - Full feature list, tools, and API reference

### For Technical Architecture
👉 **[ENTERPRISE_ARCHITECTURE.md](./ENTERPRISE_ARCHITECTURE.md)** - System design, scaling, and deployment

### For Project Implementation
👉 **[IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md)** - 6-phase roadmap and technical details

### For Deployment
👉 **[DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)** - Cloud deployment (AWS, GCP, Azure)

👉 **[AZURE_DEPLOYMENT.md](./AZURE_DEPLOYMENT.md)** - Azure-specific deployment guide

👉 **[app/DEPLOYMENT.md](./app/DEPLOYMENT.md)** - Application deployment details

### For Production Hardening
👉 **[PRODUCTION_HARDENING.md](./PRODUCTION_HARDENING.md)** - Security, monitoring, and operational best practices

---

## 🏗️ Project Structure

```
GitMCPServer/
│
├── README.md (THIS FILE)           # Main documentation index
├── GETTING_STARTED.md              # 5-minute quick start
├── ENTERPRISE_ARCHITECTURE.md      # System design & scaling
├── IMPLEMENTATION_PLAN.md          # 6-phase implementation roadmap
├── DEPLOYMENT_GUIDE.md             # Cloud deployment guide
├── AZURE_DEPLOYMENT.md             # Azure-specific guide
├── PRODUCTION_HARDENING.md         # Security & operations
├── PROJECT_SCAFFOLD_SUMMARY.md     # Architecture overview
│
├── docker-compose.yml              # Local development stack
├── Dockerfile.mcp-server           # MCP server container image
│
└── app/                            # Main application directory
    ├── README.md                   # Complete feature documentation
    ├── QUICK_START.md              # 5-minute setup guide
    ├── SETUP.md                    # Development setup
    ├── DEPLOYMENT.md               # Deployment instructions
    ├── TECHNICAL_OVERVIEW.md       # Technical details
    ├── PROJECT_SUMMARY.md          # Project overview
    │
    ├── cli.py                      # Interactive CLI tool (START HERE)
    ├── mcp_github_server.py        # Main MCP server implementation
    ├── EXAMPLES.py                 # Runnable examples
    ├── main.py                     # Entry point
    │
    ├── mcp/                        # MCP Framework Implementation
    │   ├── __init__.py
    │   ├── types.py               # Type definitions
    │   └── server/
    │       ├── core.py            # Core server
    │       ├── models.py          # Request/response models
    │       └── stdio.py           # CLI interface
    │
    ├── api/                        # FastAPI REST API
    │   ├── main.py                # FastAPI app with routes
    │   ├── schemas.py             # Pydantic models
    │   ├── middleware/
    │   │   └── auth.py           # API key authentication
    │   ├── routes/
    │   │   ├── servers.py        # Server management
    │   │   └── sessions.py       # Session management
    │   └── __init__.py
    │
    ├── core/                       # Business Logic
    │   ├── config.py              # Configuration
    │   ├── database.py            # Database connection
    │   ├── session_manager.py     # Session lifecycle
    │   ├── container_manager.py   # Container management
    │   └── __init__.py
    │
    ├── db/                         # Database Layer
    │   ├── models.py              # SQLAlchemy models
    │   ├── migrations/            # Alembic migrations
    │   └── __init__.py
    │
    ├── logs/                       # Application logs
    ├── requirements.txt            # Python dependencies
    ├── .env.example               # Environment template
    ├── .env                       # Local environment
    └── Dockerfile                 # API container image
```

---

## 🔑 Key Features

### 1. **One-Command Configuration**
```bash
python3 cli.py
# → GitHub URL
# → Platform choice
# → API key + setup instructions
```

### 2. **Secure API Keys**
- Auto-generated unique keys: `gitmcp_<uuid>_<sha256_hash>`
- Per-repository isolation
- Cryptographically secure
- Easy to revoke

### 3. **Multi-Platform Support**
- ✅ Claude Code (VS Code Extension)
- ✅ Windsurf (Codeium IDE)
- ✅ Microsoft Copilot Studio
- ✅ Nimbalyst
- ✅ Any MCP-compatible tool

### 4. **Repository Analysis**
- Fetch README and metadata
- Analyze file structure and organization
- Count commits and get statistics
- Understand repository purpose and technology

### 5. **Enterprise Architecture**
- **Session-Based Management**: Each user gets a dedicated session
- **Auto-Cleanup**: Containers automatically terminate on inactivity (30 min) or max duration (8 hours)
- **Scalable**: 0-100 containers, horizontal scaling via load balancers
- **Cloud-Native**: Docker, Kubernetes, Azure Container Instances
- **Cost-Optimized**: No idle zombie processes, pay only for active sessions

---

## 💻 Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Web Framework** | FastAPI 0.104.1 | Modern, fast API framework |
| **Server** | Uvicorn 0.24.0 | ASGI application server |
| **Database** | PostgreSQL 16 | Data persistence |
| **ORM** | SQLAlchemy 2.0.23 | Database abstraction |
| **Cache** | Redis 7 | Session tracking & inactivity detection |
| **Containers** | Docker 7.0.0 | Containerization |
| **Container Mgmt** | Kubernetes / ACI | Orchestration |
| **Validation** | Pydantic 2.5.0 | Request/response validation |
| **Authentication** | python-jose | API key & JWT signing |
| **Monitoring** | Azure SDK | Production observability |

---

## 🚦 Getting Started Paths

### Path 1: Just Want to Try It Out? (5 minutes)
1. Read: [GETTING_STARTED.md](./GETTING_STARTED.md)
2. Run: `python3 cli.py`
3. Follow the prompts
4. Copy-paste config to your platform
5. Start asking questions!

### Path 2: Want to Understand the Architecture? (20 minutes)
1. Read: [ENTERPRISE_ARCHITECTURE.md](./ENTERPRISE_ARCHITECTURE.md)
2. Review: [PROJECT_SCAFFOLD_SUMMARY.md](./PROJECT_SCAFFOLD_SUMMARY.md)
3. Look at: [app/TECHNICAL_OVERVIEW.md](./app/TECHNICAL_OVERVIEW.md)
4. Understand the database schema and API endpoints

### Path 3: Want to Deploy to Cloud? (1-2 hours)
1. Read: [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)
2. For Azure: [AZURE_DEPLOYMENT.md](./AZURE_DEPLOYMENT.md)
3. Follow: [PRODUCTION_HARDENING.md](./PRODUCTION_HARDENING.md)
4. Set up: Monitoring, logging, scaling, and CI/CD

### Path 4: Want to Contribute or Extend? (varies)
1. Review: [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md)
2. Read: [app/README.md](./app/README.md) for full API reference
3. Check: [TECHNICAL_OVERVIEW.md](./app/TECHNICAL_OVERVIEW.md) for system details
4. See: [EXAMPLES.py](./app/EXAMPLES.py) for code examples

---

## 🎮 How It Works

### Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│  User's AI Tool (Claude Code, Windsurf, Copilot Studio)       │
└────────────────────────┬──────────────────────────────────────┘
                         │ MCP Protocol (HTTPS + API Key)
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│  This Platform (GitMCPServer)                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 1. Receive Request                                       │   │
│  │    - Validate API key                                    │   │
│  │    - Route to correct server/session                     │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 2. Access Repository Information                         │   │
│  │    - Fetch from GitHub API                               │   │
│  │    - Parse file structure                                │   │
│  │    - Extract relevant context                            │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 3. Return Context to AI                                  │   │
│  │    - Repository files and metadata                       │   │
│  │    - Documentation and README                            │   │
│  │    - Code snippets and analysis                          │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────────────────┬──────────────────────────────────────┘
                         │ MCP Protocol Response
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│  AI Assistant (Claude, etc.)                                    │
│  - Analyzes returned context                                    │
│  - Generates answer                                             │
│  - Shows to user                                                │
└─────────────────────────────────────────────────────────────────┘
```

### Step-by-Step Process

1. **Configuration** (One-time)
   - User runs `cli.py` and provides GitHub URL
   - System analyzes repository
   - User selects platform
   - System generates API key and setup instructions
   - User configures their AI tool

2. **Integration** (Per platform, one-time)
   - User adds MCP server configuration to their tool
   - Provides the API key
   - Tool is now ready to use

3. **Usage** (Ongoing)
   - User asks AI assistant a question about the code
   - Tool sends request to MCP server (with API key)
   - Server fetches repository data from GitHub
   - Server returns relevant context
   - AI assistant answers the question

4. **Automatic Cleanup** (Behind the scenes)
   - Session tracked for inactivity
   - After 30 minutes of no requests → resources freed
   - After 8 hours max → session terminated
   - Logs stored for audit
   - Costs calculated

---

## 📊 API Endpoints

All endpoints require `Authorization: Bearer <api_key>` header.

### Servers
```
POST   /api/v1/servers/create                # Create new server
GET    /api/v1/servers                        # List all servers
GET    /api/v1/servers/{id}                   # Get server details
DELETE /api/v1/servers/{id}                   # Delete server
GET    /api/v1/servers/{id}/setup-instructions # Get setup guide
```

### Sessions
```
POST   /api/v1/sessions/start                 # Start new session
GET    /api/v1/sessions                        # List sessions
GET    /api/v1/sessions/{id}                   # Get session status
POST   /api/v1/sessions/{id}/end              # End & cleanup session
POST   /api/v1/sessions/{id}/heartbeat        # Keep-alive ping
```

### Health & Info
```
GET    /health                                # System health check
GET    /                                      # API info
GET    /docs                                  # Swagger UI (interactive docs)
GET    /redoc                                 # ReDoc UI (static docs)
```

---

## 🔐 Security

- **API Key Authentication**: Secure, unique per repository
- **Hashed Storage**: Keys stored as hashes (SHA256)
- **Row-Level Isolation**: User data segregated in database
- **Audit Logging**: All actions logged for compliance
- **Network Isolation**: Each session container isolated
- **Encrypted Communication**: HTTPS only
- **Secrets Management**: Environment variables for sensitive data

---

## 🌐 Local Development

### Start Local Stack

```bash
# Clone/navigate to project
cd /path/to/GitMCPServer

# Copy environment template
cp app/.env.example app/.env

# Start all services with Docker Compose
docker-compose up -d

# Verify all services are healthy
docker-compose ps
```

### Access Services

- **API**: http://localhost:3000
- **API Docs (Interactive)**: http://localhost:3000/docs
- **Health Check**: http://localhost:3000/health
- **Database**: pgAdmin at http://localhost:5050
- **Cache**: Redis Commander at http://localhost:8081

### Stop Services

```bash
docker-compose down
```

---

## 📦 Installation & Requirements

### System Requirements
- Python 3.9+
- Git
- Docker & Docker Compose (for local development)
- pip or conda (Python package manager)

### Quick Install

```bash
# Clone the repository
git clone https://github.com/yourusername/GitMCPServer.git
cd GitMCPServer

# Install Python dependencies
pip install -r app/requirements.txt

# Set up environment
cp app/.env.example app/.env

# Run the CLI
python3 app/cli.py
```

---

## 🤝 Contributing

This project is actively developed. To contribute:

1. Review [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md) for ongoing work
2. Check [app/README.md](./app/README.md) for architecture details
3. Look at [TECHNICAL_OVERVIEW.md](./app/TECHNICAL_OVERVIEW.md) for system design
4. Create a feature branch and submit a pull request

---

## 📝 License

This project is part of the MSBA Coursework at [Your University].

---

## 🆘 Need Help?

### Quick Issues

| Problem | Solution |
|---------|----------|
| "Repository not found" | Verify the GitHub URL is correct and public |
| "Invalid GitHub URL" | Format: `https://github.com/owner/repo` (no .git) |
| "MCP server won't connect" | Check Python version (`python3 --version`) and dependencies |
| "Docker not starting" | Ensure Docker is installed and running |

### Documentation

- **Quick Start**: [GETTING_STARTED.md](./GETTING_STARTED.md)
- **Setup Help**: [app/SETUP.md](./app/SETUP.md)
- **Full Docs**: [app/README.md](./app/README.md)
- **Troubleshooting**: [app/QUICK_START.md](./app/QUICK_START.md#troubleshooting)

### Get More Details

- See relevant documentation file links above
- Run `python3 app/EXAMPLES.py` for code examples
- Review the well-commented source code

---

## ✅ What's Included

### Core Implementation
- ✅ MCP Server Framework (300+ lines)
- ✅ CLI Configuration Tool (400+ lines)
- ✅ Repository Analysis Engine (200+ lines)
- ✅ FastAPI REST API (500+ lines)
- ✅ Database Models (8 tables)
- ✅ Session Manager with Auto-Cleanup

### Documentation
- ✅ 700+ lines of guides and references
- ✅ Architecture and design documents
- ✅ Deployment guides (AWS, Azure, GCP)
- ✅ Production hardening guide
- ✅ Implementation roadmap

### Infrastructure
- ✅ Docker & Docker Compose
- ✅ PostgreSQL + Redis
- ✅ Kubernetes ready
- ✅ Cloud deployment templates

### Examples & Tests
- ✅ Runnable workflow examples
- ✅ Test suite structure
- ✅ API testing documentation

---

## 🎓 Learning Path

1. **Understand the Basics** (10 min)
   - Read this README
   - Review [GETTING_STARTED.md](./GETTING_STARTED.md)

2. **Try It Out** (10 min)
   - Run `python3 app/cli.py`
   - Configure a test repository
   - Integrate with your AI tool

3. **Understand the Architecture** (30 min)
   - Read [ENTERPRISE_ARCHITECTURE.md](./ENTERPRISE_ARCHITECTURE.md)
   - Review database schema in [PROJECT_SCAFFOLD_SUMMARY.md](./PROJECT_SCAFFOLD_SUMMARY.md)
   - Check API endpoints in [app/README.md](./app/README.md)

4. **Dive Deep** (1-2 hours)
   - Study [app/TECHNICAL_OVERVIEW.md](./app/TECHNICAL_OVERVIEW.md)
   - Review source code with comments
   - Run [EXAMPLES.py](./app/EXAMPLES.py)

5. **Deploy** (2-4 hours)
   - Follow [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)
   - Apply [PRODUCTION_HARDENING.md](./PRODUCTION_HARDENING.md)
   - Set up monitoring and alerts

---

## 📈 Next Steps

1. **Run the CLI**
   ```bash
   python3 app/cli.py
   ```

2. **Configure Your First Repository**
   - Enter a GitHub URL
   - Select your platform
   - Get API key and setup instructions

3. **Integrate with Your AI Tool**
   - Follow platform-specific instructions
   - Add the MCP server configuration

4. **Start Using It**
   - Ask your AI about the repository
   - Explore different repositories

5. **Deploy to Cloud** (Optional)
   - Follow [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)
   - Set up production monitoring

---

**Ready to get started? Run `python3 app/cli.py` 🚀**
