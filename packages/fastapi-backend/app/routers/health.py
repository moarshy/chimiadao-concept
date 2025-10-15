"""Health check endpoints for service monitoring."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import httpx
import structlog
from datetime import datetime
from typing import Dict, Any, Optional

from app.database import get_db
from app.config import settings

logger = structlog.get_logger()
router = APIRouter()


@router.get("/", summary="Basic health check")
async def health_check():
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/detailed", summary="Detailed health check with dependencies")
async def detailed_health_check(db: AsyncSession = Depends(get_db)):
    """Detailed health check including all service dependencies."""
    health_status = {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
        "timestamp": datetime.utcnow().isoformat(),
        "checks": {}
    }

    # Check database connectivity
    try:
        result = await db.execute(text("SELECT 1"))
        health_status["checks"]["database"] = {
            "status": "healthy",
            "message": "Database connection successful"
        }
    except Exception as e:
        logger.error("Database health check failed", error=str(e))
        health_status["checks"]["database"] = {
            "status": "unhealthy",
            "message": f"Database connection failed: {str(e)}"
        }
        health_status["status"] = "unhealthy"

    # Check mol-adt service
    health_status["checks"]["mol_adt"] = await check_service_health(
        settings.mol_adt_service_url,
        "mol-adt service"
    )
    if health_status["checks"]["mol_adt"]["status"] == "unhealthy":
        health_status["status"] = "degraded"

    # Check plutus-validator service
    health_status["checks"]["plutus_validator"] = await check_service_health(
        settings.plutus_validator_service_url,
        "plutus-validator service"
    )
    if health_status["checks"]["plutus_validator"]["status"] == "unhealthy":
        health_status["status"] = "degraded"

    # Check IPFS connectivity
    health_status["checks"]["ipfs"] = await check_ipfs_health()
    if health_status["checks"]["ipfs"]["status"] == "unhealthy":
        health_status["status"] = "degraded"

    # Return appropriate HTTP status
    if health_status["status"] == "unhealthy":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=health_status
        )

    return health_status


async def check_service_health(service_url: str, service_name: str) -> Dict[str, Any]:
    """Check health of a downstream service."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{service_url}/health")
            if response.status_code == 200:
                return {
                    "status": "healthy",
                    "message": f"{service_name} is responsive",
                    "response_time_ms": round(response.elapsed.total_seconds() * 1000, 2)
                }
            else:
                return {
                    "status": "unhealthy",
                    "message": f"{service_name} returned status {response.status_code}"
                }
    except httpx.ConnectError:
        return {
            "status": "unhealthy",
            "message": f"{service_name} is unreachable"
        }
    except httpx.TimeoutException:
        return {
            "status": "unhealthy",
            "message": f"{service_name} request timed out"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "message": f"{service_name} health check failed: {str(e)}"
        }


async def check_ipfs_health() -> Dict[str, Any]:
    """Check IPFS node connectivity."""
    try:
        # Try to connect to IPFS API - use Docker service name
        ipfs_url = settings.ipfs_api_url
        # Convert multiaddr format to HTTP URL if needed
        if ipfs_url.startswith("/ip4/"):
            # Extract host and port from multiaddr format: /ip4/ipfs/tcp/5001
            parts = ipfs_url.split("/")
            host = parts[2] if len(parts) > 2 else "ipfs"
            port = parts[4] if len(parts) > 4 else "5001"
            ipfs_url = f"http://{host}:{port}"

        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(f"{ipfs_url}/api/v0/version")
            if response.status_code == 200:
                version_data = response.json()
                return {
                    "status": "healthy",
                    "message": "IPFS node is responsive",
                    "version": version_data.get("Version", "unknown")
                }
            else:
                return {
                    "status": "unhealthy",
                    "message": f"IPFS API returned status {response.status_code}"
                }
    except Exception as e:
        return {
            "status": "unhealthy",
            "message": f"IPFS connectivity check failed: {str(e)}"
        }


@router.get("/readiness", summary="Readiness probe")
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """Kubernetes readiness probe - service is ready to accept traffic."""
    try:
        # Check if database is accessible
        await db.execute(text("SELECT 1"))
        return {"status": "ready"}
    except Exception as e:
        logger.error("Readiness check failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not ready", "error": str(e)}
        )


@router.get("/liveness", summary="Liveness probe")
async def liveness_check():
    """Kubernetes liveness probe - service is alive."""
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat()
    }