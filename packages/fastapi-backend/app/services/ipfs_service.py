"""IPFS integration service for decentralized storage."""

import json
import ipfshttpclient
import structlog
from typing import Dict, Any, Optional, List
import hashlib
from datetime import datetime
import asyncio
from concurrent.futures import ThreadPoolExecutor

from app.config import settings

logger = structlog.get_logger()


class IPFSError(Exception):
    """Custom exception for IPFS operations."""
    def __init__(self, message: str, operation: str, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.operation = operation
        self.details = details or {}
        super().__init__(message)


class IPFSService:
    """Service for IPFS operations with async support."""

    def __init__(self):
        self.api_url = settings.ipfs_api_url
        self.gateway_url = settings.ipfs_gateway_url
        self._client = None
        self._executor = ThreadPoolExecutor(max_workers=4)

    def _get_client(self):
        """Get or create IPFS client."""
        if self._client is None:
            try:
                self._client = ipfshttpclient.connect(self.api_url)
                logger.info("IPFS client connected", api_url=self.api_url)
            except Exception as e:
                logger.error("Failed to connect to IPFS", api_url=self.api_url, error=str(e))
                raise IPFSError(
                    message=f"Failed to connect to IPFS: {str(e)}",
                    operation="connect",
                    details={"api_url": self.api_url}
                )
        return self._client

    async def store_json(
        self,
        data: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> str:
        """
        Store JSON data on IPFS and return the hash.

        Args:
            data: JSON-serializable data to store
            correlation_id: Request correlation ID for logging

        Returns:
            IPFS hash of the stored content
        """
        start_time = datetime.utcnow()

        logger.info(
            "Storing JSON data on IPFS",
            data_size=len(str(data)),
            correlation_id=correlation_id
        )

        try:
            # Serialize data to JSON
            json_data = json.dumps(data, indent=2, sort_keys=True, default=str)
            json_bytes = json_data.encode('utf-8')

            # Store on IPFS (run in thread pool to avoid blocking)
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self._executor,
                self._store_bytes_sync,
                json_bytes
            )

            ipfs_hash = result['Hash']

            # Pin the content to prevent garbage collection
            await self.pin_content(ipfs_hash, correlation_id=correlation_id)

            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.info(
                "JSON data stored on IPFS",
                ipfs_hash=ipfs_hash,
                data_size=len(json_bytes),
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            return ipfs_hash

        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.error(
                "Failed to store JSON data on IPFS",
                error=str(e),
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            raise IPFSError(
                message=f"Failed to store data on IPFS: {str(e)}",
                operation="store_json",
                details={"error": str(e), "data_size": len(str(data))}
            )

    def _store_bytes_sync(self, data: bytes) -> Dict[str, Any]:
        """Synchronous method to store bytes on IPFS."""
        client = self._get_client()
        return client.add_bytes(data)

    async def retrieve_json(
        self,
        ipfs_hash: str,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Retrieve JSON data from IPFS by hash.

        Args:
            ipfs_hash: IPFS hash of the content to retrieve
            correlation_id: Request correlation ID for logging

        Returns:
            Deserialized JSON data
        """
        start_time = datetime.utcnow()

        logger.info(
            "Retrieving JSON data from IPFS",
            ipfs_hash=ipfs_hash,
            correlation_id=correlation_id
        )

        try:
            # Retrieve from IPFS (run in thread pool to avoid blocking)
            loop = asyncio.get_event_loop()
            content_bytes = await loop.run_in_executor(
                self._executor,
                self._retrieve_bytes_sync,
                ipfs_hash
            )

            # Parse JSON
            json_data = json.loads(content_bytes.decode('utf-8'))

            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.info(
                "JSON data retrieved from IPFS",
                ipfs_hash=ipfs_hash,
                data_size=len(content_bytes),
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            return json_data

        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.error(
                "Failed to retrieve JSON data from IPFS",
                ipfs_hash=ipfs_hash,
                error=str(e),
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            raise IPFSError(
                message=f"Failed to retrieve data from IPFS: {str(e)}",
                operation="retrieve_json",
                details={"error": str(e), "ipfs_hash": ipfs_hash}
            )

    def _retrieve_bytes_sync(self, ipfs_hash: str) -> bytes:
        """Synchronous method to retrieve bytes from IPFS."""
        client = self._get_client()
        return client.cat(ipfs_hash)

    async def pin_content(
        self,
        ipfs_hash: str,
        correlation_id: Optional[str] = None
    ) -> bool:
        """
        Pin content to prevent garbage collection.

        Args:
            ipfs_hash: IPFS hash of the content to pin
            correlation_id: Request correlation ID for logging

        Returns:
            True if successful, False otherwise
        """
        logger.info(
            "Pinning content on IPFS",
            ipfs_hash=ipfs_hash,
            correlation_id=correlation_id
        )

        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                self._executor,
                self._pin_content_sync,
                ipfs_hash
            )

            logger.info(
                "Content pinned on IPFS",
                ipfs_hash=ipfs_hash,
                correlation_id=correlation_id
            )

            return True

        except Exception as e:
            logger.error(
                "Failed to pin content on IPFS",
                ipfs_hash=ipfs_hash,
                error=str(e),
                correlation_id=correlation_id
            )

            # Don't raise exception for pinning failures
            return False

    def _pin_content_sync(self, ipfs_hash: str) -> None:
        """Synchronous method to pin content on IPFS."""
        client = self._get_client()
        client.pin.add(ipfs_hash)

    async def unpin_content(
        self,
        ipfs_hash: str,
        correlation_id: Optional[str] = None
    ) -> bool:
        """
        Unpin content to allow garbage collection.

        Args:
            ipfs_hash: IPFS hash of the content to unpin
            correlation_id: Request correlation ID for logging

        Returns:
            True if successful, False otherwise
        """
        logger.info(
            "Unpinning content on IPFS",
            ipfs_hash=ipfs_hash,
            correlation_id=correlation_id
        )

        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                self._executor,
                self._unpin_content_sync,
                ipfs_hash
            )

            logger.info(
                "Content unpinned on IPFS",
                ipfs_hash=ipfs_hash,
                correlation_id=correlation_id
            )

            return True

        except Exception as e:
            logger.error(
                "Failed to unpin content on IPFS",
                ipfs_hash=ipfs_hash,
                error=str(e),
                correlation_id=correlation_id
            )

            return False

    def _unpin_content_sync(self, ipfs_hash: str) -> None:
        """Synchronous method to unpin content on IPFS."""
        client = self._get_client()
        client.pin.rm(ipfs_hash)

    async def verify_content(
        self,
        ipfs_hash: str,
        expected_data: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None
    ) -> bool:
        """
        Verify that content exists and matches expected data.

        Args:
            ipfs_hash: IPFS hash to verify
            expected_data: Optional data to compare against
            correlation_id: Request correlation ID for logging

        Returns:
            True if content is valid, False otherwise
        """
        logger.info(
            "Verifying content on IPFS",
            ipfs_hash=ipfs_hash,
            has_expected_data=bool(expected_data),
            correlation_id=correlation_id
        )

        try:
            # Retrieve content
            retrieved_data = await self.retrieve_json(ipfs_hash, correlation_id=correlation_id)

            # If expected data provided, compare
            if expected_data:
                # Simple comparison - in production might want more sophisticated diff
                if retrieved_data != expected_data:
                    logger.warning(
                        "IPFS content does not match expected data",
                        ipfs_hash=ipfs_hash,
                        correlation_id=correlation_id
                    )
                    return False

            logger.info(
                "IPFS content verified successfully",
                ipfs_hash=ipfs_hash,
                correlation_id=correlation_id
            )

            return True

        except Exception as e:
            logger.error(
                "Failed to verify IPFS content",
                ipfs_hash=ipfs_hash,
                error=str(e),
                correlation_id=correlation_id
            )

            return False

    async def get_content_info(
        self,
        ipfs_hash: str,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get information about IPFS content.

        Args:
            ipfs_hash: IPFS hash to get info for
            correlation_id: Request correlation ID for logging

        Returns:
            Content information including size, links, etc.
        """
        logger.info(
            "Getting IPFS content info",
            ipfs_hash=ipfs_hash,
            correlation_id=correlation_id
        )

        try:
            loop = asyncio.get_event_loop()
            info = await loop.run_in_executor(
                self._executor,
                self._get_content_info_sync,
                ipfs_hash
            )

            logger.info(
                "IPFS content info retrieved",
                ipfs_hash=ipfs_hash,
                size=info.get('CumulativeSize', 0),
                correlation_id=correlation_id
            )

            return info

        except Exception as e:
            logger.error(
                "Failed to get IPFS content info",
                ipfs_hash=ipfs_hash,
                error=str(e),
                correlation_id=correlation_id
            )

            raise IPFSError(
                message=f"Failed to get content info: {str(e)}",
                operation="get_info",
                details={"error": str(e), "ipfs_hash": ipfs_hash}
            )

    def _get_content_info_sync(self, ipfs_hash: str) -> Dict[str, Any]:
        """Synchronous method to get content info from IPFS."""
        client = self._get_client()
        return client.object.stat(ipfs_hash)

    async def list_pinned_content(
        self,
        correlation_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        List all pinned content.

        Args:
            correlation_id: Request correlation ID for logging

        Returns:
            List of pinned content information
        """
        logger.info("Listing pinned IPFS content", correlation_id=correlation_id)

        try:
            loop = asyncio.get_event_loop()
            pins = await loop.run_in_executor(
                self._executor,
                self._list_pinned_content_sync
            )

            logger.info(
                "Pinned IPFS content listed",
                pin_count=len(pins),
                correlation_id=correlation_id
            )

            return pins

        except Exception as e:
            logger.error(
                "Failed to list pinned IPFS content",
                error=str(e),
                correlation_id=correlation_id
            )

            raise IPFSError(
                message=f"Failed to list pinned content: {str(e)}",
                operation="list_pins",
                details={"error": str(e)}
            )

    def _list_pinned_content_sync(self) -> List[Dict[str, Any]]:
        """Synchronous method to list pinned content."""
        client = self._get_client()
        pins = client.pin.ls()
        return [{"hash": pin["Hash"], "type": pin["Type"]} for pin in pins["Keys"].values()]

    def get_gateway_url(self, ipfs_hash: str) -> str:
        """
        Get gateway URL for accessing content via HTTP.

        Args:
            ipfs_hash: IPFS hash of the content

        Returns:
            Gateway URL for the content
        """
        return f"{self.gateway_url}/ipfs/{ipfs_hash}"

    async def close(self):
        """Close the IPFS client and cleanup resources."""
        if self._client:
            try:
                # IPFS client doesn't have an explicit close method
                # Just set to None to allow garbage collection
                self._client = None
                logger.info("IPFS client connection closed")
            except Exception as e:
                logger.error("Error closing IPFS client", error=str(e))

        # Shutdown executor
        self._executor.shutdown(wait=True)