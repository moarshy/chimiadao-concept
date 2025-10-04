"""Service orchestration for chemical validation pipeline."""

from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, List, Optional
import structlog
from datetime import datetime
import uuid
import asyncio
from contextlib import AsyncExitStack

from app.models.reaction import ReactionValidationRequest, ReactionStatus
from app.models.validation import (
    ValidationResult, ValidationResultCreate,
    ValidationType, ValidationService, ValidationStatus
)
from app.clients import MolADTClient, PlutusValidatorClient
from app.services.reaction_service import ReactionService
from app.services.ipfs_service import IPFSService

logger = structlog.get_logger()


class ValidationError(Exception):
    """Custom exception for validation errors."""
    def __init__(self, message: str, service: str, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.service = service
        self.details = details or {}
        super().__init__(message)


class ValidationOrchestrator:
    """Orchestrates the complete chemical validation pipeline across services."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.reaction_service = ReactionService(db)
        self.ipfs_service = IPFSService()

    async def validate_reaction_sync(
        self,
        reaction_id: uuid.UUID,
        validation_request: ReactionValidationRequest,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Synchronous validation pipeline for simple reactions.

        Pipeline order:
        1. Validate individual molecules (mol-adt)
        2. Analyze reaction feasibility (mol-adt)
        3. Validate blockchain constraints (plutus-validator)
        4. Store data on IPFS
        5. Update reaction record
        """
        start_time = datetime.utcnow()

        logger.info(
            "Starting synchronous reaction validation",
            reaction_id=str(reaction_id),
            correlation_id=correlation_id
        )

        validation_results = {
            "is_valid": False,
            "status": ReactionStatus.PROCESSING,
            "mol_adt_result": None,
            "plutus_result": None,
            "errors": {},
            "ipfs_hash": None
        }

        try:
            # Update reaction status
            await self.reaction_service.update_reaction_status(
                reaction_id=reaction_id,
                status=ReactionStatus.PROCESSING,
                status_message="Starting validation pipeline",
                correlation_id=correlation_id
            )

            # Step 1: Validate molecules and reaction feasibility
            mol_adt_result = await self._validate_with_mol_adt(
                validation_request=validation_request,
                reaction_id=reaction_id,
                correlation_id=correlation_id
            )
            validation_results["mol_adt_result"] = mol_adt_result

            # Check if mol-adt validation passed
            mol_adt_valid = mol_adt_result.get("is_valid", False)
            if not mol_adt_valid:
                validation_results["errors"]["mol_adt"] = mol_adt_result.get("errors", {})
                validation_results["status"] = ReactionStatus.FAILED
                await self._finalize_validation(reaction_id, validation_results, correlation_id)
                return validation_results

            # Step 2: Validate blockchain constraints (if requested)
            if validation_request.store_on_blockchain:
                plutus_result = await self._validate_with_plutus(
                    validation_request=validation_request,
                    reaction_id=reaction_id,
                    correlation_id=correlation_id
                )
                validation_results["plutus_result"] = plutus_result

                plutus_valid = plutus_result.get("is_valid", False)
                if not plutus_valid:
                    validation_results["errors"]["plutus"] = plutus_result.get("errors", {})
                    validation_results["status"] = ReactionStatus.BLOCKCHAIN_FAILED
                    await self._finalize_validation(reaction_id, validation_results, correlation_id)
                    return validation_results

                validation_results["status"] = ReactionStatus.BLOCKCHAIN_PENDING

            # Step 3: Store on IPFS
            ipfs_hash = await self._store_on_ipfs(
                validation_request=validation_request,
                mol_adt_result=mol_adt_result,
                plutus_result=validation_results.get("plutus_result"),
                reaction_id=reaction_id,
                correlation_id=correlation_id
            )
            validation_results["ipfs_hash"] = ipfs_hash

            # Success!
            validation_results["is_valid"] = True
            validation_results["status"] = ReactionStatus.VALIDATED

            # Finalize validation
            await self._finalize_validation(reaction_id, validation_results, correlation_id)

            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.info(
                "Synchronous reaction validation completed successfully",
                reaction_id=str(reaction_id),
                duration_seconds=duration,
                ipfs_hash=ipfs_hash,
                correlation_id=correlation_id
            )

            return validation_results

        except Exception as e:
            # Handle validation errors
            error_message = str(e)
            service_name = getattr(e, 'service', 'orchestrator')

            validation_results["errors"]["orchestration"] = {
                "message": error_message,
                "service": service_name
            }
            validation_results["status"] = ReactionStatus.FAILED

            await self.reaction_service.update_reaction_status(
                reaction_id=reaction_id,
                status=ReactionStatus.FAILED,
                status_message=f"Validation failed: {error_message}",
                correlation_id=correlation_id
            )

            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.error(
                "Synchronous reaction validation failed",
                reaction_id=str(reaction_id),
                error=error_message,
                service=service_name,
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            return validation_results

    async def validate_reaction_async(
        self,
        reaction_id: uuid.UUID,
        validation_request: ReactionValidationRequest,
        correlation_id: Optional[str] = None
    ) -> None:
        """
        Asynchronous validation pipeline for complex reactions.

        This method runs in the background and updates the reaction status
        as validation progresses through each stage.
        """
        logger.info(
            "Starting asynchronous reaction validation",
            reaction_id=str(reaction_id),
            correlation_id=correlation_id
        )

        try:
            # Use the synchronous validation logic but don't return result
            result = await self.validate_reaction_sync(
                reaction_id=reaction_id,
                validation_request=validation_request,
                correlation_id=correlation_id
            )

            logger.info(
                "Asynchronous reaction validation completed",
                reaction_id=str(reaction_id),
                final_status=result["status"],
                correlation_id=correlation_id
            )

        except Exception as e:
            logger.error(
                "Asynchronous reaction validation failed",
                reaction_id=str(reaction_id),
                error=str(e),
                correlation_id=correlation_id
            )

            # Ensure reaction status is updated on failure
            await self.reaction_service.update_reaction_status(
                reaction_id=reaction_id,
                status=ReactionStatus.FAILED,
                status_message=f"Async validation failed: {str(e)}",
                correlation_id=correlation_id
            )

    async def _validate_with_mol_adt(
        self,
        validation_request: ReactionValidationRequest,
        reaction_id: uuid.UUID,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Validate reaction using mol-adt service."""

        start_time = datetime.utcnow()

        logger.info(
            "Starting mol-adt validation",
            reaction_id=str(reaction_id),
            correlation_id=correlation_id
        )

        try:
            async with MolADTClient() as mol_adt:
                # Validate individual molecules first
                molecule_validations = []

                # Validate reactants
                for i, smiles in enumerate(validation_request.reactant_smiles):
                    result = await mol_adt.quick_validate(smiles=smiles, correlation_id=correlation_id)
                    molecule_validations.append({
                        "type": "reactant",
                        "index": i,
                        "smiles": smiles,
                        "is_valid": result.get("isValid", False),
                        "errors": result.get("errors", {})
                    })

                # Validate products
                for i, smiles in enumerate(validation_request.product_smiles):
                    result = await mol_adt.quick_validate(smiles=smiles, correlation_id=correlation_id)
                    molecule_validations.append({
                        "type": "product",
                        "index": i,
                        "smiles": smiles,
                        "is_valid": result.get("isValid", False),
                        "errors": result.get("errors", {})
                    })

                # Check if all molecules are valid
                invalid_molecules = [m for m in molecule_validations if not m["is_valid"]]
                if invalid_molecules:
                    return {
                        "is_valid": False,
                        "errors": {
                            "invalid_molecules": invalid_molecules
                        }
                    }

                # Analyze reaction feasibility if all molecules are valid
                if validation_request.validate_feasibility:
                    reaction_analysis = await mol_adt.analyze_reaction(
                        reactant_smiles=validation_request.reactant_smiles,
                        product_smiles=validation_request.product_smiles,
                        catalyst_smiles=validation_request.catalyst_smiles,
                        conditions={
                            "temperature": validation_request.temperature,
                            "pressure": validation_request.pressure,
                            "solvent": validation_request.solvent,
                            "ph": validation_request.ph,
                            "reaction_time": validation_request.reaction_time
                        },
                        correlation_id=correlation_id
                    )
                else:
                    reaction_analysis = {"isFeasible": True, "analysis": {}}

            # Create validation record
            await self._create_validation_record(
                validation_type=ValidationType.REACTION_FEASIBILITY,
                service=ValidationService.MOL_ADT,
                status=ValidationStatus.SUCCESS,
                reaction_id=reaction_id,
                request_data=validation_request.dict(),
                response_data={
                    "molecule_validations": molecule_validations,
                    "reaction_analysis": reaction_analysis
                },
                duration_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                correlation_id=correlation_id
            )

            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.info(
                "Mol-adt validation completed",
                reaction_id=str(reaction_id),
                is_feasible=reaction_analysis.get("isFeasible", False),
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            return {
                "is_valid": reaction_analysis.get("isFeasible", False),
                "molecule_validations": molecule_validations,
                "reaction_analysis": reaction_analysis
            }

        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.error(
                "Mol-adt validation failed",
                reaction_id=str(reaction_id),
                error=str(e),
                correlation_id=correlation_id
            )

            raise ValidationError(
                message=f"Mol-ADT validation failed: {str(e)}",
                service="mol_adt",
                details={"error": str(e)}
            )

    async def _validate_with_plutus(
        self,
        validation_request: ReactionValidationRequest,
        reaction_id: uuid.UUID,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Validate reaction using plutus-validator service."""

        start_time = datetime.utcnow()

        logger.info(
            "Starting plutus validation",
            reaction_id=str(reaction_id),
            correlation_id=correlation_id
        )

        try:
            async with PlutusValidatorClient() as plutus:
                # Prepare reaction data for blockchain validation
                reaction_data = {
                    "reaction_id": str(reaction_id),
                    "reaction_type": validation_request.reaction_type.value,
                    "reactants": validation_request.reactant_smiles,
                    "products": validation_request.product_smiles,
                    "catalysts": validation_request.catalyst_smiles,
                    "conditions": {
                        "temperature": validation_request.temperature,
                        "pressure": validation_request.pressure,
                        "solvent": validation_request.solvent,
                        "ph": validation_request.ph,
                        "reaction_time": validation_request.reaction_time
                    }
                }

                # Validate reaction constraints
                constraint_result = await plutus.validate_reaction_constraints(
                    reaction_data=reaction_data,
                    correlation_id=correlation_id
                )

                if not constraint_result.get("isValid", False):
                    return {
                        "is_valid": False,
                        "errors": constraint_result.get("errors", {}),
                        "constraint_violations": constraint_result.get("constraintViolations", [])
                    }

                # Estimate transaction cost
                cost_estimate = await plutus.estimate_transaction_cost(
                    reaction_data=reaction_data,
                    metadata={"reaction_validation": True},
                    correlation_id=correlation_id
                )

            # Create validation record
            await self._create_validation_record(
                validation_type=ValidationType.BLOCKCHAIN_CONSTRAINTS,
                service=ValidationService.PLUTUS_VALIDATOR,
                status=ValidationStatus.SUCCESS,
                reaction_id=reaction_id,
                request_data=reaction_data,
                response_data={
                    "constraint_validation": constraint_result,
                    "cost_estimate": cost_estimate
                },
                duration_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                correlation_id=correlation_id
            )

            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.info(
                "Plutus validation completed",
                reaction_id=str(reaction_id),
                is_valid=constraint_result.get("isValid", False),
                estimated_cost=cost_estimate.get("totalCostAda", 0),
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            return {
                "is_valid": True,
                "constraint_validation": constraint_result,
                "cost_estimate": cost_estimate
            }

        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.error(
                "Plutus validation failed",
                reaction_id=str(reaction_id),
                error=str(e),
                correlation_id=correlation_id
            )

            raise ValidationError(
                message=f"Plutus validation failed: {str(e)}",
                service="plutus_validator",
                details={"error": str(e)}
            )

    async def _store_on_ipfs(
        self,
        validation_request: ReactionValidationRequest,
        mol_adt_result: Dict[str, Any],
        plutus_result: Optional[Dict[str, Any]],
        reaction_id: uuid.UUID,
        correlation_id: Optional[str] = None
    ) -> Optional[str]:
        """Store complete reaction data on IPFS."""

        start_time = datetime.utcnow()

        logger.info(
            "Starting IPFS storage",
            reaction_id=str(reaction_id),
            correlation_id=correlation_id
        )

        try:
            # Prepare complete reaction data for IPFS
            reaction_data = {
                "reaction_id": str(reaction_id),
                "timestamp": datetime.utcnow().isoformat(),
                "validation_request": validation_request.dict(),
                "validation_results": {
                    "mol_adt": mol_adt_result,
                    "plutus": plutus_result
                },
                "metadata": {
                    "version": "1.0",
                    "created_by": "ChimiaDAO",
                    "correlation_id": correlation_id
                }
            }

            # Store on IPFS
            ipfs_hash = await self.ipfs_service.store_json(
                data=reaction_data,
                correlation_id=correlation_id
            )

            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.info(
                "IPFS storage completed",
                reaction_id=str(reaction_id),
                ipfs_hash=ipfs_hash,
                duration_seconds=duration,
                correlation_id=correlation_id
            )

            return ipfs_hash

        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.error(
                "IPFS storage failed",
                reaction_id=str(reaction_id),
                error=str(e),
                correlation_id=correlation_id
            )

            # Don't fail the entire validation for IPFS errors
            return None

    async def _create_validation_record(
        self,
        validation_type: ValidationType,
        service: ValidationService,
        status: ValidationStatus,
        reaction_id: uuid.UUID,
        request_data: Dict[str, Any],
        response_data: Dict[str, Any],
        duration_ms: int,
        correlation_id: Optional[str] = None,
        error_message: Optional[str] = None,
        error_details: Optional[Dict[str, Any]] = None
    ) -> ValidationResult:
        """Create a validation record in the database."""

        validation_record = ValidationResult(
            validation_type=validation_type,
            service=service,
            status=status,
            user_id=None,  # TODO: Get from authentication when implemented
            reaction_id=reaction_id,
            request_data=request_data,
            response_data=response_data,
            error_message=error_message,
            error_details=error_details,
            duration_ms=duration_ms,
            correlation_id=correlation_id,
            completed_at=datetime.utcnow()
        )

        self.db.add(validation_record)
        await self.db.commit()
        await self.db.refresh(validation_record)

        return validation_record

    async def _finalize_validation(
        self,
        reaction_id: uuid.UUID,
        validation_results: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> None:
        """Finalize validation by updating reaction with all results."""

        await self.reaction_service.update_validation_results(
            reaction_id=reaction_id,
            mol_adt_result=validation_results.get("mol_adt_result"),
            plutus_result=validation_results.get("plutus_result"),
            validation_errors=validation_results.get("errors"),
            ipfs_hash=validation_results.get("ipfs_hash"),
            correlation_id=correlation_id
        )

        await self.reaction_service.update_reaction_status(
            reaction_id=reaction_id,
            status=validation_results["status"],
            status_message=self._get_status_message(validation_results["status"], validation_results),
            correlation_id=correlation_id
        )

    def _get_status_message(self, status: ReactionStatus, results: Dict[str, Any]) -> str:
        """Generate appropriate status message based on validation results."""

        if status == ReactionStatus.VALIDATED:
            return "Reaction successfully validated and stored"
        elif status == ReactionStatus.FAILED:
            errors = results.get("errors", {})
            if "mol_adt" in errors:
                return "Molecular validation failed"
            elif "orchestration" in errors:
                return f"Validation failed: {errors['orchestration'].get('message', 'Unknown error')}"
            else:
                return "Validation failed"
        elif status == ReactionStatus.BLOCKCHAIN_FAILED:
            return "Blockchain constraint validation failed"
        elif status == ReactionStatus.PROCESSING:
            return "Validation in progress"
        else:
            return f"Status: {status.value}"