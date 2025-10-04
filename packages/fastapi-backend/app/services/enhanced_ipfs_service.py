"""Enhanced IPFS integration service with comprehensive content verification."""

import json
import hashlib
import ipfshttpclient
import structlog
from typing import Dict, Any, Optional, List, Union, Tuple
from datetime import datetime, timedelta
import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from enum import Enum
import base64

from app.config import settings

logger = structlog.get_logger()


class ContentType(str, Enum):
    """Types of content stored on IPFS."""
    REACTION_DATA = "reaction_data"
    MOLECULE_DATA = "molecule_data"
    VALIDATION_RESULT = "validation_result"
    USER_DATA = "user_data"
    SYSTEM_METADATA = "system_metadata"


class CompressionType(str, Enum):
    """Types of compression for IPFS content."""
    NONE = "none"
    GZIP = "gzip"
    BROTLI = "brotli"


@dataclass
class ContentMetadata:
    """Metadata for IPFS content."""
    content_type: ContentType
    version: str
    created_at: datetime
    created_by: str
    checksum: str
    compression: CompressionType
    size_bytes: int
    correlation_id: Optional[str] = None
    encryption_key_hint: Optional[str] = None
    retention_policy: Optional[str] = None


@dataclass
class IPFSContentRecord:
    """Complete IPFS content record with metadata."""
    ipfs_hash: str
    content: Dict[str, Any]
    metadata: ContentMetadata
    gateway_url: str
    pinned: bool
    verified: bool
    storage_timestamp: datetime


class IPFSError(Exception):
    """Enhanced IPFS error with detailed information."""
    def __init__(
        self,
        message: str,
        operation: str,
        ipfs_hash: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.operation = operation
        self.ipfs_hash = ipfs_hash
        self.details = details or {}
        super().__init__(message)


class EnhancedIPFSService:
    """Enhanced IPFS service with content verification, compression, and metadata."""

    def __init__(self):
        self.api_url = settings.ipfs_api_url
        self.gateway_url = settings.ipfs_gateway_url
        self._client = None
        self._executor = ThreadPoolExecutor(max_workers=8, thread_name_prefix="ipfs-worker")
        self._content_cache: Dict[str, IPFSContentRecord] = {}

    def _get_client(self):
        """Get or create IPFS client with error handling."""
        if self._client is None:
            try:
                self._client = ipfshttpclient.connect(self.api_url)
                logger.info("Enhanced IPFS client connected", api_url=self.api_url)

                # Test connection
                version_info = self._client.version()
                logger.info("IPFS node info", version=version_info.get("Version"))

            except Exception as e:
                logger.error("Failed to connect to IPFS node", api_url=self.api_url, error=str(e))
                raise IPFSError(
                    message=f"Failed to connect to IPFS: {str(e)}",
                    operation="connect",
                    details={"api_url": self.api_url}
                )
        return self._client

    def _calculate_checksum(self, data: Union[str, bytes]) -> str:
        """Calculate SHA-256 checksum for content verification."""
        if isinstance(data, str):
            data = data.encode('utf-8')
        return hashlib.sha256(data).hexdigest()

    def _compress_content(self, data: str, compression: CompressionType) -> bytes:
        """Compress content based on compression type."""
        data_bytes = data.encode('utf-8')

        if compression == CompressionType.NONE:
            return data_bytes
        elif compression == CompressionType.GZIP:
            import gzip
            return gzip.compress(data_bytes)
        elif compression == CompressionType.BROTLI:
            import brotli
            return brotli.compress(data_bytes)
        else:
            raise ValueError(f"Unsupported compression type: {compression}")

    def _decompress_content(self, data: bytes, compression: CompressionType) -> str:
        """Decompress content based on compression type."""
        if compression == CompressionType.NONE:
            return data.decode('utf-8')
        elif compression == CompressionType.GZIP:
            import gzip
            return gzip.decompress(data).decode('utf-8')
        elif compression == CompressionType.BROTLI:
            import brotli
            return brotli.decompress(data).decode('utf-8')
        else:
            raise ValueError(f"Unsupported compression type: {compression}")

    async def store_content_with_metadata(
        self,
        content: Dict[str, Any],
        content_type: ContentType,
        created_by: str,
        compression: CompressionType = CompressionType.NONE,
        correlation_id: Optional[str] = None,
        retention_policy: Optional[str] = None,
        pin_content: bool = True
    ) -> IPFSContentRecord:
        """
        Store content on IPFS with comprehensive metadata and verification.

        Args:
            content: JSON-serializable content to store
            content_type: Type of content being stored
            created_by: Identifier of who created the content
            compression: Compression method to use
            correlation_id: Request correlation ID
            retention_policy: Data retention policy
            pin_content: Whether to pin the content

        Returns:
            Complete IPFS content record with metadata
        """
        start_time = datetime.utcnow()

        logger.info(
            "Storing content on IPFS with metadata",
            content_type=content_type.value,
            compression=compression.value,
            created_by=created_by,
            correlation_id=correlation_id
        )

        try:
            # Prepare content with embedded metadata
            json_content = json.dumps(content, indent=2, sort_keys=True, default=str)
            content_checksum = self._calculate_checksum(json_content)

            # Create metadata
            metadata = ContentMetadata(
                content_type=content_type,
                version="1.0",
                created_at=start_time,
                created_by=created_by,
                checksum=content_checksum,
                compression=compression,
                size_bytes=len(json_content.encode('utf-8')),
                correlation_id=correlation_id,
                retention_policy=retention_policy
            )

            # Create complete IPFS document
            ipfs_document = {
                "metadata": {
                    "content_type": metadata.content_type.value,
                    "version": metadata.version,
                    "created_at": metadata.created_at.isoformat(),
                    "created_by": metadata.created_by,
                    "checksum": metadata.checksum,
                    "compression": metadata.compression.value,
                    "size_bytes": metadata.size_bytes,
                    "correlation_id": metadata.correlation_id,
                    "retention_policy": metadata.retention_policy
                },
                "content": content
            }

            # Serialize and compress
            document_json = json.dumps(ipfs_document, indent=2, sort_keys=True, default=str)
            compressed_content = self._compress_content(document_json, compression)

            # Store on IPFS
            loop = asyncio.get_event_loop()
            ipfs_result = await loop.run_in_executor(
                self._executor,
                self._store_bytes_sync,
                compressed_content
            )

            ipfs_hash = ipfs_result['Hash']

            # Pin content if requested
            pinned = False
            if pin_content:
                pinned = await self.pin_content(ipfs_hash, correlation_id=correlation_id)

            # Create content record
            content_record = IPFSContentRecord(
                ipfs_hash=ipfs_hash,
                content=content,
                metadata=metadata,
                gateway_url=self.get_gateway_url(ipfs_hash),
                pinned=pinned,
                verified=True,  # We just stored it, so it's verified
                storage_timestamp=start_time
            )

            # Cache the record
            self._content_cache[ipfs_hash] = content_record

            # Success - metadata stored
            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.info(
                "Content stored on IPFS with metadata",
                ipfs_hash=ipfs_hash,
                content_type=content_type.value,
                size_bytes=len(compressed_content),
                compression_ratio=len(compressed_content) / len(document_json.encode('utf-8')),
                pinned=pinned,
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            return content_record

        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.error(
                "Failed to store content on IPFS with metadata",
                content_type=content_type.value,
                error=str(e),
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            raise IPFSError(
                message=f"Failed to store content with metadata: {str(e)}",
                operation="store_with_metadata",
                details={
                    "error": str(e),
                    "content_type": content_type.value,
                    "compression": compression.value
                }
            )

    async def retrieve_content_with_verification(
        self,
        ipfs_hash: str,
        verify_checksum: bool = True,
        correlation_id: Optional[str] = None
    ) -> IPFSContentRecord:
        """
        Retrieve content from IPFS with full verification.

        Args:
            ipfs_hash: IPFS hash of content to retrieve
            verify_checksum: Whether to verify content checksum
            correlation_id: Request correlation ID

        Returns:
            Complete IPFS content record with verification status
        """
        start_time = datetime.utcnow()

        # Check cache first
        if ipfs_hash in self._content_cache:
            logger.info(
                "Retrieved content from cache",
                ipfs_hash=ipfs_hash,
                correlation_id=correlation_id
            )
            return self._content_cache[ipfs_hash]

        logger.info(
            "Retrieving content from IPFS with verification",
            ipfs_hash=ipfs_hash,
            verify_checksum=verify_checksum,
            correlation_id=correlation_id
        )

        try:
            # Retrieve raw content
            loop = asyncio.get_event_loop()
            raw_content = await loop.run_in_executor(
                self._executor,
                self._retrieve_bytes_sync,
                ipfs_hash
            )

            # Parse as JSON to get document structure
            try:
                # First, try to parse as a complete IPFS document with metadata
                document_str = raw_content.decode('utf-8')
                ipfs_document = json.loads(document_str)

                if "metadata" in ipfs_document and "content" in ipfs_document:
                    # This is a new-format document with embedded metadata
                    metadata_dict = ipfs_document["metadata"]
                    content = ipfs_document["content"]

                    # Reconstruct metadata
                    metadata = ContentMetadata(
                        content_type=ContentType(metadata_dict["content_type"]),
                        version=metadata_dict["version"],
                        created_at=datetime.fromisoformat(metadata_dict["created_at"]),
                        created_by=metadata_dict["created_by"],
                        checksum=metadata_dict["checksum"],
                        compression=CompressionType(metadata_dict["compression"]),
                        size_bytes=metadata_dict["size_bytes"],
                        correlation_id=metadata_dict.get("correlation_id"),
                        retention_policy=metadata_dict.get("retention_policy")
                    )

                    # Verify checksum if requested
                    verified = True
                    if verify_checksum:
                        content_json = json.dumps(content, indent=2, sort_keys=True, default=str)
                        calculated_checksum = self._calculate_checksum(content_json)
                        verified = calculated_checksum == metadata.checksum

                        if not verified:
                            logger.warning(
                                "Content checksum verification failed",
                                ipfs_hash=ipfs_hash,
                                expected=metadata.checksum,
                                calculated=calculated_checksum,
                                correlation_id=correlation_id
                            )

                else:
                    # This is legacy content without metadata
                    content = ipfs_document
                    metadata = ContentMetadata(
                        content_type=ContentType.SYSTEM_METADATA,  # Unknown legacy type
                        version="legacy",
                        created_at=datetime.utcnow(),  # Unknown creation time
                        created_by="unknown",
                        checksum=self._calculate_checksum(document_str),
                        compression=CompressionType.NONE,
                        size_bytes=len(raw_content)
                    )
                    verified = False  # Cannot verify legacy content

            except json.JSONDecodeError:
                # Content might be compressed
                try:
                    # Try different decompression methods
                    for compression in [CompressionType.GZIP, CompressionType.BROTLI]:
                        try:
                            decompressed = self._decompress_content(raw_content, compression)
                            ipfs_document = json.loads(decompressed)

                            if "metadata" in ipfs_document and "content" in ipfs_document:
                                # Successfully decompressed and parsed
                                metadata_dict = ipfs_document["metadata"]
                                content = ipfs_document["content"]

                                metadata = ContentMetadata(
                                    content_type=ContentType(metadata_dict["content_type"]),
                                    version=metadata_dict["version"],
                                    created_at=datetime.fromisoformat(metadata_dict["created_at"]),
                                    created_by=metadata_dict["created_by"],
                                    checksum=metadata_dict["checksum"],
                                    compression=CompressionType(metadata_dict["compression"]),
                                    size_bytes=metadata_dict["size_bytes"],
                                    correlation_id=metadata_dict.get("correlation_id"),
                                    retention_policy=metadata_dict.get("retention_policy")
                                )

                                # Verify checksum
                                verified = True
                                if verify_checksum:
                                    content_json = json.dumps(content, indent=2, sort_keys=True, default=str)
                                    calculated_checksum = self._calculate_checksum(content_json)
                                    verified = calculated_checksum == metadata.checksum

                                break
                        except Exception:
                            continue
                    else:
                        raise ValueError("Could not decompress or parse content")

                except Exception as e:
                    logger.error(
                        "Failed to parse IPFS content",
                        ipfs_hash=ipfs_hash,
                        error=str(e),
                        correlation_id=correlation_id
                    )
                    raise IPFSError(
                        message=f"Failed to parse IPFS content: {str(e)}",
                        operation="parse_content",
                        ipfs_hash=ipfs_hash
                    )

            # Check if content is pinned
            pinned = await self._check_if_pinned(ipfs_hash, correlation_id=correlation_id)

            # Create content record
            content_record = IPFSContentRecord(
                ipfs_hash=ipfs_hash,
                content=content,
                metadata=metadata,
                gateway_url=self.get_gateway_url(ipfs_hash),
                pinned=pinned,
                verified=verified,
                storage_timestamp=metadata.created_at
            )

            # Cache the record
            self._content_cache[ipfs_hash] = content_record

            # Success - content retrieved and verified
            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.info(
                "Content retrieved from IPFS with verification",
                ipfs_hash=ipfs_hash,
                content_type=metadata.content_type.value,
                verified=verified,
                pinned=pinned,
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            return content_record

        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.error(
                "Failed to retrieve content from IPFS",
                ipfs_hash=ipfs_hash,
                error=str(e),
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            raise IPFSError(
                message=f"Failed to retrieve content: {str(e)}",
                operation="retrieve_with_verification",
                ipfs_hash=ipfs_hash,
                details={"error": str(e)}
            )

    async def verify_content_integrity(
        self,
        ipfs_hash: str,
        expected_checksum: Optional[str] = None,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Verify the integrity of content stored on IPFS.

        Args:
            ipfs_hash: IPFS hash to verify
            expected_checksum: Expected SHA-256 checksum (if known)
            correlation_id: Request correlation ID

        Returns:
            Verification results with detailed information
        """
        start_time = datetime.utcnow()

        logger.info(
            "Verifying content integrity",
            ipfs_hash=ipfs_hash,
            has_expected_checksum=bool(expected_checksum),
            correlation_id=correlation_id
        )

        try:
            # Retrieve content
            content_record = await self.retrieve_content_with_verification(
                ipfs_hash=ipfs_hash,
                verify_checksum=True,
                correlation_id=correlation_id
            )

            # Get content info from IPFS
            content_info = await self.get_content_info(ipfs_hash, correlation_id=correlation_id)

            verification_result = {
                "ipfs_hash": ipfs_hash,
                "exists": True,
                "accessible": True,
                "pinned": content_record.pinned,
                "metadata_valid": content_record.metadata is not None,
                "checksum_verified": content_record.verified,
                "content_type": content_record.metadata.content_type.value if content_record.metadata else None,
                "size_bytes": content_info.get("CumulativeSize", 0),
                "created_at": content_record.metadata.created_at.isoformat() if content_record.metadata else None,
                "verification_timestamp": datetime.utcnow().isoformat()
            }

            # Additional checksum verification if expected checksum provided
            if expected_checksum:
                actual_checksum = content_record.metadata.checksum if content_record.metadata else None
                verification_result["expected_checksum"] = expected_checksum
                verification_result["actual_checksum"] = actual_checksum
                verification_result["checksum_match"] = actual_checksum == expected_checksum

            # Success - integrity verified
            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.info(
                "Content integrity verification completed",
                ipfs_hash=ipfs_hash,
                verified=verification_result["checksum_verified"],
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            return verification_result

        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()

            # Return error result instead of raising exception
            verification_result = {
                "ipfs_hash": ipfs_hash,
                "exists": False,
                "accessible": False,
                "error": str(e),
                "verification_timestamp": datetime.utcnow().isoformat()
            }

            logger.error(
                "Content integrity verification failed",
                ipfs_hash=ipfs_hash,
                error=str(e),
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            return verification_result

    async def batch_store_content(
        self,
        content_batch: List[Dict[str, Any]],
        content_type: ContentType,
        created_by: str,
        compression: CompressionType = CompressionType.NONE,
        correlation_id: Optional[str] = None
    ) -> List[IPFSContentRecord]:
        """Store multiple content items in parallel."""

        logger.info(
            "Batch storing content on IPFS",
            batch_size=len(content_batch),
            content_type=content_type.value,
            correlation_id=correlation_id
        )

        # Create tasks for parallel execution
        tasks = []
        for i, content in enumerate(content_batch):
            batch_correlation_id = f"{correlation_id}-batch-{i}" if correlation_id else f"batch-{i}"
            task = self.store_content_with_metadata(
                content=content,
                content_type=content_type,
                created_by=created_by,
                compression=compression,
                correlation_id=batch_correlation_id
            )
            tasks.append(task)

        # Execute all tasks in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        successful_results = []
        failed_results = []

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                failed_results.append({"index": i, "error": str(result)})
            else:
                successful_results.append(result)

        logger.info(
            "Batch store completed",
            successful_count=len(successful_results),
            failed_count=len(failed_results),
            correlation_id=correlation_id
        )

        if failed_results:
            logger.warning(
                "Some batch operations failed",
                failed_results=failed_results,
                correlation_id=correlation_id
            )

        return successful_results

    # Helper methods
    def _store_bytes_sync(self, data: bytes) -> Dict[str, Any]:
        """Synchronous method to store bytes on IPFS."""
        client = self._get_client()
        return client.add_bytes(data)

    def _retrieve_bytes_sync(self, ipfs_hash: str) -> bytes:
        """Synchronous method to retrieve bytes from IPFS."""
        client = self._get_client()
        return client.cat(ipfs_hash)

    async def _check_if_pinned(self, ipfs_hash: str, correlation_id: Optional[str] = None) -> bool:
        """Check if content is pinned."""
        try:
            loop = asyncio.get_event_loop()
            pins = await loop.run_in_executor(self._executor, self._list_pins_sync)
            return any(pin["hash"] == ipfs_hash for pin in pins)
        except Exception as e:
            logger.warning(
                "Failed to check pin status",
                ipfs_hash=ipfs_hash,
                error=str(e),
                correlation_id=correlation_id
            )
            return False

    def _list_pins_sync(self) -> List[Dict[str, Any]]:
        """Synchronous method to list pinned content."""
        client = self._get_client()
        pins = client.pin.ls()
        return [{"hash": pin_hash, "type": pin_info["Type"]} for pin_hash, pin_info in pins["Keys"].items()]

    async def pin_content(
        self,
        ipfs_hash: str,
        correlation_id: Optional[str] = None
    ) -> bool:
        """Pin content with enhanced error handling."""
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(self._executor, self._pin_content_sync, ipfs_hash)

            logger.info("Content pinned successfully", ipfs_hash=ipfs_hash, correlation_id=correlation_id)
            return True

        except Exception as e:
            logger.error(
                "Failed to pin content",
                ipfs_hash=ipfs_hash,
                error=str(e),
                correlation_id=correlation_id
            )
            return False

    def _pin_content_sync(self, ipfs_hash: str) -> None:
        """Synchronous method to pin content."""
        client = self._get_client()
        client.pin.add(ipfs_hash)

    async def get_content_info(
        self,
        ipfs_hash: str,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get detailed content information."""
        try:
            loop = asyncio.get_event_loop()
            info = await loop.run_in_executor(self._executor, self._get_content_info_sync, ipfs_hash)
            return info
        except Exception as e:
            logger.error(
                "Failed to get content info",
                ipfs_hash=ipfs_hash,
                error=str(e),
                correlation_id=correlation_id
            )
            raise IPFSError(
                message=f"Failed to get content info: {str(e)}",
                operation="get_info",
                ipfs_hash=ipfs_hash
            )

    def _get_content_info_sync(self, ipfs_hash: str) -> Dict[str, Any]:
        """Synchronous method to get content info."""
        client = self._get_client()
        return client.object.stat(ipfs_hash)

    def get_gateway_url(self, ipfs_hash: str) -> str:
        """Get gateway URL for content."""
        return f"{self.gateway_url}/ipfs/{ipfs_hash}"

    def clear_cache(self):
        """Clear the content cache."""
        self._content_cache.clear()
        logger.info("IPFS content cache cleared")

    async def close(self):
        """Close the enhanced IPFS service."""
        if self._client:
            try:
                self._client = None
                logger.info("Enhanced IPFS client connection closed")
            except Exception as e:
                logger.error("Error closing enhanced IPFS client", error=str(e))

        # Shutdown executor
        self._executor.shutdown(wait=True)
        logger.info("IPFS thread pool executor shut down")