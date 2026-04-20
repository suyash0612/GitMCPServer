"""
Pydantic schemas for request/response validation
"""

from pydantic import BaseModel, Field, HttpUrl, validator
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID


# ============ Authentication & API Keys ============

class CreateAPIKeyRequest(BaseModel):
    """Request to create a new API key"""
    name: Optional[str] = Field(None, description="Human-readable name for the API key")
    expires_in_days: Optional[int] = Field(None, description="Days until key expires (None = never)")


class APIKeyResponse(BaseModel):
    """API Key response (only shown once at creation)"""
    id: UUID
    key: str  # Full key, only shown once
    key_preview: str
    name: Optional[str]
    created_at: datetime
    expires_at: Optional[datetime]

    class Config:
        from_attributes = True


class APIKeyListResponse(BaseModel):
    """API Key in list response (no full key shown)"""
    id: UUID
    key_preview: str
    name: Optional[str]
    created_at: datetime
    last_used: Optional[datetime]
    expires_at: Optional[datetime]
    status: str

    class Config:
        from_attributes = True


# ============ Server Management ============

class CreateServerRequest(BaseModel):
    """Request to create a new MCP server for a GitHub repository"""
    github_url: HttpUrl = Field(..., description="GitHub repository URL (e.g., https://github.com/facebook/react)")
    name: Optional[str] = Field(None, description="Optional friendly name for this server")

    @validator("github_url")
    def validate_github_url(cls, v):
        url_str = str(v)
        if not url_str.startswith("https://github.com/"):
            raise ValueError("Must be a valid GitHub URL (https://github.com/owner/repo)")
        return url_str


class ServerResponse(BaseModel):
    """Server configuration response"""
    id: UUID
    repo_url: str
    repo_name: Optional[str]
    repo_owner: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime
    metadata: Dict[str, Any]

    class Config:
        from_attributes = True


class ServerListResponse(BaseModel):
    """List of servers"""
    servers: List[ServerResponse]
    total: int
    page: int
    limit: int


# ============ Session Management ============

class StartSessionRequest(BaseModel):
    """Request to start a new session for a server"""
    server_id: UUID


class SessionResponse(BaseModel):
    """Session details"""
    id: UUID
    server_id: UUID
    session_token: str
    status: str
    created_at: datetime
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    last_activity: datetime
    public_url: Optional[str]
    estimated_cost_cents: int
    metadata: Dict[str, Any]

    class Config:
        from_attributes = True


class EndSessionRequest(BaseModel):
    """Request to end a session"""
    reason: Optional[str] = Field(None, description="Reason for ending session")


class SessionListResponse(BaseModel):
    """List of sessions"""
    sessions: List[SessionResponse]
    total: int
    page: int
    limit: int


# ============ MCP Protocol ============

class MCPRequest(BaseModel):
    """Generic MCP protocol request"""
    type: str = Field(..., description="Request type: initialize, tools/call, resources/list, prompts/list")
    name: Optional[str] = Field(None, description="Tool/resource/prompt name")
    arguments: Optional[Dict[str, Any]] = Field(None, description="Tool arguments")

    class Config:
        extra = "allow"  # Allow additional fields


class MCPResponse(BaseModel):
    """Generic MCP protocol response"""
    type: str
    status: str  # success, error
    content: List[Dict[str, Any]]
    error: Optional[str] = None

    class Config:
        extra = "allow"


class MCPInitializeRequest(BaseModel):
    """MCP Initialize request"""
    type: str = "initialize"
    clientInfo: Dict[str, Any]
    capabilities: Dict[str, Any]


class MCPInitializeResponse(BaseModel):
    """MCP Initialize response"""
    type: str = "initialize"
    serverInfo: Dict[str, Any]
    capabilities: Dict[str, Any]
    status: str = "success"


class ToolCallRequest(BaseModel):
    """Request to call an MCP tool"""
    tool_name: str = Field(..., description="Name of the tool to call")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Tool arguments")


class ToolCallResponse(BaseModel):
    """Response from tool call"""
    success: bool
    content: List[Dict[str, Any]]
    error: Optional[str] = None


# ============ Setup & Integration ============

class SetupInstructionsResponse(BaseModel):
    """Setup instructions for integrating with AI tools"""
    server_id: UUID
    session_id: UUID
    api_key: str
    public_url: str
    instructions: Dict[str, Any]  # Platform-specific instructions


class IntegrationConfig(BaseModel):
    """Configuration for integrating with AI tools"""
    platform: str  # claude-code, copilot-studio, windsurf, nimbalyst
    endpoint_url: str
    api_key: str
    mcp_config: Dict[str, Any]


class PlatformSetupInstructions(BaseModel):
    """Setup instructions for a specific platform"""
    platform: str
    steps: List[str]
    config_json: Dict[str, Any]
    example_command: Optional[str] = None


# ============ Usage & Billing ============

class ResourceUsageResponse(BaseModel):
    """Resource usage for a session"""
    session_id: UUID
    container_memory_mb: Optional[int]
    container_cpu_millicores: Optional[int]
    uptime_seconds: Optional[int]
    estimated_cost_cents: int
    timestamp: datetime

    class Config:
        from_attributes = True


class SessionUsageResponse(BaseModel):
    """Usage metrics for a session"""
    session_id: UUID
    server_id: UUID
    repo_url: str
    duration_minutes: int
    request_count: int
    estimated_cost_cents: int
    created_at: datetime
    ended_at: Optional[datetime]


class CostBreakdownResponse(BaseModel):
    """Cost breakdown for user"""
    total_cost_cents: int
    this_month_cents: int
    this_week_cents: int
    by_server: Dict[str, int]  # server_id -> cost in cents
    by_platform: Dict[str, int]  # platform -> cost in cents


# ============ Error Responses ============

class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None
    request_id: Optional[str] = None

    class Config:
        extra = "allow"


class ValidationErrorResponse(BaseModel):
    """Validation error response"""
    error: str = "Validation Error"
    details: List[Dict[str, Any]]


# ============ Health & Admin ============

class HealthResponse(BaseModel):
    """System health check response"""
    status: str  # healthy, degraded, unhealthy
    version: str
    database: str  # connected, disconnected
    redis: str  # connected, disconnected
    uptime_seconds: int
    timestamp: datetime


class MetricsResponse(BaseModel):
    """System metrics for monitoring"""
    sessions_active: int
    sessions_total: int
    containers_running: int
    api_requests_per_minute: float
    average_response_time_ms: float
    error_rate_percent: float
    cpu_utilization_percent: float
    memory_utilization_percent: float
    cost_today_cents: int
