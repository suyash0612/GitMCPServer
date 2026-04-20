"""
Container lifecycle management - spawn, monitor, stop MCP server containers
"""

import asyncio
import logging
import docker
import os
from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime

from core.config import settings

logger = logging.getLogger(__name__)


class ContainerManager:
    """Manages Docker/container lifecycle for MCP servers"""

    def __init__(self):
        self.docker_client = self._get_docker_client()
        self.deployment_type = settings.deployment_type

    def _get_docker_client(self) -> Optional[docker.DockerClient]:
        """Get Docker client if deployment type is 'docker'"""
        if settings.deployment_type == "docker":
            try:
                client = docker.from_env()
                return client
            except Exception as e:
                logger.error(f"Failed to connect to Docker: {e}")
                return None
        return None

    async def spawn_container(
        self,
        server_id: UUID,
        session_id: UUID,
        repo_url: str,
        api_key: str
    ) -> Dict[str, Any]:
        """
        Spawn a new MCP server container

        Returns:
        {
            "container_id": "...",
            "status": "running" | "error",
            "error": Optional error message,
            "endpoint": "http://localhost:XXXX" for docker
        }
        """
        if settings.deployment_type == "docker":
            return await self._spawn_docker_container(server_id, session_id, repo_url, api_key)
        elif settings.deployment_type == "aks":
            return await self._spawn_aks_pod(server_id, session_id, repo_url, api_key)
        elif settings.deployment_type == "container-instance":
            return await self._spawn_container_instance(server_id, session_id, repo_url, api_key)
        else:
            return {
                "status": "error",
                "error": f"Unknown deployment type: {settings.deployment_type}"
            }

    async def _spawn_docker_container(
        self,
        server_id: UUID,
        session_id: UUID,
        repo_url: str,
        api_key: str
    ) -> Dict[str, Any]:
        """Spawn container using Docker"""
        if not self.docker_client:
            return {"status": "error", "error": "Docker not available"}

        try:
            # Container labels for tracking
            labels = {
                "gitmcp": "true",
                "server_id": str(server_id),
                "session_id": str(session_id),
                "created_at": datetime.utcnow().isoformat(),
            }

            # Environment variables for the MCP server
            environment = {
                "SERVER_ID": str(server_id),
                "SESSION_ID": str(session_id),
                "REPO_URL": repo_url,
                "API_KEY": api_key,
            }

            # Run container
            container = self.docker_client.containers.run(
                settings.container_image,
                detach=True,
                labels=labels,
                environment=environment,
                mem_limit=f"{settings.container_memory_mb}m",
                cpus=settings.container_cpu_millicores / 1000,
                ports={"3000/tcp": None},  # Expose with random port
                name=f"gitmcp-{session_id}",
                remove=False,  # Manual cleanup
            )

            logger.info(f"Container spawned: {container.id[:12]} for session {session_id}")

            return {
                "container_id": container.id,
                "status": "running",
                "endpoint": f"http://localhost:3000",  # Will be different per container
            }

        except Exception as e:
            logger.error(f"Failed to spawn Docker container: {e}", exc_info=True)
            return {"status": "error", "error": str(e)}

    async def _spawn_aks_pod(
        self,
        server_id: UUID,
        session_id: UUID,
        repo_url: str,
        api_key: str
    ) -> Dict[str, Any]:
        """Spawn pod in Azure Kubernetes Service"""
        # TODO: Implement AKS deployment
        # Would use kubernetes Python client to create pod
        return {
            "status": "error",
            "error": "AKS deployment not yet implemented"
        }

    async def _spawn_container_instance(
        self,
        server_id: UUID,
        session_id: UUID,
        repo_url: str,
        api_key: str
    ) -> Dict[str, Any]:
        """Spawn container using Azure Container Instances"""
        # TODO: Implement Azure Container Instance deployment
        # Would use azure-mgmt-containerinstance
        return {
            "status": "error",
            "error": "Azure Container Instances deployment not yet implemented"
        }

    async def stop_container(self, container_id: str) -> bool:
        """Stop and remove a container"""
        if not self.docker_client:
            logger.warning("Docker not available, cannot stop container")
            return False

        try:
            container = self.docker_client.containers.get(container_id)
            container.stop(timeout=10)
            container.remove()
            logger.info(f"Container stopped and removed: {container_id[:12]}")
            return True

        except docker.errors.NotFound:
            logger.warning(f"Container not found: {container_id}")
            return True  # Already gone

        except Exception as e:
            logger.error(f"Failed to stop container: {e}", exc_info=True)
            return False

    async def get_container_status(self, container_id: str) -> Optional[str]:
        """Get container status"""
        if not self.docker_client:
            return None

        try:
            container = self.docker_client.containers.get(container_id)
            return container.status  # running, exited, created, paused, etc.
        except:
            return None

    async def cleanup_orphaned_containers(self):
        """Cleanup containers that are not tracked in database"""
        if not self.docker_client:
            return

        try:
            # Get all gitmcp containers
            containers = self.docker_client.containers.list(
                all=True,
                filters={"label": "gitmcp=true"}
            )

            for container in containers:
                session_id = container.labels.get("session_id")
                # TODO: Check if session still exists in DB
                # If not, stop container
                logger.debug(f"Found gitmcp container: {container.id[:12]} (session: {session_id})")

        except Exception as e:
            logger.error(f"Error cleaning up orphaned containers: {e}")
