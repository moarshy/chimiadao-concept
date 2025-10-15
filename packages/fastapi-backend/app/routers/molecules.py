"""Molecular validation API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Request
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
import structlog
from datetime import datetime
import uuid

from app.database import get_db
from app.models.molecule import (
    MoleculeCreate, MoleculeRead, MoleculeUpdate, MoleculeValidation,
    MoleculeValidationResult, Molecule
)
from app.models.user import User
from app.clients import MolADTClient
from app.services.molecule_service import MoleculeService

logger = structlog.get_logger()
router = APIRouter()


@router.post("/validate", response_model=MoleculeValidationResult, summary="Validate molecule structure")
async def validate_molecule(
    validation_request: MoleculeValidation,
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> MoleculeValidationResult:
    """
    Validate a molecular structure using the mol-adt service.

    This endpoint provides real-time validation for molecular structures,
    supporting both SMILES strings and SDF content. It performs structure
    validation and optionally calculates molecular properties.

    **Performance**: Optimized for <200ms response time for real-time UI feedback.
    """
    start_time = datetime.utcnow()
    correlation_id = getattr(request.state, 'correlation_id', str(uuid.uuid4()))

    logger.info(
        "Starting molecule validation",
        smiles=validation_request.smiles,
        validate_structure=validation_request.validate_structure,
        calculate_properties=validation_request.calculate_properties,
        correlation_id=correlation_id
    )

    try:
        # Use the mol-adt service for validation
        async with MolADTClient() as mol_adt:
            validation_result = await mol_adt.validate_molecule(
                smiles=validation_request.smiles,
                options=None,  # Use default options for now
                correlation_id=correlation_id
            )

        # Transform mol-adt response to our response format
        result = MoleculeValidationResult(
            is_valid=validation_result.get("isValid", False),
            errors=validation_result.get("errors"),
            properties=validation_result.get("properties"),
            molecular_formula=validation_result.get("molecule", {}).get("molecularFormula"),
            molecular_weight=validation_result.get("molecule", {}).get("molecularWeight"),
            inchi=validation_result.get("molecule", {}).get("inchi"),
            inchi_key=validation_result.get("molecule", {}).get("inchiKey")
        )

        # Record metrics
        duration = (datetime.utcnow() - start_time).total_seconds()

        logger.info(
            "Molecule validation completed",
            is_valid=result.is_valid,
            has_errors=bool(result.errors),
            has_properties=bool(result.properties),
            duration_seconds=duration,
            correlation_id=correlation_id
        )

        return result

    except Exception as e:
        # Record error metrics
        duration = (datetime.utcnow() - start_time).total_seconds()

        logger.error(
            "Molecule validation failed",
            error=str(e),
            smiles=validation_request.smiles,
            duration_seconds=duration,
            correlation_id=correlation_id
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Molecule validation service unavailable: {str(e)}"
        )


@router.post("/validate/quick", response_model=MoleculeValidationResult, summary="Quick molecule validation")
async def quick_validate_molecule(
    validation_request: MoleculeValidation,
    request: Request
) -> MoleculeValidationResult:
    """
    Quick validation for real-time UI feedback during molecular drawing.

    This endpoint is optimized for speed (<200ms) and performs basic structure
    validation without calculating extensive molecular properties.
    """
    start_time = datetime.utcnow()
    correlation_id = getattr(request.state, 'correlation_id', str(uuid.uuid4()))

    logger.info(
        "Starting quick molecule validation",
        smiles=validation_request.smiles,
        correlation_id=correlation_id
    )

    try:
        # Use quick validation from mol-adt service
        async with MolADTClient() as mol_adt:
            validation_result = await mol_adt.quick_validate(
                smiles=validation_request.smiles,
                correlation_id=correlation_id
            )

        # Transform response (basic validation only)
        result = MoleculeValidationResult(
            is_valid=validation_result.get("isValid", False),
            errors=validation_result.get("errors"),
            molecular_formula=validation_result.get("molecule", {}).get("molecularFormula"),
            molecular_weight=validation_result.get("molecule", {}).get("molecularWeight")
        )

        # Record metrics
        duration = (datetime.utcnow() - start_time).total_seconds()

        logger.info(
            "Quick molecule validation completed",
            is_valid=result.is_valid,
            duration_seconds=duration,
            correlation_id=correlation_id
        )

        return result

    except Exception as e:
        duration = (datetime.utcnow() - start_time).total_seconds()

        logger.error(
            "Quick molecule validation failed",
            error=str(e),
            smiles=validation_request.smiles,
            duration_seconds=duration,
            correlation_id=correlation_id
        )

        # For quick validation, return a more lenient error response
        return MoleculeValidationResult(
            is_valid=False,
            errors=[{"errorCode": "VALIDATION_ERROR", "errorMessage": str(e)}]
        )


@router.post("/properties", response_model=dict, summary="Calculate molecular properties")
async def calculate_molecular_properties(
    validation_request: MoleculeValidation,
    request: Request,
    properties: Optional[List[str]] = None
) -> dict:
    """
    Calculate detailed molecular properties using the mol-adt service.

    This endpoint calculates comprehensive molecular descriptors and properties
    for validated molecular structures.
    """
    start_time = datetime.utcnow()
    correlation_id = getattr(request.state, 'correlation_id', str(uuid.uuid4()))

    logger.info(
        "Starting molecular property calculation",
        smiles=validation_request.smiles,
        requested_properties=properties,
        correlation_id=correlation_id
    )

    try:
        async with MolADTClient() as mol_adt:
            properties_result = await mol_adt.calculate_properties(
                smiles=validation_request.smiles,
                properties=properties or [],
                correlation_id=correlation_id
            )

        duration = (datetime.utcnow() - start_time).total_seconds()

        logger.info(
            "Molecular property calculation completed",
            property_count=len(properties_result.get("properties", {})),
            duration_seconds=duration,
            correlation_id=correlation_id
        )

        return properties_result

    except Exception as e:
        duration = (datetime.utcnow() - start_time).total_seconds()

        logger.error(
            "Molecular property calculation failed",
            error=str(e),
            smiles=validation_request.smiles,
            duration_seconds=duration,
            correlation_id=correlation_id
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Molecular property calculation service unavailable: {str(e)}"
        )


@router.get("/samples", response_model=List[dict], summary="Get sample molecules")
async def get_sample_molecules(
    request: Request
) -> List[dict]:
    """
    Retrieve sample molecules from the mol-adt service.

    Returns a list of pre-validated sample molecules that can be used
    for testing and demonstration purposes.
    """
    correlation_id = getattr(request.state, 'correlation_id', str(uuid.uuid4()))

    logger.info("Fetching sample molecules", correlation_id=correlation_id)

    try:
        async with MolADTClient() as mol_adt:
            samples = await mol_adt.get_sample_molecules(correlation_id=correlation_id)

        logger.info(
            "Sample molecules fetched",
            sample_count=len(samples) if isinstance(samples, list) else 0,
            correlation_id=correlation_id
        )

        return samples

    except Exception as e:
        logger.error(
            "Failed to fetch sample molecules",
            error=str(e),
            correlation_id=correlation_id
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Sample molecules service unavailable: {str(e)}"
        )


@router.get("/samples/{molecule_name}", response_model=dict, summary="Get specific sample molecule")
async def get_sample_molecule(
    molecule_name: str,
    request: Request
) -> dict:
    """
    Retrieve a specific sample molecule by name from the mol-adt service.
    """
    correlation_id = getattr(request.state, 'correlation_id', str(uuid.uuid4()))

    logger.info(
        "Fetching sample molecule",
        molecule_name=molecule_name,
        correlation_id=correlation_id
    )

    try:
        async with MolADTClient() as mol_adt:
            sample = await mol_adt.get_sample_molecule(
                molecule_name=molecule_name,
                correlation_id=correlation_id
            )

        logger.info(
            "Sample molecule fetched",
            molecule_name=molecule_name,
            correlation_id=correlation_id
        )

        return sample

    except Exception as e:
        logger.error(
            "Failed to fetch sample molecule",
            molecule_name=molecule_name,
            error=str(e),
            correlation_id=correlation_id
        )

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sample molecule '{molecule_name}' not found or service unavailable: {str(e)}"
        )


# TODO: Add authenticated endpoints for user molecules
# These will be implemented in Phase 4 when authentication is added

# @router.post("/", response_model=MoleculeRead, summary="Create and store molecule")
# async def create_molecule(
#     molecule: MoleculeCreate,
#     request: Request,
#     db: AsyncSession = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ) -> MoleculeRead:
#     """Create and store a validated molecule."""
#     pass

# @router.get("/", response_model=List[MoleculeRead], summary="List user molecules")
# async def list_user_molecules(
#     request: Request,
#     db: AsyncSession = Depends(get_db),
#     current_user: User = Depends(get_current_user),
#     skip: int = 0,
#     limit: int = 100
# ) -> List[MoleculeRead]:
#     """List molecules created by the current user."""
#     pass

# @router.get("/{molecule_id}", response_model=MoleculeRead, summary="Get molecule by ID")
# async def get_molecule(
#     molecule_id: uuid.UUID,
#     request: Request,
#     db: AsyncSession = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ) -> MoleculeRead:
#     """Get a specific molecule by ID."""
#     pass