"""ChimiaDAO FastAPI Backend Service - Main Application."""

from contextlib import asynccontextmanager
import logging
import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import uuid

from app.config import settings
from app.database import init_db
from app.routers import health
from app.middleware.rate_limiting import RateLimitMiddleware, SecurityMiddleware

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.dev.ConsoleRenderer()
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting ChimiaDAO FastAPI Backend Service", version=settings.app_version)

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # MCP server doesn't need complex metrics
    logger.info("MCP FastAPI backend initialized")

    logger.info("Service startup complete")

    yield

    # Shutdown
    logger.info("Shutting down ChimiaDAO FastAPI Backend Service")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="ChimiaDAO on-chain verifiable chemistry platform backend service. "
                "Orchestrates molecular validation, blockchain verification, and IPFS storage "
                "for transparent, reproducible chemical synthesis validation.",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=settings.allowed_credentials,
    allow_methods=settings.allowed_methods,
    allow_headers=settings.allowed_headers,
)

# Add trusted host middleware for production
if settings.environment == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["chimiadao.org", "*.chimiadao.org"]
    )

# Add security middleware
app.add_middleware(SecurityMiddleware)

# Add rate limiting middleware
app.add_middleware(RateLimitMiddleware)


@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    """Add correlation ID to all requests for tracing."""
    correlation_id = str(uuid.uuid4())
    request.state.correlation_id = correlation_id

    # Add to structured logging context
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        correlation_id=correlation_id,
        method=request.method,
        url=str(request.url),
    )

    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id

    return response


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    """Handle internal server errors with proper logging."""
    correlation_id = getattr(request.state, 'correlation_id', 'unknown')

    logger.error(
        "Internal server error",
        correlation_id=correlation_id,
        error=str(exc),
        exc_info=True
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "correlation_id": correlation_id,
            "message": "An unexpected error occurred. Please contact support if this persists."
        }
    )


# Include routers
app.include_router(health.router, prefix="/health", tags=["health"])

# Phase 2: Chemical validation routers
from app.routers import molecules, reactions, background_tasks, auth, users
app.include_router(molecules.router, prefix="/molecules", tags=["molecules"])
app.include_router(reactions.router, prefix="/reactions", tags=["reactions"])
app.include_router(background_tasks.router, prefix="/tasks", tags=["background-tasks"])

# Phase 4: Authentication and user management routers
app.include_router(auth.router, prefix="/auth", tags=["authentication"])
app.include_router(users.router, prefix="/users", tags=["users"])

# Root endpoint
@app.get("/", tags=["root"])
async def root():
    """Root endpoint with service information."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "status": "operational",
        "docs": "/docs" if settings.debug else "disabled",
    }


def main():
    """Run the application."""
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload and settings.debug,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()