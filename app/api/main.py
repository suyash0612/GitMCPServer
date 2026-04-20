"""
FastAPI main application
"""

import logging
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from core.config import settings
from core.database import init_db, close_db
from api.schemas import HealthResponse, ErrorResponse
from api.routes import servers, sessions

# Configure logging
logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown"""
    logger.info("Starting GitHub MCP Server Platform...")

    # Startup
    try:
        await init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

    # Start background cleanup jobs
    try:
        from core.background_jobs import get_background_jobs
        bg_jobs = get_background_jobs()
        await bg_jobs.start()
        logger.info("Background jobs started")
    except Exception as e:
        logger.error(f"Failed to start background jobs: {e}")
        # Don't fail startup if background jobs fail, just log it

    yield

    # Shutdown
    logger.info("Shutting down...")

    # Stop background jobs
    try:
        from core.background_jobs import background_jobs
        if background_jobs:
            await background_jobs.stop()
            logger.info("Background jobs stopped")
    except Exception as e:
        logger.error(f"Error stopping background jobs: {e}")

    await close_db()


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Enterprise-grade platform for deploying GitHub MCP servers with automatic session-based cleanup",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Restrict to specific origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include routers
app.include_router(servers.router)
app.include_router(sessions.router)

# Import auth and mcp routes
from api.routes import auth, mcp
app.include_router(auth.router)
app.include_router(mcp.router)


# Health check endpoint
@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check():
    """System health check"""
    # TODO: Check database, Redis connectivity

    from datetime import datetime
    import time

    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        database="connected",
        redis="connected",
        uptime_seconds=0,  # TODO: Calculate actual uptime
        timestamp=datetime.utcnow()
    )


# API documentation endpoint
@app.get("/", tags=["root"])
async def root():
    """API root endpoint"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": "Enterprise-grade GitHub MCP Server Platform",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
        "endpoints": {
            "servers": "/api/v1/servers",
            "sessions": "/api/v1/sessions",
        }
    }


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.detail,
            code="HTTP_ERROR",
            request_id=request.headers.get("X-Request-ID")
        ).model_dump()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal server error",
            code="INTERNAL_ERROR",
            request_id=request.headers.get("X-Request-ID")
        ).model_dump()
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
