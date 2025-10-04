"""Base HTTP client for ChimiaDAO microservices."""

import httpx
import structlog
from typing import Dict, Any, Optional, Union
from datetime import datetime
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.config import settings

logger = structlog.get_logger()


class ServiceClientError(Exception):
    """Base exception for service client errors."""
    def __init__(self, service_name: str, message: str, status_code: Optional[int] = None):
        self.service_name = service_name
        self.message = message
        self.status_code = status_code
        super().__init__(f"{service_name}: {message}")


class ServiceUnavailableError(ServiceClientError):
    """Service is unavailable or unreachable."""
    pass


class ServiceTimeoutError(ServiceClientError):
    """Service request timed out."""
    pass


class ServiceResponseError(ServiceClientError):
    """Service returned an error response."""
    pass


class BaseServiceClient:
    """Base HTTP client for microservices with retry logic and error handling."""

    def __init__(self, service_url: str, service_name: str, timeout: float = 30.0):
        self.service_url = service_url.rstrip('/')
        self.service_name = service_name
        self.timeout = timeout

        # Create HTTP client with connection pooling
        self.client = httpx.AsyncClient(
            base_url=self.service_url,
            timeout=httpx.Timeout(timeout),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
            headers={
                "User-Agent": f"{settings.app_name}/{settings.app_version}",
                "Content-Type": "application/json",
            }
        )

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.ConnectError, httpx.TimeoutException))
    )
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic and error handling."""

        # Add correlation ID to headers
        headers = {}
        if correlation_id:
            headers["X-Correlation-ID"] = correlation_id

        start_time = datetime.utcnow()

        try:
            logger.info(
                "Making service request",
                service=self.service_name,
                method=method,
                endpoint=endpoint,
                correlation_id=correlation_id
            )

            # Make the request
            response = await self.client.request(
                method=method,
                url=endpoint,
                json=data,
                params=params,
                headers=headers
            )

            # Calculate duration
            duration = (datetime.utcnow() - start_time).total_seconds()

            # Log successful request
            logger.info(
                "Service request completed",
                service=self.service_name,
                method=method,
                endpoint=endpoint,
                status_code=response.status_code,
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            # Check for HTTP errors
            if response.status_code >= 400:
                error_detail = None
                try:
                    error_detail = response.json()
                except:
                    error_detail = response.text

                logger.error(
                    "Service request failed",
                    service=self.service_name,
                    method=method,
                    endpoint=endpoint,
                    status_code=response.status_code,
                    error_detail=error_detail,
                    correlation_id=correlation_id
                )

                raise ServiceResponseError(
                    service_name=self.service_name,
                    message=f"Request failed with status {response.status_code}: {error_detail}",
                    status_code=response.status_code
                )

            # Parse JSON response
            try:
                return response.json()
            except Exception as e:
                logger.error(
                    "Failed to parse service response",
                    service=self.service_name,
                    method=method,
                    endpoint=endpoint,
                    error=str(e),
                    correlation_id=correlation_id
                )
                raise ServiceResponseError(
                    service_name=self.service_name,
                    message=f"Failed to parse JSON response: {str(e)}"
                )

        except httpx.ConnectError as e:
            logger.error(
                "Service connection failed",
                service=self.service_name,
                service_url=self.service_url,
                error=str(e),
                correlation_id=correlation_id
            )
            raise ServiceUnavailableError(
                service_name=self.service_name,
                message=f"Service unreachable at {self.service_url}: {str(e)}"
            )

        except httpx.TimeoutException as e:
            logger.error(
                "Service request timeout",
                service=self.service_name,
                service_url=self.service_url,
                timeout=self.timeout,
                error=str(e),
                correlation_id=correlation_id
            )
            raise ServiceTimeoutError(
                service_name=self.service_name,
                message=f"Request timed out after {self.timeout} seconds"
            )

        except Exception as e:
            logger.error(
                "Unexpected service client error",
                service=self.service_name,
                method=method,
                endpoint=endpoint,
                error=str(e),
                correlation_id=correlation_id
            )
            raise ServiceClientError(
                service_name=self.service_name,
                message=f"Unexpected error: {str(e)}"
            )

    async def get(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Make GET request."""
        return await self._make_request("GET", endpoint, params=params, correlation_id=correlation_id)

    async def post(
        self,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Make POST request."""
        return await self._make_request("POST", endpoint, data=data, correlation_id=correlation_id)

    async def health_check(self, correlation_id: Optional[str] = None) -> Dict[str, Any]:
        """Check service health."""
        return await self.get("/health", correlation_id=correlation_id)