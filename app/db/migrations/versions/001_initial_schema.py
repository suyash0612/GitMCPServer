"""Initial database schema

Revision ID: 001_initial_schema
Revises:
Create Date: 2024-04-18

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create api_keys table
    op.create_table(
        'api_keys',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('key_hash', sa.String(255), nullable=False, unique=True),
        sa.Column('key_preview', sa.String(20), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('last_used', sa.DateTime(), nullable=True),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('status', sa.String(20), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('key_hash')
    )
    op.create_index('ix_api_keys_user_id', 'api_keys', ['user_id'], unique=False)
    op.create_index('ix_api_keys_key_hash', 'api_keys', ['key_hash'], unique=False)
    op.create_index('ix_api_keys_created_at', 'api_keys', ['created_at'], unique=False)

    # Create servers table
    op.create_table(
        'servers',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('api_key_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('repo_url', sa.String(500), nullable=False),
        sa.Column('repo_name', sa.String(255), nullable=True),
        sa.Column('repo_owner', sa.String(255), nullable=True),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['api_key_id'], ['api_keys.id'], ),
    )
    op.create_index('ix_servers_api_key_id', 'servers', ['api_key_id'], unique=False)
    op.create_index('ix_servers_user_id', 'servers', ['user_id'], unique=False)
    op.create_index('ix_servers_repo_url', 'servers', ['repo_url'], unique=False)
    op.create_index('ix_servers_status', 'servers', ['status'], unique=False)
    op.create_index('ix_servers_created_at', 'servers', ['created_at'], unique=False)
    op.create_index('idx_user_repo_url', 'servers', ['user_id', 'repo_url'], unique=True)

    # Create sessions table
    op.create_table(
        'sessions',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('server_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('session_token', sa.String(255), nullable=False, unique=True),
        sa.Column('container_id', sa.String(255), nullable=True),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('ended_at', sa.DateTime(), nullable=True),
        sa.Column('last_activity', sa.DateTime(), nullable=False),
        sa.Column('inactivity_timeout_seconds', sa.Integer(), nullable=False),
        sa.Column('max_duration_seconds', sa.Integer(), nullable=False),
        sa.Column('public_url', sa.String(500), nullable=True),
        sa.Column('termination_reason', sa.String(100), nullable=True),
        sa.Column('estimated_cost_cents', sa.Integer(), nullable=False),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['server_id'], ['servers.id'], ),
    )
    op.create_index('ix_sessions_server_id', 'sessions', ['server_id'], unique=False)
    op.create_index('ix_sessions_user_id', 'sessions', ['user_id'], unique=False)
    op.create_index('ix_sessions_session_token', 'sessions', ['session_token'], unique=False)
    op.create_index('ix_sessions_container_id', 'sessions', ['container_id'], unique=False)
    op.create_index('ix_sessions_status', 'sessions', ['status'], unique=False)
    op.create_index('ix_sessions_created_at', 'sessions', ['created_at'], unique=False)
    op.create_index('ix_sessions_last_activity', 'sessions', ['last_activity'], unique=False)
    op.create_index('idx_user_status', 'sessions', ['user_id', 'status'], unique=False)
    op.create_index('idx_server_status', 'sessions', ['server_id', 'status'], unique=False)

    # Create request_logs table
    op.create_table(
        'request_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('request_type', sa.String(100), nullable=False),
        sa.Column('request_body', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('response_status', sa.Integer(), nullable=True),
        sa.Column('response_time_ms', sa.Integer(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['session_id'], ['sessions.id'], ),
    )
    op.create_index('ix_request_logs_session_id', 'request_logs', ['session_id'], unique=False)
    op.create_index('ix_request_logs_user_id', 'request_logs', ['user_id'], unique=False)
    op.create_index('ix_request_logs_timestamp', 'request_logs', ['timestamp'], unique=False)
    op.create_index('idx_session_timestamp', 'request_logs', ['session_id', 'timestamp'], unique=False)
    op.create_index('idx_user_timestamp', 'request_logs', ['user_id', 'timestamp'], unique=False)

    # Create deployments table
    op.create_table(
        'deployments',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('deployment_type', sa.String(50), nullable=False),
        sa.Column('deployment_id', sa.String(255), nullable=False),
        sa.Column('region', sa.String(100), nullable=True),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('public_url', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('terminated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['session_id'], ['sessions.id'], ),
    )
    op.create_index('ix_deployments_session_id', 'deployments', ['session_id'], unique=False)
    op.create_index('ix_deployments_created_at', 'deployments', ['created_at'], unique=False)
    op.create_index('idx_deployment_status', 'deployments', ['deployment_type', 'status'], unique=False)

    # Create resource_usage table
    op.create_table(
        'resource_usage',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('container_memory_mb', sa.Integer(), nullable=True),
        sa.Column('container_cpu_millicores', sa.Integer(), nullable=True),
        sa.Column('uptime_seconds', sa.Integer(), nullable=True),
        sa.Column('estimated_cost_cents', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['session_id'], ['sessions.id'], ),
    )
    op.create_index('ix_resource_usage_session_id', 'resource_usage', ['session_id'], unique=False)
    op.create_index('ix_resource_usage_timestamp', 'resource_usage', ['timestamp'], unique=False)
    op.create_index('idx_session_usage_timestamp', 'resource_usage', ['session_id', 'timestamp'], unique=False)

    # Create audit_logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('action', sa.String(100), nullable=False),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('details', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_audit_logs_user_id', 'audit_logs', ['user_id'], unique=False)
    op.create_index('ix_audit_logs_timestamp', 'audit_logs', ['timestamp'], unique=False)
    op.create_index('idx_user_action_timestamp', 'audit_logs', ['user_id', 'action', 'timestamp'], unique=False)
    op.create_index('idx_resource_audit', 'audit_logs', ['resource_type', 'resource_id'], unique=False)


def downgrade() -> None:
    op.drop_table('audit_logs')
    op.drop_table('resource_usage')
    op.drop_table('deployments')
    op.drop_table('request_logs')
    op.drop_table('sessions')
    op.drop_table('servers')
    op.drop_table('api_keys')
