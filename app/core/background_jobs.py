"""
Background jobs for session cleanup, monitoring, and maintenance
"""

import asyncio
import logging
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import redis

from core.config import settings
from core.session_manager import SessionManager
from core.container_manager import ContainerManager
from db.models import Session, SessionStatus

logger = logging.getLogger(__name__)


class BackgroundJobs:
    """Manages all background cleanup jobs"""

    def __init__(self):
        # Create database engine for background jobs
        self.engine = create_engine(settings.database_url)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.redis_client = redis.from_url(settings.redis_url)
        self.container_manager = ContainerManager()
        self.tasks = []

    async def start(self):
        """Start all background jobs"""
        logger.info("Starting background jobs...")

        # Job 1: Check for inactive sessions (every 5 minutes)
        inactivity_task = asyncio.create_task(
            self._run_inactivity_cleanup_loop()
        )
        self.tasks.append(inactivity_task)
        logger.info("Inactivity cleanup job started (interval: 5 min)")

        # Job 2: Check for max duration exceeded (every 30 minutes)
        max_duration_task = asyncio.create_task(
            self._run_max_duration_cleanup_loop()
        )
        self.tasks.append(max_duration_task)
        logger.info("Max duration cleanup job started (interval: 30 min)")

        # Job 3: Cleanup orphaned containers (every hour)
        orphaned_task = asyncio.create_task(
            self._run_orphaned_container_cleanup_loop()
        )
        self.tasks.append(orphaned_task)
        logger.info("Orphaned container cleanup job started (interval: 1 hour)")

        # Job 4: Archive stale sessions (every 24 hours)
        archive_task = asyncio.create_task(
            self._run_archive_stale_sessions_loop()
        )
        self.tasks.append(archive_task)
        logger.info("Stale session archive job started (interval: 24 hours)")

        logger.info(f"All {len(self.tasks)} background jobs started")

    async def stop(self):
        """Stop all background jobs"""
        logger.info("Stopping background jobs...")
        for task in self.tasks:
            task.cancel()

        # Wait for all tasks to complete
        await asyncio.gather(*self.tasks, return_exceptions=True)
        logger.info("All background jobs stopped")

    async def _run_inactivity_cleanup_loop(self):
        """
        Check for inactive sessions and cleanup
        Runs every 5 minutes
        """
        interval = settings.inactivity_cleanup_interval_seconds

        while True:
            try:
                await asyncio.sleep(interval)
                await self._cleanup_inactive_sessions()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in inactivity cleanup loop: {e}", exc_info=True)

    async def _cleanup_inactive_sessions(self):
        """Find and cleanup inactive sessions"""
        db = self.SessionLocal()
        try:
            inactivity_threshold = timedelta(seconds=settings.session_ttl_seconds)

            # Find idle sessions
            idle_sessions = db.query(Session).filter(
                Session.status == SessionStatus.RUNNING,
                Session.last_activity < datetime.utcnow() - inactivity_threshold
            ).all()

            if idle_sessions:
                logger.warning(f"Found {len(idle_sessions)} inactive sessions, cleaning up...")

                for session in idle_sessions:
                    try:
                        session_manager = SessionManager(db, self.redis_client)
                        await session_manager.cleanup_session(session, reason="inactivity_timeout")
                    except Exception as e:
                        logger.error(f"Failed to cleanup session {session.id}: {e}")

        finally:
            db.close()

    async def _run_max_duration_cleanup_loop(self):
        """
        Check for sessions that exceeded max duration and cleanup
        Runs every 30 minutes
        """
        interval = settings.max_duration_cleanup_interval_seconds

        while True:
            try:
                await asyncio.sleep(interval)
                await self._cleanup_max_duration_sessions()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in max duration cleanup loop: {e}", exc_info=True)

    async def _cleanup_max_duration_sessions(self):
        """Find and cleanup sessions that exceeded max duration"""
        db = self.SessionLocal()
        try:
            # Find sessions that exceeded max duration
            expired_sessions = db.query(Session).filter(
                Session.status == SessionStatus.RUNNING,
                Session.created_at < datetime.utcnow() - timedelta(
                    seconds=settings.max_session_duration_seconds
                )
            ).all()

            if expired_sessions:
                logger.warning(f"Found {len(expired_sessions)} expired sessions, cleaning up...")

                for session in expired_sessions:
                    try:
                        session_manager = SessionManager(db, self.redis_client)
                        await session_manager.cleanup_session(session, reason="max_duration")
                    except Exception as e:
                        logger.error(f"Failed to cleanup session {session.id}: {e}")

        finally:
            db.close()

    async def _run_orphaned_container_cleanup_loop(self):
        """
        Check for orphaned containers and cleanup
        Runs every hour
        """
        interval = 3600  # 1 hour

        while True:
            try:
                await asyncio.sleep(interval)
                await self._cleanup_orphaned_containers()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in orphaned container cleanup loop: {e}", exc_info=True)

    async def _cleanup_orphaned_containers(self):
        """Find and cleanup containers without active sessions"""
        db = self.SessionLocal()
        try:
            # Get all running sessions with containers
            running_sessions = db.query(Session.container_id).filter(
                Session.status == SessionStatus.RUNNING,
                Session.container_id.isnot(None)
            ).all()

            running_container_ids = {s[0] for s in running_sessions}

            logger.debug(f"Found {len(running_container_ids)} active containers")

            # Check for orphaned containers (this requires Docker integration)
            await self.container_manager.cleanup_orphaned_containers()

        finally:
            db.close()

    async def _run_archive_stale_sessions_loop(self):
        """
        Archive sessions older than retention period
        Runs every 24 hours
        """
        interval = 86400  # 24 hours

        while True:
            try:
                await asyncio.sleep(interval)
                await self._archive_stale_sessions()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in stale session archive loop: {e}", exc_info=True)

    async def _archive_stale_sessions(self):
        """Archive old terminated sessions"""
        db = self.SessionLocal()
        try:
            cutoff_date = datetime.utcnow() - timedelta(
                days=settings.stale_session_retention_days
            )

            # Find old terminated sessions
            stale_sessions = db.query(Session).filter(
                Session.status == SessionStatus.TERMINATED,
                Session.ended_at < cutoff_date
            ).count()

            if stale_sessions:
                logger.info(f"Archiving {stale_sessions} stale sessions")

                # TODO: Archive to cold storage (Azure Blob Storage)
                # For now, just log that we found them

        finally:
            db.close()


# Global background jobs instance
background_jobs: BackgroundJobs = None


def get_background_jobs() -> BackgroundJobs:
    """Get or create background jobs instance"""
    global background_jobs
    if background_jobs is None:
        background_jobs = BackgroundJobs()
    return background_jobs
