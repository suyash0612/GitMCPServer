"""
SQLAlchemy database models
"""

import uuid
from datetime import datetime, timedelta
from sqlalchemy import Column, String, DateTime, Integer, Text, ForeignKey, Enum, JSONB, Boolean, Index, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship
from enum import Enum as PyEnum


Base = declarative_base()


class APIKey(Base):
    """API Keys for user authentication"""
    __tablename__ = "api_keys"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    key_hash = Column(String(255), unique=True, nullable=False, index=True)
    key_preview = Column(String(20), nullable=False)  # First 20 chars for display
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    last_used = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    status = Column(String(20), default="active", index=True)  # active, revoked, expired

    # Relationships
    servers = relationship("Server", back_populates="api_key")


class Server(Base):
    """Server configurations for GitHub repositories"""
    __tablename__ = "servers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    api_key_id = Column(UUID(as_uuid=True), ForeignKey("api_keys.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    repo_url = Column(String(500), nullable=False, index=True)
    repo_name = Column(String(255), nullable=True)
    repo_owner = Column(String(255), nullable=True)
    status = Column(String(50), default="created", index=True)  # created, active, error, archived
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    metadata = Column(JSONB, default={})  # Repo metadata cache

    # Relationships
    api_key = relationship("APIKey", back_populates="servers")
    sessions = relationship("Session", back_populates="server", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_user_repo_url", "user_id", "repo_url", unique=True),
    )


class SessionStatus(str, PyEnum):
    """Session status enumeration"""
    CREATED = "created"
    RUNNING = "running"
    IDLE = "idle"
    TERMINATING = "terminating"
    TERMINATED = "terminated"
    ERROR = "error"


class Session(Base):
    """User sessions with active MCP servers"""
    __tablename__ = "sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    server_id = Column(UUID(as_uuid=True), ForeignKey("servers.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    session_token = Column(String(255), unique=True, nullable=False, index=True)
    container_id = Column(String(255), nullable=True, index=True)  # Docker/K8s container ID
    status = Column(String(50), default="created", index=True)  # See SessionStatus enum
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    last_activity = Column(DateTime, default=datetime.utcnow, index=True)
    inactivity_timeout_seconds = Column(Integer, default=1800)  # 30 min
    max_duration_seconds = Column(Integer, default=28800)  # 8 hours
    public_url = Column(String(500), nullable=True)  # ngrok or service endpoint
    termination_reason = Column(String(100), nullable=True)  # session_ended, inactivity_timeout, max_duration, error
    estimated_cost_cents = Column(Integer, default=0)
    metadata = Column(JSONB, default={})

    # Relationships
    server = relationship("Server", back_populates="sessions")
    logs = relationship("RequestLog", back_populates="session", cascade="all, delete-orphan")
    deployments = relationship("Deployment", back_populates="session", cascade="all, delete-orphan")
    usage = relationship("ResourceUsage", back_populates="session", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_user_status", "user_id", "status"),
        Index("idx_server_status", "server_id", "status"),
    )


class RequestLog(Base):
    """Log of all API requests and MCP tool calls"""
    __tablename__ = "request_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    request_type = Column(String(100), nullable=False)  # initialize, tools/call, resources/list, etc
    request_body = Column(JSONB, nullable=True)
    response_status = Column(Integer, nullable=True)  # HTTP status or MCP status
    response_time_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    session = relationship("Session", back_populates="logs")

    __table_args__ = (
        Index("idx_session_timestamp", "session_id", "timestamp"),
        Index("idx_user_timestamp", "user_id", "timestamp"),
    )


class Deployment(Base):
    """Track where server instances are deployed"""
    __tablename__ = "deployments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False, index=True)
    deployment_type = Column(String(50), nullable=False)  # docker, aks, container-instance, ngrok
    deployment_id = Column(String(255), nullable=False)  # External ID (pod name, container ID, ngrok URL)
    region = Column(String(100), nullable=True)  # Azure region
    status = Column(String(50), default="starting")  # starting, running, stopping, stopped
    public_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    terminated_at = Column(DateTime, nullable=True)

    # Relationships
    session = relationship("Session", back_populates="deployments")

    __table_args__ = (
        Index("idx_deployment_status", "deployment_type", "status"),
    )


class ResourceUsage(Base):
    """Track resource usage for cost calculation"""
    __tablename__ = "resource_usage"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False, index=True)
    container_memory_mb = Column(Integer, nullable=True)
    container_cpu_millicores = Column(Integer, nullable=True)
    uptime_seconds = Column(Integer, nullable=True)
    estimated_cost_cents = Column(Numeric(10, 2), default=0)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    session = relationship("Session", back_populates="usage")

    __table_args__ = (
        Index("idx_session_usage_timestamp", "session_id", "timestamp"),
    )


class AuditLog(Base):
    """Audit trail for all administrative actions"""
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    action = Column(String(100), nullable=False)  # api_key_created, server_created, session_terminated, etc
    resource_type = Column(String(50), nullable=False)  # api_key, server, session, etc
    resource_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    details = Column(JSONB, default={})
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (
        Index("idx_user_action_timestamp", "user_id", "action", "timestamp"),
        Index("idx_resource_audit", "resource_type", "resource_id"),
    )
