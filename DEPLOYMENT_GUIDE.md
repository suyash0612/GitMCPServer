# Phase 2: Deployment Guide

## Local Docker Deployment

### Quick Start (Recommended for Testing)

```bash
# 1. Navigate to project directory
cd /Users/suyash/Documents/MSBA\ Coursework/projects/GitMCPServer/GitMCPServer

# 2. Create .env file if not exists
cp app/.env.example app/.env

# 3. Start all services with automatic migrations
docker-compose up -d

# 4. Verify services are healthy
docker-compose ps

# 5. Check logs
docker-compose logs -f api

# 6. Test API
curl http://localhost:3000/health

# 7. Access services
# - API Docs: http://localhost:3000/docs
# - pgAdmin: http://localhost:5050 (admin/admin)
# - Redis Commander: http://localhost:8081 (with -d dev profile)
```

### With Development Tools (pgAdmin + Redis Commander)

```bash
docker-compose --profile dev up -d
```

---

## Docker Build & Push

### Build Docker Images

```bash
# Build API Server image
docker build -t gitmcp/api:latest -f app/Dockerfile .

# Build MCP Server image
docker build -t gitmcp/mcp-server:latest -f Dockerfile.mcp-server .

# Tag for registry (e.g., Docker Hub, Azure Container Registry)
docker tag gitmcp/api:latest <your-registry>/gitmcp/api:latest
docker tag gitmcp/mcp-server:latest <your-registry>/gitmcp/mcp-server:latest
```

### Push to Docker Registry

**Docker Hub:**
```bash
docker login
docker push gitmcp/api:latest
docker push gitmcp/mcp-server:latest
```

**Azure Container Registry:**
```bash
# Login
az acr login --name <your-registry>

# Push
docker push <your-registry>.azurecr.io/gitmcp/api:latest
docker push <your-registry>.azurecr.io/gitmcp/mcp-server:latest
```

---

## Service Architecture

### What Each Service Does

| Service | Container | Purpose | Port | Startup |
|---------|-----------|---------|------|---------|
| **postgres** | `gitmcp-postgres` | Database | 5432 | Always |
| **redis** | `gitmcp-redis` | Cache & Sessions | 6379 | Always |
| **migrate** | `gitmcp-migrate` | Run migrations | - | Once, then stops |
| **api** | `gitmcp-api` | Main API server | 3000 | After migration |
| **pgadmin** | `gitmcp-pgadmin` | DB UI (dev only) | 5050 | With --profile dev |
| **redis-commander** | `gitmcp-redis-commander` | Cache UI (dev only) | 8081 | With --profile dev |

### Service Dependencies

```
postgres (health: 10s)
    ↓
redis (health: 10s)
    ↓
migrate (runs once)
    ↓
api (starts after migration completes)
```

---

## Health Checks

Each service has built-in health checks:

```bash
# Check all services
docker-compose ps

# Check specific service
docker-compose ps api

# View logs with health status
docker-compose logs
```

### Health Check Endpoints

**API Server:**
```bash
curl http://localhost:3000/health
# Returns: {"status": "healthy", "version": "1.0.0", ...}
```

**Database:**
```bash
docker exec gitmcp-postgres psql -U postgres -d gitmcp_db -c "SELECT 1"
```

**Redis:**
```bash
docker exec gitmcp-redis redis-cli ping
# Returns: PONG
```

---

## Database Migrations

### How Migrations Work

1. **Automatic on Startup**
   - `migrate` service runs `init_db()` function
   - Creates all 8 tables with indexes
   - Runs once, then exits
   - `api` service starts only after migration completes

2. **Manual Migration (if needed)**
   ```bash
   docker-compose exec api python -m alembic upgrade head
   ```

3. **Check Migration Status**
   ```bash
   docker-compose exec api python -m alembic current
   ```

4. **Rollback (careful!)**
   ```bash
   docker-compose exec api python -m alembic downgrade -1
   ```

### Initial Database Setup

After containers start:
```bash
# Check database is ready
docker-compose exec postgres psql -U postgres -d gitmcp_db -c "\dt"

# Should show 8 tables:
# - api_keys
# - servers
# - sessions
# - deployments
# - request_logs
# - resource_usage
# - audit_logs
```

---

## Environment Configuration

### Docker Compose Environment

Edit `app/.env` to customize:

```bash
# App Settings
DEBUG=true
ENVIRONMENT=development
LOG_LEVEL=DEBUG

# Database
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/gitmcp_db
DATABASE_ECHO=false

# Redis
REDIS_URL=redis://redis:6379/0
SESSION_TTL_SECONDS=1800

# Containers
CONTAINER_IMAGE=gitmcp/mcp-server:latest
CONTAINER_MEMORY_MB=512
CONTAINER_CPU_MILLICORES=500
DEPLOYMENT_TYPE=docker

# GitHub (optional)
GITHUB_TOKEN=<your-github-token>
```

### Production Environment Variables

For production (Azure, Kubernetes):

```bash
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=WARNING

# Database (Azure PostgreSQL)
DATABASE_URL=postgresql://user:pass@host.postgres.database.azure.com:5432/gitmcp_db

# Redis (Azure Cache)
REDIS_URL=redis://:password@host.redis.cache.windows.net:6379

# Azure
AZURE_SUBSCRIPTION_ID=...
AZURE_RESOURCE_GROUP=...
AZURE_CONTAINER_REGISTRY=...

# Monitoring
ENABLE_APPLICATION_INSIGHTS=true
APP_INSIGHTS_CONNECTION_STRING=...
```

---

## Troubleshooting

### Service Won't Start

**API Container Failed:**
```bash
docker-compose logs api
# Check for database connection errors
# Check for port 3000 already in use
```

**Migration Failed:**
```bash
docker-compose logs migrate
# Check database connectivity
# Check SQL errors
```

**Solution:**
```bash
# Clean up and restart
docker-compose down -v  # Remove volumes!
docker-compose up -d
```

### Port Already in Use

```bash
# Find what's using the port
lsof -i :3000

# Kill the process or use different port
# Edit docker-compose.yml: "3001:3000" instead of "3000:3000"
```

### Database Connection Issues

```bash
# Test PostgreSQL connection
docker-compose exec postgres psql -U postgres -d gitmcp_db

# Test Redis connection
docker-compose exec redis redis-cli ping
```

### Reset Everything

```bash
# Stop all containers
docker-compose down

# Remove all data
docker-compose down -v

# Rebuild from scratch
docker-compose build --no-cache
docker-compose up -d
```

---

## Performance Tuning

### Resource Limits

In `docker-compose.yml`:

```yaml
api:
  resources:
    limits:
      cpus: '1'
      memory: 1G
    reservations:
      cpus: '0.5'
      memory: 512M
```

### Database Connection Pooling

In `core/database.py`:
```python
pool_size=20        # Max connections from pool
max_overflow=40     # Max additional connections
```

### Redis Persistence

In `docker-compose.yml`:
```bash
command: redis-server --appendonly yes --save 60 1000
```

---

## Monitoring & Logging

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api

# Last 100 lines
docker-compose logs --tail=100 api

# With timestamps
docker-compose logs -f --timestamps api
```

### Check Resource Usage

```bash
# CPU/Memory usage
docker stats

# Container details
docker inspect gitmcp-api

# Network usage
docker ps --format "table {{.ID}}\t{{.Names}}\t{{.Status}}"
```

### Database Monitoring

Access pgAdmin: http://localhost:5050
- Email: admin@gitmcp.local
- Password: admin

Add server:
- Host: postgres
- Port: 5432
- Username: postgres
- Password: postgres
- Database: gitmcp_db

---

## Deployment Workflow

### Step 1: Local Testing
```bash
docker-compose up -d
curl http://localhost:3000/health
# Test all endpoints manually
```

### Step 2: Build Images
```bash
docker build -t gitmcp/api:v1.0.0 -f app/Dockerfile .
docker build -t gitmcp/mcp-server:v1.0.0 -f Dockerfile.mcp-server .
```

### Step 3: Push to Registry
```bash
docker push <registry>/gitmcp/api:v1.0.0
docker push <registry>/gitmcp/mcp-server:v1.0.0
```

### Step 4: Deploy to Azure (Phase 3)
- Azure Container Instances
- Azure Kubernetes Service (AKS)
- Azure App Service

---

## Docker Best Practices Used

✅ Multi-stage builds (could optimize further)
✅ Non-root user (appuser)
✅ Health checks on all services
✅ Minimal base images (python:3.11-slim)
✅ Layer caching optimization
✅ Environment variables for config
✅ Service dependencies (depends_on)
✅ Volume persistence
✅ Network isolation
✅ Container limits (can add resources)

---

## Files in Phase 2

| File | Purpose |
|------|---------|
| `Dockerfile` (updated) | API Server container |
| `Dockerfile.mcp-server` | MCP Server container |
| `docker-compose.yml` (updated) | Complete stack with migrations |
| `DEPLOYMENT_GUIDE.md` | This file |

---

## Next: Phase 3

After Phase 2 completes:
1. Azure Container Registry setup
2. Azure Container Instances deployment
3. Azure Kubernetes Service (AKS) setup
4. Auto-scaling configuration
5. Load testing

---

**Status**: Phase 2 Ready for Deployment ✅
