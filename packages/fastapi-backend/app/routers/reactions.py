"""Chemical reaction workflow API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Request
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional, Dict, Any
import structlog
from datetime import datetime
import uuid

from app.database import get_db
from app.models.reaction import (
    ChemicalReactionCreate, ChemicalReactionRead, ChemicalReactionUpdate,
    ReactionValidationRequest, ReactionValidationResponse,
    ChemicalReaction, ReactionStatus
)
from app.services.reaction_service import ReactionService
from app.services.orchestration import ValidationOrchestrator

logger = structlog.get_logger()
router = APIRouter()


@router.post("/validate", response_model=ReactionValidationResponse, summary="Validate chemical reaction")
async def validate_reaction(
    validation_request: ReactionValidationRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> ReactionValidationResponse:
    """
    Validate a chemical reaction using the complete validation pipeline.

    This endpoint orchestrates validation through:
    1. Mol-ADT service for molecular structure validation
    2. Reaction feasibility analysis
    3. Plutus validator for blockchain constraints (if requested)
    4. IPFS storage for complete reaction data

    **Performance**: Designed for <2s response time including all service calls.
    """
    start_time = datetime.utcnow()
    correlation_id = getattr(request.state, 'correlation_id', str(uuid.uuid4()))

    logger.info(
        "Starting reaction validation",
        reactant_count=len(validation_request.reactant_smiles),
        product_count=len(validation_request.product_smiles),
        catalyst_count=len(validation_request.catalyst_smiles),
        validate_feasibility=validation_request.validate_feasibility,
        store_on_blockchain=validation_request.store_on_blockchain,
        correlation_id=correlation_id
    )

    try:
        # Initialize orchestrator
        orchestrator = ValidationOrchestrator(db)

        # Create initial reaction record
        reaction_service = ReactionService(db)
        reaction = await reaction_service.create_reaction_from_validation_request(
            validation_request,
            user_id=None,  # TODO: Get from authentication when implemented
            correlation_id=correlation_id
        )

        # Start background validation process if it's a complex reaction
        if len(validation_request.reactant_smiles) > 3 or len(validation_request.product_smiles) > 3:
            # Use background task for complex reactions
            background_tasks.add_task(
                orchestrator.validate_reaction_async,
                reaction.id,
                validation_request,
                correlation_id
            )

            # Return immediate response for complex reactions
            response = ReactionValidationResponse(
                reaction_id=reaction.id,
                is_valid=False,  # Not yet validated
                status=ReactionStatus.PROCESSING,
                estimated_completion_time=30  # seconds
            )
        else:
            # Perform synchronous validation for simple reactions
            validation_result = await orchestrator.validate_reaction_sync(
                reaction.id,
                validation_request,
                correlation_id
            )

            response = ReactionValidationResponse(
                reaction_id=reaction.id,
                is_valid=validation_result["is_valid"],
                status=validation_result["status"],
                mol_adt_result=validation_result.get("mol_adt_result"),
                plutus_result=validation_result.get("plutus_result"),
                errors=validation_result.get("errors"),
                ipfs_hash=validation_result.get("ipfs_hash")
            )

        # Record metrics
        duration = (datetime.utcnow() - start_time).total_seconds()

        logger.info(
            "Reaction validation initiated",
            reaction_id=str(reaction.id),
            status=response.status,
            duration_seconds=duration,
            correlation_id=correlation_id
        )

        return response

    except Exception as e:
        duration = (datetime.utcnow() - start_time).total_seconds()

        logger.error(
            "Reaction validation failed",
            error=str(e),
            duration_seconds=duration,
            correlation_id=correlation_id
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Reaction validation service unavailable: {str(e)}"
        )


@router.post("/analyze", response_model=dict, summary="Analyze reaction feasibility")
async def analyze_reaction_feasibility(
    validation_request: ReactionValidationRequest,
    request: Request
) -> dict:
    """
    Analyze chemical reaction feasibility using mol-adt service.

    This endpoint focuses specifically on reaction analysis without
    blockchain validation or storage operations.
    """
    start_time = datetime.utcnow()
    correlation_id = getattr(request.state, 'correlation_id', str(uuid.uuid4()))

    logger.info(
        "Starting reaction feasibility analysis",
        reactant_count=len(validation_request.reactant_smiles),
        product_count=len(validation_request.product_smiles),
        correlation_id=correlation_id
    )

    try:
        from app.clients import MolADTClient

        async with MolADTClient() as mol_adt:
            analysis_result = await mol_adt.analyze_reaction(
                reactant_smiles=validation_request.reactant_smiles,
                product_smiles=validation_request.product_smiles,
                catalyst_smiles=validation_request.catalyst_smiles,
                conditions=validation_request.conditions_details,
                correlation_id=correlation_id
            )

        duration = (datetime.utcnow() - start_time).total_seconds()

        logger.info(
            "Reaction feasibility analysis completed",
            is_feasible=analysis_result.get("isFeasible", False),
            duration_seconds=duration,
            correlation_id=correlation_id
        )

        return analysis_result

    except Exception as e:
        duration = (datetime.utcnow() - start_time).total_seconds()

        logger.error(
            "Reaction feasibility analysis failed",
            error=str(e),
            duration_seconds=duration,
            correlation_id=correlation_id
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Reaction analysis service unavailable: {str(e)}"
        )


@router.get("/{reaction_id}/status", response_model=dict, summary="Get reaction validation status")
async def get_reaction_status(
    reaction_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> dict:
    """
    Get the current status of a reaction validation.

    Useful for polling the status of reactions that are being processed
    in the background.
    """
    correlation_id = getattr(request.state, 'correlation_id', str(uuid.uuid4()))

    logger.info(
        "Fetching reaction status",
        reaction_id=str(reaction_id),
        correlation_id=correlation_id
    )

    reaction_service = ReactionService(db)
    reaction = await reaction_service.get_reaction_by_id(reaction_id)

    if not reaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Reaction {reaction_id} not found"
        )

    # Get latest validation results
    validation_results = await reaction_service.get_reaction_validation_history(reaction_id)

    status_response = {
        "reaction_id": str(reaction.id),
        "status": reaction.status,
        "status_message": reaction.status_message,
        "created_at": reaction.created_at.isoformat(),
        "updated_at": reaction.updated_at.isoformat(),
        "mol_adt_validation": reaction.mol_adt_validation,
        "plutus_validation": reaction.plutus_validation,
        "validation_errors": reaction.validation_errors,
        "ipfs_hash": reaction.ipfs_hash,
        "transaction_hash": reaction.transaction_hash,
        "validation_count": len(validation_results)
    }

    logger.info(
        "Reaction status fetched",
        reaction_id=str(reaction_id),
        status=reaction.status,
        correlation_id=correlation_id
    )

    return status_response


@router.get("/", response_model=List[ChemicalReactionRead], summary="List reactions")
async def list_reactions(
    request: Request,
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[ReactionStatus] = None
) -> List[ChemicalReactionRead]:
    """
    List chemical reactions with optional filtering.

    **Note**: Currently returns all reactions. User filtering will be added
    when authentication is implemented in Phase 4.
    """
    correlation_id = getattr(request.state, 'correlation_id', str(uuid.uuid4()))

    logger.info(
        "Listing reactions",
        skip=skip,
        limit=limit,
        status_filter=status_filter,
        correlation_id=correlation_id
    )

    reaction_service = ReactionService(db)
    reactions = await reaction_service.list_reactions(
        user_id=None,  # TODO: Get from authentication
        skip=skip,
        limit=limit,
        status_filter=status_filter
    )

    logger.info(
        "Reactions listed",
        reaction_count=len(reactions),
        correlation_id=correlation_id
    )

    return reactions


@router.get("/{reaction_id}", response_model=ChemicalReactionRead, summary="Get reaction by ID")
async def get_reaction(
    reaction_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> ChemicalReactionRead:
    """Get detailed information about a specific reaction."""

    correlation_id = getattr(request.state, 'correlation_id', str(uuid.uuid4()))

    logger.info(
        "Fetching reaction details",
        reaction_id=str(reaction_id),
        correlation_id=correlation_id
    )

    reaction_service = ReactionService(db)
    reaction = await reaction_service.get_reaction_by_id(reaction_id)

    if not reaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Reaction {reaction_id} not found"
        )

    logger.info(
        "Reaction details fetched",
        reaction_id=str(reaction_id),
        status=reaction.status,
        correlation_id=correlation_id
    )

    return reaction


# TODO: Add authenticated endpoints for user reactions
# These will be implemented in Phase 4 when authentication is added

# @router.post("/", response_model=ChemicalReactionRead, summary="Create reaction")
# async def create_reaction(
#     reaction: ChemicalReactionCreate,
#     request: Request,
#     db: AsyncSession = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ) -> ChemicalReactionRead:
#     """Create a new chemical reaction."""
#     pass

# @router.put("/{reaction_id}", response_model=ChemicalReactionRead, summary="Update reaction")
# async def update_reaction(
#     reaction_id: uuid.UUID,
#     updates: ChemicalReactionUpdate,
#     request: Request,
#     db: AsyncSession = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ) -> ChemicalReactionRead:
#     """Update an existing reaction."""
#     pass

# @router.delete("/{reaction_id}", summary="Delete reaction")
# async def delete_reaction(
#     reaction_id: uuid.UUID,
#     request: Request,
#     db: AsyncSession = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ):
#     """Delete a reaction."""
#     pass