"""Business logic for chemical reaction operations."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from typing import List, Optional, Dict, Any
import structlog
import uuid
from datetime import datetime

from app.models.reaction import (
    ChemicalReaction, ChemicalReactionCreate, ChemicalReactionUpdate,
    ReactionValidationRequest, ReactionStatus, ReactionType
)
from app.models.validation import ValidationResult, ValidationType, ValidationService, ValidationStatus

logger = structlog.get_logger()


class ReactionService:
    """Service for chemical reaction operations and database interactions."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_reaction(
        self,
        reaction_data: ChemicalReactionCreate,
        user_id: Optional[uuid.UUID],
        correlation_id: Optional[str] = None
    ) -> ChemicalReaction:
        """Create and store a new chemical reaction."""

        logger.info(
            "Creating new chemical reaction",
            user_id=str(user_id) if user_id else None,
            reaction_type=reaction_data.reaction_type,
            reactant_count=len(reaction_data.reactant_smiles),
            product_count=len(reaction_data.product_smiles),
            correlation_id=correlation_id
        )

        # Create reaction record
        reaction = ChemicalReaction(
            name=reaction_data.name,
            description=reaction_data.description,
            reaction_type=reaction_data.reaction_type,
            user_id=user_id,
            status=ReactionStatus.PENDING,
            reactant_ids=reaction_data.reactant_smiles,  # Store SMILES directly for now
            product_ids=reaction_data.product_smiles,
            catalyst_ids=reaction_data.catalyst_smiles,
            temperature=reaction_data.temperature,
            pressure=reaction_data.pressure,
            solvent=reaction_data.solvent,
            ph=reaction_data.ph,
            reaction_time=reaction_data.reaction_time,
            conditions_details=reaction_data.conditions_details,
            yield_percentage=reaction_data.yield_percentage,
            selectivity=reaction_data.selectivity,
            conversion=reaction_data.conversion,
            notes=reaction_data.notes
        )

        self.db.add(reaction)
        await self.db.commit()
        await self.db.refresh(reaction)

        logger.info(
            "Chemical reaction created",
            reaction_id=str(reaction.id),
            user_id=str(user_id) if user_id else None,
            correlation_id=correlation_id
        )

        return reaction

    async def create_reaction_from_validation_request(
        self,
        validation_request: ReactionValidationRequest,
        user_id: Optional[uuid.UUID],
        correlation_id: Optional[str] = None
    ) -> ChemicalReaction:
        """Create a reaction from a validation request."""

        reaction_data = ChemicalReactionCreate(
            name=validation_request.name,
            description=validation_request.description,
            reaction_type=validation_request.reaction_type,
            reactant_smiles=validation_request.reactant_smiles,
            product_smiles=validation_request.product_smiles,
            catalyst_smiles=validation_request.catalyst_smiles,
            temperature=validation_request.temperature,
            pressure=validation_request.pressure,
            solvent=validation_request.solvent,
            ph=validation_request.ph,
            reaction_time=validation_request.reaction_time,
            conditions_details=validation_request.conditions_details
        )

        return await self.create_reaction(reaction_data, user_id, correlation_id)

    async def get_reaction_by_id(
        self,
        reaction_id: uuid.UUID,
        user_id: Optional[uuid.UUID] = None
    ) -> Optional[ChemicalReaction]:
        """Retrieve a reaction by ID, optionally filtered by user."""

        query = select(ChemicalReaction).where(ChemicalReaction.id == reaction_id)

        if user_id:
            query = query.where(ChemicalReaction.user_id == user_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def list_reactions(
        self,
        user_id: Optional[uuid.UUID] = None,
        skip: int = 0,
        limit: int = 100,
        status_filter: Optional[ReactionStatus] = None,
        reaction_type_filter: Optional[ReactionType] = None
    ) -> List[ChemicalReaction]:
        """List reactions with optional filtering."""

        query = select(ChemicalReaction)

        if user_id:
            query = query.where(ChemicalReaction.user_id == user_id)

        if status_filter:
            query = query.where(ChemicalReaction.status == status_filter)

        if reaction_type_filter:
            query = query.where(ChemicalReaction.reaction_type == reaction_type_filter)

        query = query.offset(skip).limit(limit).order_by(ChemicalReaction.created_at.desc())

        result = await self.db.execute(query)
        return result.scalars().all()

    async def update_reaction(
        self,
        reaction_id: uuid.UUID,
        updates: ChemicalReactionUpdate,
        user_id: Optional[uuid.UUID] = None,
        correlation_id: Optional[str] = None
    ) -> Optional[ChemicalReaction]:
        """Update an existing reaction."""

        reaction = await self.get_reaction_by_id(reaction_id, user_id)
        if not reaction:
            return None

        # Update fields
        update_data = updates.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(reaction, field, value)

        reaction.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(reaction)

        logger.info(
            "Reaction updated",
            reaction_id=str(reaction_id),
            user_id=str(user_id) if user_id else None,
            updated_fields=list(update_data.keys()),
            correlation_id=correlation_id
        )

        return reaction

    async def update_reaction_status(
        self,
        reaction_id: uuid.UUID,
        status: ReactionStatus,
        status_message: Optional[str] = None,
        correlation_id: Optional[str] = None
    ) -> Optional[ChemicalReaction]:
        """Update reaction status and message."""

        reaction = await self.get_reaction_by_id(reaction_id)
        if not reaction:
            return None

        reaction.status = status
        reaction.status_message = status_message
        reaction.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(reaction)

        logger.info(
            "Reaction status updated",
            reaction_id=str(reaction_id),
            old_status=reaction.status,
            new_status=status,
            status_message=status_message,
            correlation_id=correlation_id
        )

        return reaction

    async def update_validation_results(
        self,
        reaction_id: uuid.UUID,
        mol_adt_result: Optional[Dict[str, Any]] = None,
        plutus_result: Optional[Dict[str, Any]] = None,
        validation_errors: Optional[Dict[str, Any]] = None,
        ipfs_hash: Optional[str] = None,
        transaction_hash: Optional[str] = None,
        correlation_id: Optional[str] = None
    ) -> Optional[ChemicalReaction]:
        """Update reaction with validation results."""

        reaction = await self.get_reaction_by_id(reaction_id)
        if not reaction:
            return None

        if mol_adt_result is not None:
            reaction.mol_adt_validation = mol_adt_result

        if plutus_result is not None:
            reaction.plutus_validation = plutus_result

        if validation_errors is not None:
            reaction.validation_errors = validation_errors

        if ipfs_hash is not None:
            reaction.ipfs_hash = ipfs_hash

        if transaction_hash is not None:
            reaction.transaction_hash = transaction_hash

        reaction.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(reaction)

        logger.info(
            "Reaction validation results updated",
            reaction_id=str(reaction_id),
            has_mol_adt=bool(mol_adt_result),
            has_plutus=bool(plutus_result),
            has_errors=bool(validation_errors),
            has_ipfs=bool(ipfs_hash),
            has_transaction=bool(transaction_hash),
            correlation_id=correlation_id
        )

        return reaction

    async def delete_reaction(
        self,
        reaction_id: uuid.UUID,
        user_id: Optional[uuid.UUID] = None,
        correlation_id: Optional[str] = None
    ) -> bool:
        """Delete a reaction."""

        reaction = await self.get_reaction_by_id(reaction_id, user_id)
        if not reaction:
            return False

        await self.db.delete(reaction)
        await self.db.commit()

        logger.info(
            "Reaction deleted",
            reaction_id=str(reaction_id),
            user_id=str(user_id) if user_id else None,
            correlation_id=correlation_id
        )

        return True

    async def search_reactions(
        self,
        user_id: Optional[uuid.UUID] = None,
        query: Optional[str] = None,
        molecular_formula: Optional[str] = None,
        reaction_type: Optional[ReactionType] = None,
        status: Optional[ReactionStatus] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[ChemicalReaction]:
        """Search reactions with various filters."""

        base_query = select(ChemicalReaction)

        if user_id:
            base_query = base_query.where(ChemicalReaction.user_id == user_id)

        if query:
            # Search in name, description, or notes
            search_filter = or_(
                ChemicalReaction.name.ilike(f"%{query}%"),
                ChemicalReaction.description.ilike(f"%{query}%"),
                ChemicalReaction.notes.ilike(f"%{query}%")
            )
            base_query = base_query.where(search_filter)

        if reaction_type:
            base_query = base_query.where(ChemicalReaction.reaction_type == reaction_type)

        if status:
            base_query = base_query.where(ChemicalReaction.status == status)

        base_query = base_query.offset(skip).limit(limit).order_by(ChemicalReaction.created_at.desc())

        result = await self.db.execute(base_query)
        return result.scalars().all()

    async def get_reaction_validation_history(
        self,
        reaction_id: uuid.UUID,
        user_id: Optional[uuid.UUID] = None
    ) -> List[ValidationResult]:
        """Get validation history for a reaction."""

        query = select(ValidationResult).where(ValidationResult.reaction_id == reaction_id)

        if user_id:
            query = query.where(ValidationResult.user_id == user_id)

        query = query.order_by(ValidationResult.created_at.desc())

        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_user_reaction_statistics(
        self,
        user_id: uuid.UUID
    ) -> Dict[str, Any]:
        """Get reaction statistics for a user."""

        from sqlalchemy import func

        # Count reactions by status
        status_query = (
            select(ChemicalReaction.status, func.count(ChemicalReaction.id))
            .where(ChemicalReaction.user_id == user_id)
            .group_by(ChemicalReaction.status)
        )

        status_result = await self.db.execute(status_query)
        status_counts = dict(status_result.fetchall())

        # Count reactions by type
        type_query = (
            select(ChemicalReaction.reaction_type, func.count(ChemicalReaction.id))
            .where(ChemicalReaction.user_id == user_id)
            .group_by(ChemicalReaction.reaction_type)
        )

        type_result = await self.db.execute(type_query)
        type_counts = dict(type_result.fetchall())

        # Get total count
        total_query = select(func.count(ChemicalReaction.id)).where(ChemicalReaction.user_id == user_id)
        total_result = await self.db.execute(total_query)
        total_count = total_result.scalar()

        return {
            "total_reactions": total_count,
            "status_counts": status_counts,
            "type_counts": type_counts
        }