"""
Session lifecycle management with auto-cleanup
"""

import asyncio
import logging
import secrets
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from uuid import UUID
import redis
from sqlalchemy.orm import Session

from core.config import settings
from db.models import Session as SessionModel, SessionStatus
from core.container_manager import ContainerManager

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages session lifecycle, including auto-cleanup on expiry"""

    def __init__(self, db: Session, redis_client: redis.Redis):
        self.db = db
        self.redis = redis_client
        self.container_manager = ContainerManager()
        self.cleanup_tasks: Dict[UUID, asyncio.Task] = {}

    async def create_session(
        self,
        server_id: UUID,
        user_id: UUID
    ) -> SessionModel:
        """Create a new session and schedule cleanup"""
        # Generate secure session token
        session_token = secrets.token_urlsafe(32)

        # Create session in database
        session = SessionModel(
            server_id=server_id,
            user_id=user_id,
            session_token=session_token,
            status=SessionStatus.CREATED,
            inactivity_timeout_seconds=settings.session_ttl_seconds,
            max_duration_seconds=settings.max_session_duration_seconds,
        )

        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)

        # Store session in Redis for fast lookups
        self._store_session_in_redis(session)

        # Schedule cleanup tasks
        await self._schedule_cleanup_tasks(session)

        logger.info(f"Session created: {session.id}")
        return session

    async def start_session(self, session: SessionModel, container_id: str, public_url: str) -> SessionModel:
        """Mark session as running after container is started"""
        session.status = SessionStatus.RUNNING
        session.started_at = datetime.utcnow()
        session.container_id = container_id
        session.public_url = public_url
        session.last_activity = datetime.utcnow()

        self.db.commit()
        self.db.refresh(session)

        # Update Redis
        self._store_session_in_redis(session)

        logger.info(f"Session started: {session.id} -> {container_id}")
        return session

    async def update_activity(self, session_id: UUID) -> Optional[SessionModel]:
        """Update last activity timestamp and reset inactivity timer"""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not session:
            return None

        session.last_activity = datetime.utcnow()
        self.db.commit()

        # Reset Redis TTL
        self.redis.expire(f"session:{session_id}", settings.session_ttl_seconds)

        return session

    async def end_session(self, session_id: UUID, reason: str = "manual") -> SessionModel:
        """End session and cleanup resources"""
        session = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not session:
            raise ValueError(f"Session not found: {session_id}")

        logger.info(f"Ending session {session_id}: {reason}")

        # Execute cleanup
        await self._cleanup_session(session, reason)

        return session

    async def _cleanup_session(self, session: SessionModel, reason: str = "unknown"):
        """
        Gracefully terminate session and cleanup all resources

        Reasons:
        - session_ended: User explicitly ended session
        - inactivity_timeout: 30 min no activity
        - max_duration: 8 hour max session reached
        - error: Container crashed
        """
        try:
            # 1. Kill container
            if session.container_id:
                try:
                    await self.container_manager.stop_container(session.container_id)
                    logger.info(f"Container stopped: {session.container_id}")
                except Exception as e:
                    logger.error(f"Failed to stop container: {e}")

            # 2. Close ngrok tunnel
            if session.public_url and session.public_url.endswith(".ngrok.io"):
                try:
                    await self._disconnect_ngrok(session.public_url)
                    logger.info(f"ngrok tunnel closed: {session.public_url}")
                except Exception as e:
                    logger.error(f"Failed to close ngrok tunnel: {e}")

            # 3. Calculate resource usage and costs
            usage = await self._calculate_usage(session)
            session.estimated_cost_cents = usage["estimated_cost_cents"]

            # 4. Update database
            session.status = SessionStatus.TERMINATED
            session.ended_at = datetime.utcnow()
            session.termination_reason = reason

            self.db.commit()
            self.db.refresh(session)

            # 5. Remove from Redis
            self.redis.delete(f"session:{session.id}")

            # 6. Cancel any pending cleanup tasks
            if session.id in self.cleanup_tasks:
                self.cleanup_tasks[session.id].cancel()
                del self.cleanup_tasks[session.id]

            logger.info(
                f"Session cleaned up: {session.id} | "
                f"Duration: {(session.ended_at - session.started_at).total_seconds() if session.started_at else 0}s | "
                f"Cost: ${session.estimated_cost_cents / 100:.2f} | "
                f"Reason: {reason}"
            )

        except Exception as e:
            logger.error(f"Error during session cleanup: {e}", exc_info=True)
            session.status = SessionStatus.ERROR
            session.ended_at = datetime.utcnow()
            session.termination_reason = f"cleanup_error: {str(e)}"
            self.db.commit()

    def _store_session_in_redis(self, session: SessionModel):
        """Store session info in Redis for fast access and TTL tracking"""
        session_data = {
            "id": str(session.id),
            "server_id": str(session.server_id),
            "user_id": str(session.user_id),
            "status": session.status,
            "container_id": session.container_id,
            "created_at": session.created_at.isoformat(),
            "last_activity": session.last_activity.isoformat(),
        }

        self.redis.setex(
            f"session:{session.id}",
            settings.session_ttl_seconds,
            str(session_data)
        )

    async def _schedule_cleanup_tasks(self, session: SessionModel):
        """Schedule automatic cleanup tasks for inactivity and max duration"""
        # Task 1: Inactivity timeout (30 min default)
        inactivity_task = asyncio.create_task(
            self._cleanup_after_inactivity(session.id, settings.session_ttl_seconds)
        )
        self.cleanup_tasks[session.id] = inactivity_task

        # Task 2: Max duration (8 hours default)
        # This is handled by background job, not here

    async def _cleanup_after_inactivity(self, session_id: UUID, timeout_seconds: int):
        """Wait for inactivity timeout, then cleanup"""
        try:
            await asyncio.sleep(timeout_seconds)

            # Check if session still exists and is inactive
            session = self.db.query(SessionModel).filter(
                SessionModel.id == session_id,
                SessionModel.status == SessionStatus.RUNNING
            ).first()

            if session and (datetime.utcnow() - session.last_activity).total_seconds() >= timeout_seconds:
                await self._cleanup_session(session, "inactivity_timeout")

        except asyncio.CancelledError:
            pass  # Task was cancelled (session ended manually)
        except Exception as e:
            logger.error(f"Error in inactivity cleanup task: {e}", exc_info=True)

    async def _calculate_usage(self, session: SessionModel) -> Dict[str, Any]:
        """Calculate resource usage and estimated cost"""
        if not session.started_at:
            return {"uptime_seconds": 0, "estimated_cost_cents": 0}

        uptime_seconds = (session.ended_at - session.started_at).total_seconds() if session.ended_at else 0

        # Cost calculation: $0.00001389 per CPU-second + $0.00000278 per MB-second
        cpu_cost = (settings.container_cpu_millicores / 1000) * uptime_seconds * 0.00001389
        memory_cost = settings.container_memory_mb * uptime_seconds * 0.00000278

        total_cost = (cpu_cost + memory_cost) * 100  # Convert to cents

        return {
            "uptime_seconds": int(uptime_seconds),
            "estimated_cost_cents": int(total_cost),
            "cpu_cost_usd": cpu_cost,
            "memory_cost_usd": memory_cost,
        }

    async def _disconnect_ngrok(self, public_url: str):
        """Disconnect ngrok tunnel"""
        # TODO: Implement ngrok disconnect
        # This requires ngrok API interaction
        pass

    async def cleanup_stale_sessions(self):
        """Background job to cleanup sessions that exceeded max duration"""
        max_session_age = timedelta(seconds=settings.max_session_duration_seconds)

        stale_sessions = self.db.query(SessionModel).filter(
            SessionModel.status == SessionStatus.RUNNING,
            SessionModel.created_at < datetime.utcnow() - max_session_age
        ).all()

        for session in stale_sessions:
            logger.warning(f"Session exceeded max duration: {session.id}")
            await self._cleanup_session(session, "max_duration")

    async def check_inactivity(self):
        """Background job to check for inactive sessions"""
        inactivity_threshold = timedelta(seconds=settings.session_ttl_seconds)

        idle_sessions = self.db.query(SessionModel).filter(
            SessionModel.status == SessionStatus.RUNNING,
            SessionModel.last_activity < datetime.utcnow() - inactivity_threshold
        ).all()

        for session in idle_sessions:
            logger.warning(f"Session idle for too long: {session.id}")
            await self._cleanup_session(session, "inactivity_timeout")
