# Setup & Development Guide

## Local Development Setup

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- PostgreSQL (or use Docker)
- Redis (or use Docker)
- Git

### Quick Start (Using Docker Compose)

```bash
# 1. Copy environment file
cp .env.example .env

# 2. Start all services
docker-compose up -d

# 3. Wait for services to be healthy
docker-compose ps

# 4. Apply database migrations
docker exec gitmcp-api alembic upgrade head

# 5. API is now running at http://localhost:3000
```

Access the API:
- **API Docs**: http://localhost:3000/docs
- **Health Check**: http://localhost:3000/health
- **pgAdmin**: http://localhost:5050
- **Redis Commander**: http://localhost:8081

### Local Setup (Without Docker)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start PostgreSQL
postgres -D /usr/local/var/postgres

# 3. Start Redis
redis-server

# 4. Set environment variables
export DATABASE_URL=postgresql://localhost/gitmcp_db
export REDIS_URL=redis://localhost:6379/0
export DEBUG=true

# 5. Run database migrations
alembic upgrade head

# 6. Start the API server
python -m uvicorn api.main:app --reload
```

## Project Structure

```
app/
├── api/                          # FastAPI routes and models
│   ├── main.py                  # FastAPI application
│   ├── schemas.py               # Pydantic models
│   ├── middleware/              # Authentication, logging, etc.
│   │   └── auth.py             # API key validation
│   └── routes/                  # API endpoints
│       ├── servers.py           # Server management
│       └── sessions.py          # Session management (w/ auto-cleanup)
│
├── core/                         # Core application logic
│   ├── config.py               # Configuration management
│   ├── database.py             # Database connections
│   ├── session_manager.py      # Session lifecycle & auto-cleanup
│   └── container_manager.py    # Container spawning & cleanup
│
├── db/                           # Database layer
│   ├── models.py               # SQLAlchemy models
│   └── migrations/             # Alembic migrations
│
├── mcp/                          # MCP framework (existing)
│   └── ...
│
├── tests/                        # Test suite
│   ├── unit/                   # Unit tests
│   └── integration/            # Integration tests
│
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Container image
├── .env.example               # Example environment variables
└── main.py                    # Entry point

```

## Key Features

### 1. Session-Based Auto-Cleanup ✅
- Sessions auto-terminate after inactivity (30 min default)
- Max session duration limit (8 hours default)
- Graceful shutdown with resource cleanup
- Container termination, ngrok tunnel closure, cost calculation

### 2. API Key Authentication ✅
- Secure API key generation
- Key expiration support
- Usage tracking & audit logging
- Key revocation capability

### 3. Server Management ✅
- GitHub repository analysis
- Metadata caching
- Multi-user isolation
- Server listing, creation, deletion

### 4. Session Management ✅
- Session creation & tracking
- Activity monitoring
- Automatic cleanup on timeout
- Cost calculation per session

### 5. Container Management ✅
- Docker container spawning
- Resource limits (CPU, memory)
- Health monitoring
- Graceful termination

## API Endpoints

### Authentication
```
POST /api/v1/auth/keys          # Create API key
GET  /api/v1/auth/keys          # List API keys
DELETE /api/v1/auth/keys/{id}   # Revoke API key
```

### Server Management
```
POST /api/v1/servers/create     # Create server for GitHub repo
GET  /api/v1/servers            # List user's servers
GET  /api/v1/servers/{id}       # Get server details
DELETE /api/v1/servers/{id}     # Delete server

GET  /api/v1/servers/{id}/setup-instructions  # Get setup for AI tools
```

### Session Management
```
POST /api/v1/sessions/start                    # Start new session
GET  /api/v1/sessions                          # List sessions
GET  /api/v1/sessions/{id}                     # Get session status
POST /api/v1/sessions/{id}/end                 # End session (cleanup)
POST /api/v1/sessions/{id}/heartbeat           # Keep-alive heartbeat
```

### Health & Admin
```
GET  /health                    # System health check
GET  /                          # API information
```

## Database Schema

### Core Tables
- `api_keys` - User API keys for authentication
- `servers` - GitHub repository server configurations
- `sessions` - Active sessions with lifecycle tracking
- `deployments` - Container deployment info
- `request_logs` - Request/response audit trail
- `resource_usage` - Resource metrics for cost calculation
- `audit_logs` - Administrative action audit trail

See `db/models.py` for full schema definition.

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app

# Run specific test
pytest tests/unit/test_auth.py

# Run integration tests
pytest tests/integration/
```

## Configuration

Edit `.env` file to configure:

| Variable | Default | Description |
|----------|---------|-------------|
| DEBUG | false | Enable debug mode |
| ENVIRONMENT | development | Environment (development, staging, production) |
| DATABASE_URL | postgres://... | PostgreSQL connection string |
| REDIS_URL | redis://... | Redis connection string |
| SESSION_TTL_SECONDS | 1800 | Session inactivity timeout (30 min) |
| MAX_SESSION_DURATION_SECONDS | 28800 | Max session duration (8 hours) |
| CONTAINER_MEMORY_MB | 512 | Memory per container (MB) |
| CONTAINER_CPU_MILLICORES | 500 | CPU per container (millicores) |
| DEPLOYMENT_TYPE | docker | docker, aks, container-instance |
| NGROK_ENABLED | false | Enable ngrok for development |

## Development Workflow

### 1. Create a new endpoint
```python
# api/routes/my_feature.py
from fastapi import APIRouter, Depends
from api.middleware.auth import get_current_user

router = APIRouter(prefix="/api/v1/my-feature", tags=["my-feature"])

@router.get("/")
async def my_endpoint(user_id = Depends(get_current_user)):
    return {"message": "Hello!"}
```

Then register in `api/main.py`:
```python
from api.routes import my_feature
app.include_router(my_feature.router)
```

### 2. Add database model
```python
# db/models.py
class MyModel(Base):
    __tablename__ = "my_models"
    id = Column(UUID, primary_key=True)
    # Add columns...
```

Create migration:
```bash
alembic revision --autogenerate -m "Add MyModel"
alembic upgrade head
```

### 3. Add API schema
```python
# api/schemas.py
class MySchema(BaseModel):
    field1: str
    field2: int
```

## Monitoring & Logging

- Logs are stored in `logs/` directory
- Use Application Insights for production monitoring
- Redis Commander available at http://localhost:8081
- pgAdmin available at http://localhost:5050

## Troubleshooting

### Database connection error
```bash
# Check PostgreSQL is running
docker exec gitmcp-postgres psql -U postgres -d gitmcp_db

# Check connection string in .env
```

### Redis connection error
```bash
# Check Redis is running
docker exec gitmcp-redis redis-cli ping

# Should respond with "PONG"
```

### Container fails to start
```bash
# Check Docker logs
docker-compose logs api

# Check if port 3000 is in use
lsof -i :3000
```

### Database migration issues
```bash
# Reset migrations (dev only!)
alembic downgrade base
alembic upgrade head
```

## Next Steps

1. ✅ Local setup complete
2. → Add more endpoints (MCP protocol, auth endpoints)
3. → Write tests
4. → Deploy to Docker registry
5. → Deploy to Azure Container Instances
6. → Set up Kubernetes (AKS)
7. → Production hardening

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Azure Container Instances](https://learn.microsoft.com/en-us/azure/container-instances/)
- [Kubernetes Documentation](https://kubernetes.io/docs/)
