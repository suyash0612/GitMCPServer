# Enterprise Architecture: GitHub MCP Server Platform

## Vision: Production-Grade, Fully Scalable System

A **cloud-native, multi-tenant platform** where users get instant, secure access to GitHub analysis through AI agents, with **automatic resource cleanup** after sessions end.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        AI Tools Layer                            │
│  Claude Code │ Copilot Studio │ Windsurf │ Nimbalyst │ Others   │
└────────────────────────┬──────────────────────────────────────────┘
                         │ (HTTPS + API Key)
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Azure Front Door (CDN + WAF)                  │
│              (Global load balancing, DDoS protection)            │
└────────────────────────┬──────────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Container    │  │ Container    │  │ Container    │
│ Instance 1   │  │ Instance 2   │  │ Instance N   │
│ (API Server) │  │ (API Server) │  │ (API Server) │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │
       └─────────────────┼─────────────────┘
                         ▼
        ┌────────────────────────────────┐
        │  Session Manager (Redis/Cache) │
        │  - Session tokens              │
        │  - Server lifecycle tracking   │
        │  - Cleanup scheduling          │
        └────────────┬───────────────────┘
                     │
        ┌────────────┴─────────────┐
        ▼                          ▼
   ┌─────────────────┐      ┌──────────────────┐
   │   PostgreSQL    │      │  Blob Storage    │
   │  (Config + API  │      │  (Logs, configs) │
   │   Keys + Audit  │      │                  │
   │   Logs)         │      │                  │
   └─────────────────┘      └──────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│              MCP Server Container Pool (Kubernetes)              │
│  One container spawned per session, auto-terminated after use   │
│  - Resource limits: 512MB RAM, 1 CPU per container              │
│  - Auto-scale: 0-100 instances based on demand                  │
│  - Network: Isolated by session ID                              │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                  Monitoring & Observability                      │
│  Azure Application Insights │ Log Analytics │ Cost Management    │
└─────────────────────────────────────────────────────────────────┘
```

---

## Core Features: Session-Based Resource Lifecycle

### Session Flow

```
1. User Creates Server
   ├─ API request: POST /api/v1/servers/create
   ├─ Authenticate: Verify API key
   ├─ Store in database: server config
   └─ Create session: Generate session token + tracking ID

2. Session Starts
   ├─ Spawn container: One MCP server instance per session
   ├─ Register in Redis: Track session→container mapping
   ├─ Set TTL timers: Inactivity timeout (30 min) + max duration (8 hours)
   └─ Return: Public endpoint URL + session token

3. AI Tool Uses Server
   ├─ Send requests: MCP protocol calls
   ├─ Route via session: Container determined by session token
   ├─ Track activity: Reset inactivity timer on each request
   └─ Log usage: For audit and analytics

4. Session Ends (AUTOMATIC CLEANUP)
   ├─ User closes AI tool OR
   ├─ Inactivity timeout (30 min) OR
   ├─ Max session duration (8 hours) reached
   │
   ├─ Cleanup triggered:
   ├─ ✅ Kill container: Free compute resources
   ├─ ✅ Close ngrok tunnel: Free networking resources
   ├─ ✅ Release database connections
   ├─ ✅ Store final logs: For audit/debugging
   ├─ ✅ Update session status: Mark as "terminated"
   └─ ✅ Calculate & log costs

5. Grace Period (Optional)
   └─ Keep config in DB for 7 days: User can recreate session
```

---

## Technology Stack (Azure Ecosystem)

| Layer | Technology | Why |
|-------|-----------|-----|
| **API Gateway** | Azure Container Instances or App Service | Serverless, auto-scaling, managed |
| **Load Balancing** | Azure Front Door | Global CDN, WAF, DDoS protection |
| **Database** | Azure Database for PostgreSQL | Managed, scalable, reliable |
| **Session/Cache** | Azure Cache for Redis | Fast session tracking, TTL management |
| **Container Orchestration** | Azure Kubernetes Service (AKS) | Auto-scaling, resource management |
| **Container Registry** | Azure Container Registry | Private image storage, fast pulls |
| **Secrets Management** | Azure Key Vault | API keys, GitHub tokens, credentials |
| **Monitoring** | Application Insights + Log Analytics | Distributed tracing, metrics, alerting |
| **Cost Tracking** | Azure Cost Management | Track spend per session/user |
| **Storage** | Azure Blob Storage | Logs, configs, backups |

---

## Database Schema

### Core Tables

```sql
-- Users/API Keys
CREATE TABLE api_keys (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL,
    key_hash VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    last_used TIMESTAMP,
    expires_at TIMESTAMP,
    status ENUM('active', 'revoked', 'expired')
);

-- Server Configurations
CREATE TABLE servers (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL,
    repo_url VARCHAR(500) NOT NULL,
    repo_name VARCHAR(255),
    status ENUM('created', 'active', 'terminated', 'error'),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP,
    UNIQUE(user_id, repo_url)
);

-- Sessions (Heart of resource lifecycle)
CREATE TABLE sessions (
    id UUID PRIMARY KEY,
    server_id UUID REFERENCES servers(id),
    session_token VARCHAR(255) UNIQUE,
    container_id VARCHAR(255),  -- Docker/K8s container ID
    status ENUM('created', 'running', 'idle', 'terminated', 'error'),
    created_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    ended_at TIMESTAMP,
    last_activity TIMESTAMP DEFAULT NOW(),
    inactivity_timeout_seconds INT DEFAULT 1800,  -- 30 min
    max_duration_seconds INT DEFAULT 28800,  -- 8 hours
    public_url VARCHAR(500),  -- ngrok or service endpoint
    metadata JSONB,  -- Custom data per session
    FOREIGN KEY (server_id) REFERENCES servers(id)
);

-- Request Logs (Audit trail)
CREATE TABLE request_logs (
    id UUID PRIMARY KEY,
    session_id UUID REFERENCES sessions(id),
    request_type VARCHAR(50),  -- 'initialize', 'tools/call', 'cleanup'
    request_body JSONB,
    response_status INT,
    response_time_ms INT,
    error_message TEXT,
    timestamp TIMESTAMP DEFAULT NOW(),
    INDEX (session_id, timestamp)
);

-- Resource Usage (Cost tracking)
CREATE TABLE resource_usage (
    id UUID PRIMARY KEY,
    session_id UUID REFERENCES sessions(id),
    container_memory_mb INT,
    container_cpu_millicores INT,
    uptime_seconds INT,
    estimated_cost_cents DECIMAL(10, 2),
    timestamp TIMESTAMP DEFAULT NOW()
);

-- Deployments (Track where server is deployed)
CREATE TABLE deployments (
    id UUID PRIMARY KEY,
    session_id UUID REFERENCES sessions(id),
    deployment_type ENUM('ngrok', 'aks', 'container-instance'),
    deployment_id VARCHAR(255),  -- External ID (ngrok URL, pod name, etc.)
    region VARCHAR(50),
    status ENUM('starting', 'running', 'stopping', 'stopped'),
    created_at TIMESTAMP DEFAULT NOW(),
    terminated_at TIMESTAMP
);
```

---

## Session Management & Auto-Cleanup

### Implementation Details

#### 1. Session Creation

```python
@app.post("/api/v1/servers/create")
async def create_server(req: CreateServerRequest):
    # 1. Validate API key
    user_id = validate_api_key(req.api_key)

    # 2. Create server config
    server = await db.servers.create({
        "user_id": user_id,
        "repo_url": req.github_url,
        "status": "created"
    })

    # 3. Create session
    session = await create_session(server.id)

    # 4. Spawn container
    container = await spawn_mcp_container(server, session)

    # 5. Register in Redis
    redis.setex(
        f"session:{session.id}",
        ttl=1800,  # 30 min inactivity
        value={
            "container_id": container.id,
            "server_id": server.id,
            "created_at": now(),
            "last_activity": now()
        }
    )

    # 6. Schedule cleanup jobs
    schedule_inactivity_cleanup(session.id, timeout=1800)
    schedule_max_duration_cleanup(session.id, max_duration=28800)

    return {
        "server_id": server.id,
        "session_id": session.id,
        "session_token": session.token,
        "public_url": session.public_url,
        "api_key": req.api_key,
        "setup_instructions": generate_setup_instructions(...)
    }
```

#### 2. Activity Tracking

```python
@app.post("/api/v1/mcp/tools/call")
async def mcp_tools_call(session_token: str, request: MCPRequest):
    session = await get_session(session_token)

    # Update last activity
    redis.expire(f"session:{session.id}", 1800)  # Reset TTL
    await db.sessions.update(session.id, {
        "last_activity": now()
    })

    # Route to container
    response = await call_mcp_container(session.container_id, request)

    # Log request
    await log_request(session.id, request, response)

    return response
```

#### 3. Automatic Cleanup

```python
async def cleanup_session(session_id: str, reason: str):
    """
    Gracefully terminate session and all resources
    Reason: 'session_ended' | 'inactivity_timeout' | 'max_duration'
    """
    session = await db.sessions.get(session_id)

    # 1. Kill container
    try:
        await kill_container(session.container_id)
    except Exception as e:
        log_error(f"Failed to kill container: {e}")

    # 2. Close ngrok tunnel
    if session.public_url:
        try:
            await ngrok.disconnect(session.public_url)
        except:
            pass

    # 3. Store final logs
    final_logs = await get_session_logs(session_id)
    await save_logs_to_blob_storage(session_id, final_logs)

    # 4. Calculate costs
    usage = await calculate_resource_usage(session_id)
    estimated_cost = usage.uptime_seconds * COST_PER_SECOND

    # 5. Update database
    await db.sessions.update(session_id, {
        "status": "terminated",
        "ended_at": now(),
        "estimated_cost_cents": estimated_cost,
        "termination_reason": reason
    })

    # 6. Clean up Redis
    redis.delete(f"session:{session_id}")

    # 7. Send notification
    await notify_user(session.user_id, {
        "event": "session_terminated",
        "duration_minutes": duration_minutes,
        "estimated_cost": f"${estimated_cost / 100:.2f}",
        "logs_url": f"blob_storage://logs/{session_id}"
    })

# Background job to check for inactivity
async def inactivity_cleanup_job():
    """Run every 5 minutes"""
    idle_sessions = await db.sessions.find({
        "status": "running",
        "last_activity < ": now() - 1800  # 30 min
    })

    for session in idle_sessions:
        await cleanup_session(session.id, reason="inactivity_timeout")

# Background job for max duration
async def max_duration_cleanup_job():
    """Run every 30 minutes"""
    expired_sessions = await db.sessions.find({
        "status": "running",
        "created_at < ": now() - 28800  # 8 hours
    })

    for session in expired_sessions:
        await cleanup_session(session.id, reason="max_duration")
```

---

## Deployment Architecture

### Option 1: Azure Container Instances (Simplest)

```yaml
# API Gateway (Always running)
API-Container:
  image: ghcr.io/yourorg/mcp-api:latest
  cpu: 2
  memory: 2G
  replicas: 3  # For HA

# MCP Servers (On-demand)
MCP-Container-Pool:
  image: ghcr.io/yourorg/mcp-server:latest
  cpu: 0.5
  memory: 512M
  instances: 0-100  # Auto-scale
  lifetime: session-based  # Auto-delete
```

### Option 2: Azure Kubernetes Service (Recommended for Scale)

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mcp-api-gateway
spec:
  replicas: 3
  selector:
    matchLabels:
      app: mcp-api
  template:
    metadata:
      labels:
        app: mcp-api
    spec:
      containers:
      - name: api
        image: ghcr.io/yourorg/mcp-api:latest
        resources:
          requests:
            cpu: 500m
            memory: 1Gi
          limits:
            cpu: 1000m
            memory: 2Gi
        env:
        - name: AZURE_CACHE_CONNECTION
          valueFrom:
            secretKeyRef:
              name: azure-secrets
              key: redis-connection
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: azure-secrets
              key: postgres-url
---
# MCP Server spawning is done via Job/Pod creation
# Triggered by the API when creating a session
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: mcp-api-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: mcp-api-gateway
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

---

## Docker Images

### API Server Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 3000

CMD ["python", "-m", "uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "3000"]
```

### MCP Server Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ .

# Run the MCP server with environment variables
CMD ["python", "mcp_github_server.py", \
     "--server-id=${SERVER_ID}", \
     "--api-key=${API_KEY}", \
     "--repo-url=${REPO_URL}"]
```

---

## Cost Optimization

### Per-Session Cost Calculation

```python
def calculate_session_cost(session):
    # Container: $0.00001389 per CPU-second + $0.00000278 per MB-second
    container_uptime_seconds = (session.ended_at - session.started_at).total_seconds()

    cpu_cost = 0.5 * container_uptime_seconds * 0.00001389  # 0.5 CPU
    memory_cost = 512 * container_uptime_seconds * 0.00000278  # 512 MB

    # Storage: $0.0184 per GB per month (for logs)
    logs_size_mb = len(session.logs) / 1024 / 1024
    storage_cost = (logs_size_mb / 1024 / 730) * 0.0184  # 730 hours/month

    total_cost_cents = (cpu_cost + memory_cost + storage_cost) * 100

    return {
        "cpu_cost": cpu_cost,
        "memory_cost": memory_cost,
        "storage_cost": storage_cost,
        "total_cost_usd": total_cost_cents / 100
    }

# Example: 10-min session = ~$0.05 USD
```

### Cost Optimization Strategies

1. **Spot Instances**: Use Azure Spot VMs for MCP servers (70% cheaper)
2. **Right-sizing**: Adjust resource limits based on actual usage
3. **Cleanup**: Aggressive termination saves costs (key feature!)
4. **Caching**: Reuse analyzed repos within time window
5. **Reserved Instances**: API gateway runs 24/7, buy 1-year reserved

---

## Security Architecture

### Authentication & Authorization

```python
# 1. API Key Generation
def generate_api_key() -> str:
    """Generate cryptographically secure key"""
    key_bytes = secrets.token_bytes(32)
    key_str = base64.urlsafe_b64encode(key_bytes).decode('utf-8')
    key_hash = hashlib.sha256(key_str.encode()).hexdigest()
    return f"gitmcp_{key_str}", key_hash

# 2. Key Validation Middleware
async def verify_api_key(api_key: str, db: Database):
    """Verify API key and return user_id"""
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    key_record = await db.api_keys.find_one({
        "key_hash": key_hash,
        "status": "active",
        "expires_at >": now()
    })
    if not key_record:
        raise HTTPException(status_code=401, detail="Invalid API key")

    # Update last_used for audit trail
    await db.api_keys.update(key_record.id, {"last_used": now()})
    return key_record.user_id

# 3. Session Token Validation
async def verify_session_token(session_token: str, db: Database):
    """Verify session belongs to authenticated user"""
    session = await db.sessions.find_one({"session_token": session_token})
    if not session or session.status == "terminated":
        raise HTTPException(status_code=401, detail="Invalid session")
    return session
```

### Network Security

- **Azure Front Door**: Global load balancing + DDoS protection
- **WAF Rules**: Protect against SQL injection, XSS, bot attacks
- **VNet Isolation**: MCP servers run in isolated network namespace
- **TLS Encryption**: All traffic encrypted in transit
- **Azure Key Vault**: Store secrets, never in code/config

---

## Monitoring & Observability

### Key Metrics

```python
# Application Insights instrumentation
from azure.monitor.opentelemetry import configure_azure_monitor

configure_azure_monitor()

# Tracked metrics:
# 1. Session Lifecycle
metrics = {
    "sessions_created": Counter,
    "sessions_terminated": Counter,
    "sessions_inactivity_timeout": Counter,
    "average_session_duration": Histogram,
}

# 2. Resource Usage
metrics = {
    "container_cpu_utilization": Gauge,
    "container_memory_utilization": Gauge,
    "api_response_time_ms": Histogram,
}

# 3. Costs
metrics = {
    "estimated_daily_cost": Gauge,
    "cost_per_session_cents": Histogram,
    "concurrent_sessions": Gauge,
}

# Alerts
alerts = {
    "error_rate > 5%": "Page on-call engineer",
    "container_memory > 90%": "Scale up or kill old sessions",
    "api_latency > 1000ms": "Investigate bottleneck",
    "daily_cost > budget": "Notify admin",
}
```

---

## Implementation Roadmap

### Phase 1: Foundation (Weeks 1-3)
- ✅ FastAPI + PostgreSQL setup
- ✅ Authentication & API keys
- ✅ Session management
- ✅ Manual testing on localhost

### Phase 2: Containerization (Weeks 3-4)
- ✅ Docker images (API + MCP server)
- ✅ Docker Compose for local testing
- ✅ Container Registry (ACR)

### Phase 3: Azure Deployment (Weeks 4-6)
- ✅ Azure Container Instances (initial)
- ✅ PostgreSQL managed database
- ✅ Redis cache
- ✅ Application Insights monitoring

### Phase 4: Auto-Cleanup (Weeks 5-6)
- ✅ Session lifecycle management
- ✅ Inactivity detection
- ✅ Graceful cleanup
- ✅ Resource termination

### Phase 5: Kubernetes & Scale (Weeks 6-8)
- ✅ Migrate to AKS
- ✅ Auto-scaling policies
- ✅ Load balancing
- ✅ Blue-green deployments

### Phase 6: Production Hardening (Weeks 8-10)
- ✅ Security scanning
- ✅ Load testing
- ✅ Cost optimization
- ✅ Documentation

---

## API Endpoints

```
# Server Management
POST   /api/v1/servers/create                 - Create new server
GET    /api/v1/servers                        - List user's servers
GET    /api/v1/servers/{server_id}            - Get server details
DELETE /api/v1/servers/{server_id}            - Delete server

# Session Management
POST   /api/v1/sessions/{server_id}/start     - Start new session
GET    /api/v1/sessions/{session_id}          - Get session status
DELETE /api/v1/sessions/{session_id}/end      - End session (cleanup)

# MCP Protocol
POST   /api/v1/mcp/initialize                 - Initialize MCP
POST   /api/v1/mcp/tools/call                 - Call MCP tool
POST   /api/v1/mcp/resources/list             - List resources
POST   /api/v1/mcp/prompts/list               - List prompts

# Billing & Usage
GET    /api/v1/usage/sessions                 - List session usage
GET    /api/v1/usage/costs                    - Cost breakdown
GET    /api/v1/usage/analytics                - Analytics dashboard

# Admin
GET    /api/v1/admin/health                   - System health
GET    /api/v1/admin/metrics                  - Prometheus metrics
POST   /api/v1/admin/cleanup-stale-sessions   - Manual cleanup
```

---

## Success Metrics

- ✅ Session creation: < 5 seconds
- ✅ MCP request latency: < 500ms
- ✅ Cleanup time: < 10 seconds after session end
- ✅ 99.9% uptime (3 nines)
- ✅ Cost: < $0.10 per session hour
- ✅ Concurrent support: 100+ simultaneous sessions
- ✅ Auto-scaling: Scale to 0 during idle hours

---

## Next Steps

1. **Code scaffolding** - Generate project structure
2. **Database setup** - Create schema and migrations
3. **Core API** - Implement session management
4. **Containerization** - Build Docker images
5. **Azure integration** - Deploy to Container Instances
6. **Testing** - Load tests, security scans
7. **Documentation** - API docs, deployment guides

Ready to implement? 🚀
