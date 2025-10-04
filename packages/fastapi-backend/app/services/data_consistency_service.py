"""Data consistency management across PostgreSQL and IPFS storage."""

from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, Optional, List, Tuple, Union
import structlog
import uuid
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import asyncio

from app.services.database_service import DatabaseService, DatabaseError
from app.services.enhanced_ipfs_service import (
    EnhancedIPFSService, ContentType, CompressionType, IPFSContentRecord, IPFSError
)
from app.models.molecule import Molecule, MoleculeCreate
from app.models.reaction import ChemicalReaction, ChemicalReactionCreate
from app.models.validation import ValidationResult

logger = structlog.get_logger()


class ConsistencyStatus(str, Enum):
    """Data consistency status."""
    CONSISTENT = "consistent"
    INCONSISTENT = "inconsistent"
    MISSING_DB = "missing_db"
    MISSING_IPFS = "missing_ipfs"
    CORRUPTED = "corrupted"
    UNKNOWN = "unknown"


class TransactionStatus(str, Enum):
    """Atomic transaction status."""
    PENDING = "pending"
    COMMITTED = "committed"
    ROLLED_BACK = "rolled_back"
    FAILED = "failed"


@dataclass
class ConsistencyCheckResult:
    """Result of a consistency check operation."""
    entity_id: uuid.UUID
    entity_type: str
    database_exists: bool
    ipfs_exists: bool
    ipfs_hash: Optional[str]
    ipfs_verified: bool
    checksum_match: bool
    consistency_status: ConsistencyStatus
    last_checked: datetime
    details: Dict[str, Any]


@dataclass
class AtomicTransaction:
    """Atomic transaction across PostgreSQL and IPFS."""
    transaction_id: uuid.UUID
    entity_type: str
    entity_id: Optional[uuid.UUID]
    database_operations: List[Dict[str, Any]]
    ipfs_operations: List[Dict[str, Any]]
    status: TransactionStatus
    created_at: datetime
    completed_at: Optional[datetime]
    error_message: Optional[str]
    correlation_id: Optional[str]


class DataConsistencyService:
    """Service for maintaining data consistency between PostgreSQL and IPFS."""

    def __init__(self, db: Optional[AsyncSession] = None):
        self.db_service = DatabaseService(db)
        self.ipfs_service = EnhancedIPFSService()
        self._active_transactions: Dict[uuid.UUID, AtomicTransaction] = {}

    async def create_molecule_with_consistency(
        self,
        molecule_data: MoleculeCreate,
        validation_results: Dict[str, Any],
        user_id: uuid.UUID,
        correlation_id: Optional[str] = None
    ) -> Tuple[Molecule, IPFSContentRecord]:
        """Create molecule with atomic consistency across DB and IPFS."""

        transaction_id = uuid.uuid4()
        logger.info(
            "Starting atomic molecule creation",
            transaction_id=str(transaction_id),
            user_id=str(user_id),
            correlation_id=correlation_id
        )

        # Create atomic transaction
        transaction = AtomicTransaction(
            transaction_id=transaction_id,
            entity_type="molecule",
            entity_id=None,  # Will be set after DB creation
            database_operations=[],
            ipfs_operations=[],
            status=TransactionStatus.PENDING,
            created_at=datetime.utcnow(),
            completed_at=None,
            error_message=None,
            correlation_id=correlation_id
        )

        self._active_transactions[transaction_id] = transaction

        try:
            async with self.db_service.transaction() as session:
                # Step 1: Create molecule in database
                molecule = await self.db_service.create_molecule_with_validation(
                    molecule_data=molecule_data,
                    user_id=user_id,
                    validation_results=validation_results,
                    correlation_id=correlation_id
                )

                transaction.entity_id = molecule.id
                transaction.database_operations.append({
                    "operation": "create_molecule",
                    "entity_id": str(molecule.id),
                    "timestamp": datetime.utcnow().isoformat()
                })

                # Step 2: Prepare IPFS content
                ipfs_content = {
                    "molecule_id": str(molecule.id),
                    "user_id": str(user_id),
                    "molecule_data": {
                        "name": molecule.name,
                        "smiles": molecule.smiles,
                        "molecular_formula": molecule.molecular_formula,
                        "molecular_weight": molecule.molecular_weight,
                        "inchi": molecule.inchi,
                        "inchi_key": molecule.inchi_key,
                        "sdf_data": molecule.sdf_data,
                        "mol_block": molecule.mol_block
                    },
                    "validation_results": validation_results,
                    "properties": molecule.properties,
                    "created_at": molecule.created_at.isoformat(),
                    "correlation_id": correlation_id
                }

                # Step 3: Store on IPFS
                ipfs_record = await self.ipfs_service.store_content_with_metadata(
                    content=ipfs_content,
                    content_type=ContentType.MOLECULE_DATA,
                    created_by=str(user_id),
                    compression=CompressionType.GZIP,
                    correlation_id=correlation_id,
                    pin_content=True
                )

                transaction.ipfs_operations.append({
                    "operation": "store_molecule",
                    "ipfs_hash": ipfs_record.ipfs_hash,
                    "timestamp": datetime.utcnow().isoformat()
                })

                # Step 4: Update molecule with IPFS hash
                molecule.ipfs_hash = ipfs_record.ipfs_hash
                molecule.ipfs_pinned = ipfs_record.pinned
                await session.flush()

                transaction.database_operations.append({
                    "operation": "update_molecule_ipfs",
                    "entity_id": str(molecule.id),
                    "ipfs_hash": ipfs_record.ipfs_hash,
                    "timestamp": datetime.utcnow().isoformat()
                })

                # Transaction successful
                transaction.status = TransactionStatus.COMMITTED
                transaction.completed_at = datetime.utcnow()

                logger.info(
                    "Atomic molecule creation completed",
                    transaction_id=str(transaction_id),
                    molecule_id=str(molecule.id),
                    ipfs_hash=ipfs_record.ipfs_hash,
                    correlation_id=correlation_id
                )

                return molecule, ipfs_record

        except Exception as e:
            # Rollback transaction
            await self._rollback_transaction(transaction, str(e), correlation_id)
            raise

        finally:
            # Clean up transaction record
            if transaction_id in self._active_transactions:
                del self._active_transactions[transaction_id]

    async def create_reaction_with_consistency(
        self,
        reaction_data: ChemicalReactionCreate,
        user_id: Optional[uuid.UUID],
        validation_results: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> Tuple[ChemicalReaction, IPFSContentRecord]:
        """Create reaction with atomic consistency across DB and IPFS."""

        transaction_id = uuid.uuid4()
        logger.info(
            "Starting atomic reaction creation",
            transaction_id=str(transaction_id),
            user_id=str(user_id) if user_id else None,
            correlation_id=correlation_id
        )

        transaction = AtomicTransaction(
            transaction_id=transaction_id,
            entity_type="reaction",
            entity_id=None,
            database_operations=[],
            ipfs_operations=[],
            status=TransactionStatus.PENDING,
            created_at=datetime.utcnow(),
            completed_at=None,
            error_message=None,
            correlation_id=correlation_id
        )

        self._active_transactions[transaction_id] = transaction

        try:
            async with self.db_service.transaction() as session:
                # Step 1: Create reaction in database
                reaction_service = self.db_service
                reaction = await reaction_service.create_reaction(
                    reaction_data=reaction_data,
                    user_id=user_id,
                    correlation_id=correlation_id
                )

                transaction.entity_id = reaction.id
                transaction.database_operations.append({
                    "operation": "create_reaction",
                    "entity_id": str(reaction.id),
                    "timestamp": datetime.utcnow().isoformat()
                })

                # Step 2: Prepare comprehensive IPFS content
                ipfs_content = {
                    "reaction_id": str(reaction.id),
                    "user_id": str(user_id) if user_id else None,
                    "reaction_data": {
                        "name": reaction.name,
                        "description": reaction.description,
                        "reaction_type": reaction.reaction_type.value,
                        "reactant_ids": reaction.reactant_ids,
                        "product_ids": reaction.product_ids,
                        "catalyst_ids": reaction.catalyst_ids,
                        "temperature": reaction.temperature,
                        "pressure": reaction.pressure,
                        "solvent": reaction.solvent,
                        "ph": reaction.ph,
                        "reaction_time": reaction.reaction_time,
                        "conditions_details": reaction.conditions_details,
                        "yield_percentage": reaction.yield_percentage,
                        "selectivity": reaction.selectivity,
                        "conversion": reaction.conversion,
                        "notes": reaction.notes
                    },
                    "validation_results": validation_results,
                    "status": reaction.status.value,
                    "created_at": reaction.created_at.isoformat(),
                    "correlation_id": correlation_id
                }

                # Step 3: Store on IPFS with comprehensive metadata
                ipfs_record = await self.ipfs_service.store_content_with_metadata(
                    content=ipfs_content,
                    content_type=ContentType.REACTION_DATA,
                    created_by=str(user_id) if user_id else "system",
                    compression=CompressionType.GZIP,
                    correlation_id=correlation_id,
                    retention_policy="permanent",  # Reactions are kept permanently
                    pin_content=True
                )

                transaction.ipfs_operations.append({
                    "operation": "store_reaction",
                    "ipfs_hash": ipfs_record.ipfs_hash,
                    "timestamp": datetime.utcnow().isoformat()
                })

                # Step 4: Update reaction with IPFS hash and validation results
                reaction.ipfs_hash = ipfs_record.ipfs_hash
                reaction.ipfs_pinned = ipfs_record.pinned
                reaction.mol_adt_validation = validation_results.get("mol_adt_result")
                reaction.plutus_validation = validation_results.get("plutus_result")
                reaction.validation_errors = validation_results.get("errors")
                await session.flush()

                transaction.database_operations.append({
                    "operation": "update_reaction_ipfs",
                    "entity_id": str(reaction.id),
                    "ipfs_hash": ipfs_record.ipfs_hash,
                    "timestamp": datetime.utcnow().isoformat()
                })

                # Transaction successful
                transaction.status = TransactionStatus.COMMITTED
                transaction.completed_at = datetime.utcnow()

                logger.info(
                    "Atomic reaction creation completed",
                    transaction_id=str(transaction_id),
                    reaction_id=str(reaction.id),
                    ipfs_hash=ipfs_record.ipfs_hash,
                    correlation_id=correlation_id
                )

                return reaction, ipfs_record

        except Exception as e:
            # Rollback transaction
            await self._rollback_transaction(transaction, str(e), correlation_id)
            raise

        finally:
            # Clean up transaction record
            if transaction_id in self._active_transactions:
                del self._active_transactions[transaction_id]

    async def check_consistency(
        self,
        entity_type: str,
        entity_id: uuid.UUID,
        correlation_id: Optional[str] = None
    ) -> ConsistencyCheckResult:
        """Check consistency between database and IPFS for a specific entity."""

        logger.info(
            "Checking data consistency",
            entity_type=entity_type,
            entity_id=str(entity_id),
            correlation_id=correlation_id
        )

        try:
            # Initialize result
            result = ConsistencyCheckResult(
                entity_id=entity_id,
                entity_type=entity_type,
                database_exists=False,
                ipfs_exists=False,
                ipfs_hash=None,
                ipfs_verified=False,
                checksum_match=False,
                consistency_status=ConsistencyStatus.UNKNOWN,
                last_checked=datetime.utcnow(),
                details={}
            )

            # Check database
            if entity_type == "molecule":
                molecule = await self.db_service.get_molecule_by_id(entity_id)
                if molecule:
                    result.database_exists = True
                    result.ipfs_hash = molecule.ipfs_hash
                    result.details["db_created_at"] = molecule.created_at.isoformat()
                    result.details["db_updated_at"] = molecule.updated_at.isoformat()
                    result.details["db_is_valid"] = molecule.is_valid

            elif entity_type == "reaction":
                reaction = await self.db_service.get_reaction_by_id(entity_id)
                if reaction:
                    result.database_exists = True
                    result.ipfs_hash = reaction.ipfs_hash
                    result.details["db_created_at"] = reaction.created_at.isoformat()
                    result.details["db_updated_at"] = reaction.updated_at.isoformat()
                    result.details["db_status"] = reaction.status.value

            # Check IPFS if we have a hash
            if result.ipfs_hash:
                try:
                    ipfs_verification = await self.ipfs_service.verify_content_integrity(
                        ipfs_hash=result.ipfs_hash,
                        correlation_id=correlation_id
                    )

                    result.ipfs_exists = ipfs_verification["exists"]
                    result.ipfs_verified = ipfs_verification.get("checksum_verified", False)
                    result.details["ipfs_verification"] = ipfs_verification

                    if result.ipfs_exists and result.ipfs_verified:
                        # Retrieve and verify content matches database
                        ipfs_record = await self.ipfs_service.retrieve_content_with_verification(
                            ipfs_hash=result.ipfs_hash,
                            correlation_id=correlation_id
                        )

                        # Basic content validation
                        ipfs_content = ipfs_record.content
                        if entity_type == "molecule":
                            content_entity_id = ipfs_content.get("molecule_id")
                        else:
                            content_entity_id = ipfs_content.get("reaction_id")

                        result.checksum_match = str(entity_id) == content_entity_id

                except IPFSError as e:
                    result.details["ipfs_error"] = str(e)

            # Determine consistency status
            if result.database_exists and result.ipfs_exists and result.ipfs_verified and result.checksum_match:
                result.consistency_status = ConsistencyStatus.CONSISTENT
            elif result.database_exists and not result.ipfs_exists:
                result.consistency_status = ConsistencyStatus.MISSING_IPFS
            elif not result.database_exists and result.ipfs_exists:
                result.consistency_status = ConsistencyStatus.MISSING_DB
            elif result.database_exists and result.ipfs_exists and not result.ipfs_verified:
                result.consistency_status = ConsistencyStatus.CORRUPTED
            elif result.database_exists and result.ipfs_exists and not result.checksum_match:
                result.consistency_status = ConsistencyStatus.INCONSISTENT
            else:
                result.consistency_status = ConsistencyStatus.UNKNOWN

            logger.info(
                "Data consistency check completed",
                entity_type=entity_type,
                entity_id=str(entity_id),
                consistency_status=result.consistency_status.value,
                correlation_id=correlation_id
            )

            return result

        except Exception as e:
            logger.error(
                "Data consistency check failed",
                entity_type=entity_type,
                entity_id=str(entity_id),
                error=str(e),
                correlation_id=correlation_id
            )

            result = ConsistencyCheckResult(
                entity_id=entity_id,
                entity_type=entity_type,
                database_exists=False,
                ipfs_exists=False,
                ipfs_hash=None,
                ipfs_verified=False,
                checksum_match=False,
                consistency_status=ConsistencyStatus.UNKNOWN,
                last_checked=datetime.utcnow(),
                details={"error": str(e)}
            )

            return result

    async def batch_consistency_check(
        self,
        entity_type: str,
        entity_ids: List[uuid.UUID],
        correlation_id: Optional[str] = None
    ) -> List[ConsistencyCheckResult]:
        """Perform consistency checks on multiple entities in parallel."""

        logger.info(
            "Starting batch consistency check",
            entity_type=entity_type,
            entity_count=len(entity_ids),
            correlation_id=correlation_id
        )

        # Create tasks for parallel execution
        tasks = []
        for i, entity_id in enumerate(entity_ids):
            batch_correlation_id = f"{correlation_id}-batch-{i}" if correlation_id else f"batch-{i}"
            task = self.check_consistency(
                entity_type=entity_type,
                entity_id=entity_id,
                correlation_id=batch_correlation_id
            )
            tasks.append(task)

        # Execute all checks in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        successful_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                # Create error result
                error_result = ConsistencyCheckResult(
                    entity_id=entity_ids[i],
                    entity_type=entity_type,
                    database_exists=False,
                    ipfs_exists=False,
                    ipfs_hash=None,
                    ipfs_verified=False,
                    checksum_match=False,
                    consistency_status=ConsistencyStatus.UNKNOWN,
                    last_checked=datetime.utcnow(),
                    details={"error": str(result)}
                )
                successful_results.append(error_result)
            else:
                successful_results.append(result)

        # Log summary
        status_counts = {}
        for result in successful_results:
            status = result.consistency_status.value
            status_counts[status] = status_counts.get(status, 0) + 1

        logger.info(
            "Batch consistency check completed",
            entity_type=entity_type,
            total_checked=len(successful_results),
            status_summary=status_counts,
            correlation_id=correlation_id
        )

        return successful_results

    async def repair_inconsistency(
        self,
        entity_type: str,
        entity_id: uuid.UUID,
        repair_strategy: str = "sync_to_ipfs",
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Repair data inconsistency between database and IPFS."""

        logger.info(
            "Starting inconsistency repair",
            entity_type=entity_type,
            entity_id=str(entity_id),
            repair_strategy=repair_strategy,
            correlation_id=correlation_id
        )

        # First, check current consistency status
        consistency_result = await self.check_consistency(
            entity_type=entity_type,
            entity_id=entity_id,
            correlation_id=correlation_id
        )

        repair_result = {
            "entity_id": str(entity_id),
            "entity_type": entity_type,
            "initial_status": consistency_result.consistency_status.value,
            "repair_strategy": repair_strategy,
            "repair_successful": False,
            "actions_taken": [],
            "final_status": None,
            "error": None
        }

        try:
            if consistency_result.consistency_status == ConsistencyStatus.CONSISTENT:
                repair_result["repair_successful"] = True
                repair_result["final_status"] = ConsistencyStatus.CONSISTENT.value
                repair_result["actions_taken"].append("No repair needed - already consistent")

            elif consistency_result.consistency_status == ConsistencyStatus.MISSING_IPFS:
                # Recreate IPFS content from database
                if repair_strategy == "sync_to_ipfs":
                    repair_result["actions_taken"].append("Recreating IPFS content from database")

                    if entity_type == "molecule":
                        molecule = await self.db_service.get_molecule_by_id(entity_id)
                        if molecule:
                            # Create IPFS content
                            ipfs_content = {
                                "molecule_id": str(molecule.id),
                                "user_id": str(molecule.user_id),
                                "molecule_data": {
                                    "name": molecule.name,
                                    "smiles": molecule.smiles,
                                    "molecular_formula": molecule.molecular_formula,
                                    "molecular_weight": molecule.molecular_weight,
                                    "inchi": molecule.inchi,
                                    "inchi_key": molecule.inchi_key,
                                    "sdf_data": molecule.sdf_data,
                                    "mol_block": molecule.mol_block
                                },
                                "properties": molecule.properties,
                                "created_at": molecule.created_at.isoformat(),
                                "repair_info": {
                                    "repaired_at": datetime.utcnow().isoformat(),
                                    "repair_reason": "missing_ipfs",
                                    "correlation_id": correlation_id
                                }
                            }

                            # Store on IPFS
                            ipfs_record = await self.ipfs_service.store_content_with_metadata(
                                content=ipfs_content,
                                content_type=ContentType.MOLECULE_DATA,
                                created_by=str(molecule.user_id),
                                correlation_id=correlation_id,
                                pin_content=True
                            )

                            # Update database with new IPFS hash
                            molecule.ipfs_hash = ipfs_record.ipfs_hash
                            molecule.ipfs_pinned = ipfs_record.pinned

                            repair_result["actions_taken"].append(f"Created IPFS content: {ipfs_record.ipfs_hash}")
                            repair_result["repair_successful"] = True

                    elif entity_type == "reaction":
                        # Similar logic for reactions
                        repair_result["actions_taken"].append("Reaction IPFS repair not implemented yet")

            elif consistency_result.consistency_status == ConsistencyStatus.MISSING_DB:
                repair_result["actions_taken"].append("Database recreation from IPFS not supported")
                repair_result["error"] = "Cannot recreate database entries from IPFS content"

            elif consistency_result.consistency_status == ConsistencyStatus.CORRUPTED:
                if repair_strategy == "refresh_ipfs":
                    repair_result["actions_taken"].append("Refreshing corrupted IPFS content")
                    # Unpin old content and create new
                    if consistency_result.ipfs_hash:
                        await self.ipfs_service.unpin_content(consistency_result.ipfs_hash)
                    # Then recreate like missing IPFS case
                    # ... (similar logic as above)

            # Re-check consistency after repair
            if repair_result["repair_successful"]:
                final_check = await self.check_consistency(
                    entity_type=entity_type,
                    entity_id=entity_id,
                    correlation_id=correlation_id
                )
                repair_result["final_status"] = final_check.consistency_status.value

            logger.info(
                "Inconsistency repair completed",
                entity_type=entity_type,
                entity_id=str(entity_id),
                repair_successful=repair_result["repair_successful"],
                final_status=repair_result["final_status"],
                correlation_id=correlation_id
            )

            return repair_result

        except Exception as e:
            repair_result["error"] = str(e)
            logger.error(
                "Inconsistency repair failed",
                entity_type=entity_type,
                entity_id=str(entity_id),
                error=str(e),
                correlation_id=correlation_id
            )
            return repair_result

    async def _rollback_transaction(
        self,
        transaction: AtomicTransaction,
        error_message: str,
        correlation_id: Optional[str] = None
    ):
        """Rollback an atomic transaction."""

        logger.warning(
            "Rolling back atomic transaction",
            transaction_id=str(transaction.transaction_id),
            entity_type=transaction.entity_type,
            error=error_message,
            correlation_id=correlation_id
        )

        transaction.status = TransactionStatus.ROLLED_BACK
        transaction.error_message = error_message
        transaction.completed_at = datetime.utcnow()

        # Rollback IPFS operations (unpin content)
        for ipfs_op in transaction.ipfs_operations:
            if ipfs_op["operation"] in ["store_molecule", "store_reaction"]:
                try:
                    await self.ipfs_service.unpin_content(
                        ipfs_hash=ipfs_op["ipfs_hash"],
                        correlation_id=correlation_id
                    )
                    logger.info(
                        "Unpinned IPFS content during rollback",
                        ipfs_hash=ipfs_op["ipfs_hash"],
                        correlation_id=correlation_id
                    )
                except Exception as e:
                    logger.warning(
                        "Failed to unpin IPFS content during rollback",
                        ipfs_hash=ipfs_op["ipfs_hash"],
                        error=str(e),
                        correlation_id=correlation_id
                    )

        # Database rollback is handled by the transaction context manager

    async def get_active_transactions(self) -> List[Dict[str, Any]]:
        """Get information about active transactions."""
        return [asdict(transaction) for transaction in self._active_transactions.values()]

    async def cleanup_old_transactions(self, hours: int = 24):
        """Clean up old transaction records."""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        cleaned_count = 0

        transaction_ids_to_remove = []
        for transaction_id, transaction in self._active_transactions.items():
            if transaction.created_at < cutoff_time and transaction.status != TransactionStatus.PENDING:
                transaction_ids_to_remove.append(transaction_id)

        for transaction_id in transaction_ids_to_remove:
            del self._active_transactions[transaction_id]
            cleaned_count += 1

        if cleaned_count > 0:
            logger.info(
                "Cleaned up old atomic transactions",
                cleaned_count=cleaned_count,
                cutoff_hours=hours
            )

    async def close(self):
        """Close the data consistency service."""
        await self.ipfs_service.close()
        logger.info("Data consistency service closed")