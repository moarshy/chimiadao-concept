"""Business logic for molecular operations."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from typing import List, Optional, Dict, Any
import structlog
import uuid
from datetime import datetime

from app.models.molecule import Molecule, MoleculeCreate, MoleculeUpdate
from app.models.validation import ValidationResult, ValidationResultCreate, ValidationType, ValidationService, ValidationStatus
from app.clients import MolADTClient

logger = structlog.get_logger()


class MoleculeService:
    """Service for molecular operations and database interactions."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_molecule(
        self,
        molecule_data: MoleculeCreate,
        user_id: uuid.UUID,
        correlation_id: Optional[str] = None
    ) -> Molecule:
        """Create and store a new molecule in the database."""

        logger.info(
            "Creating new molecule",
            user_id=str(user_id),
            smiles=molecule_data.smiles,
            correlation_id=correlation_id
        )

        # Create molecule record
        molecule = Molecule(
            name=molecule_data.name,
            smiles=molecule_data.smiles,
            molecular_formula=molecule_data.molecular_formula,
            molecular_weight=molecule_data.molecular_weight,
            inchi=molecule_data.inchi,
            inchi_key=molecule_data.inchi_key,
            user_id=user_id,
            sdf_data=molecule_data.sdf_data,
            mol_block=molecule_data.mol_block
        )

        self.db.add(molecule)
        await self.db.commit()
        await self.db.refresh(molecule)

        logger.info(
            "Molecule created",
            molecule_id=str(molecule.id),
            user_id=str(user_id),
            correlation_id=correlation_id
        )

        return molecule

    async def get_molecule_by_id(
        self,
        molecule_id: uuid.UUID,
        user_id: Optional[uuid.UUID] = None
    ) -> Optional[Molecule]:
        """Retrieve a molecule by ID, optionally filtered by user."""

        query = select(Molecule).where(Molecule.id == molecule_id)

        if user_id:
            query = query.where(Molecule.user_id == user_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_user_molecules(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
        valid_only: bool = False
    ) -> List[Molecule]:
        """Retrieve molecules for a specific user."""

        query = select(Molecule).where(Molecule.user_id == user_id)

        if valid_only:
            query = query.where(Molecule.is_valid == True)

        query = query.offset(skip).limit(limit).order_by(Molecule.created_at.desc())

        result = await self.db.execute(query)
        return result.scalars().all()

    async def update_molecule(
        self,
        molecule_id: uuid.UUID,
        updates: MoleculeUpdate,
        user_id: uuid.UUID,
        correlation_id: Optional[str] = None
    ) -> Optional[Molecule]:
        """Update an existing molecule."""

        molecule = await self.get_molecule_by_id(molecule_id, user_id)
        if not molecule:
            return None

        # Update fields
        update_data = updates.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(molecule, field, value)

        molecule.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(molecule)

        logger.info(
            "Molecule updated",
            molecule_id=str(molecule_id),
            user_id=str(user_id),
            updated_fields=list(update_data.keys()),
            correlation_id=correlation_id
        )

        return molecule

    async def delete_molecule(
        self,
        molecule_id: uuid.UUID,
        user_id: uuid.UUID,
        correlation_id: Optional[str] = None
    ) -> bool:
        """Delete a molecule."""

        molecule = await self.get_molecule_by_id(molecule_id, user_id)
        if not molecule:
            return False

        await self.db.delete(molecule)
        await self.db.commit()

        logger.info(
            "Molecule deleted",
            molecule_id=str(molecule_id),
            user_id=str(user_id),
            correlation_id=correlation_id
        )

        return True

    async def validate_and_store_molecule(
        self,
        molecule_data: MoleculeCreate,
        user_id: uuid.UUID,
        correlation_id: Optional[str] = None
    ) -> tuple[Molecule, ValidationResult]:
        """Validate a molecule using mol-adt service and store both molecule and validation result."""

        start_time = datetime.utcnow()

        logger.info(
            "Starting molecule validation and storage",
            user_id=str(user_id),
            smiles=molecule_data.smiles,
            correlation_id=correlation_id
        )

        try:
            # Validate using mol-adt service
            async with MolADTClient() as mol_adt:
                validation_result = await mol_adt.validate_molecule(
                    smiles=molecule_data.smiles,
                    sdf_content=molecule_data.sdf_data,
                    correlation_id=correlation_id
                )

            # Create molecule with validation results
            molecule = Molecule(
                name=molecule_data.name,
                smiles=molecule_data.smiles,
                molecular_formula=validation_result.get("molecule", {}).get("molecularFormula") or molecule_data.molecular_formula,
                molecular_weight=validation_result.get("molecule", {}).get("molecularWeight") or molecule_data.molecular_weight,
                inchi=validation_result.get("molecule", {}).get("inchi") or molecule_data.inchi,
                inchi_key=validation_result.get("molecule", {}).get("inchiKey") or molecule_data.inchi_key,
                user_id=user_id,
                properties=validation_result.get("properties"),
                is_valid=validation_result.get("isValid", False),
                validation_errors=validation_result.get("errors"),
                sdf_data=molecule_data.sdf_data,
                mol_block=molecule_data.mol_block
            )

            self.db.add(molecule)
            await self.db.flush()  # Get the ID without committing

            # Create validation record
            validation_record = ValidationResult(
                validation_type=ValidationType.MOLECULE_STRUCTURE,
                service=ValidationService.MOL_ADT,
                status=ValidationStatus.SUCCESS if molecule.is_valid else ValidationStatus.FAILED,
                user_id=user_id,
                molecule_id=molecule.id,
                request_data={
                    "smiles": molecule_data.smiles,
                    "sdf_data": bool(molecule_data.sdf_data)
                },
                response_data=validation_result,
                duration_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                correlation_id=correlation_id,
                completed_at=datetime.utcnow()
            )

            self.db.add(validation_record)
            await self.db.commit()
            await self.db.refresh(molecule)
            await self.db.refresh(validation_record)

            logger.info(
                "Molecule validation and storage completed",
                molecule_id=str(molecule.id),
                validation_id=str(validation_record.id),
                is_valid=molecule.is_valid,
                duration_ms=validation_record.duration_ms,
                correlation_id=correlation_id
            )

            return molecule, validation_record

        except Exception as e:
            await self.db.rollback()

            logger.error(
                "Molecule validation and storage failed",
                error=str(e),
                user_id=str(user_id),
                smiles=molecule_data.smiles,
                correlation_id=correlation_id
            )

            raise

    async def search_molecules(
        self,
        user_id: uuid.UUID,
        query: Optional[str] = None,
        molecular_formula: Optional[str] = None,
        valid_only: bool = True,
        skip: int = 0,
        limit: int = 100
    ) -> List[Molecule]:
        """Search molecules with various filters."""

        base_query = select(Molecule).where(Molecule.user_id == user_id)

        if valid_only:
            base_query = base_query.where(Molecule.is_valid == True)

        if query:
            # Search in name, SMILES, or InChI
            search_filter = or_(
                Molecule.name.ilike(f"%{query}%"),
                Molecule.smiles.ilike(f"%{query}%"),
                Molecule.inchi.ilike(f"%{query}%")
            )
            base_query = base_query.where(search_filter)

        if molecular_formula:
            base_query = base_query.where(Molecule.molecular_formula == molecular_formula)

        base_query = base_query.offset(skip).limit(limit).order_by(Molecule.created_at.desc())

        result = await self.db.execute(base_query)
        return result.scalars().all()

    async def get_molecule_validation_history(
        self,
        molecule_id: uuid.UUID,
        user_id: uuid.UUID
    ) -> List[ValidationResult]:
        """Get validation history for a molecule."""

        query = select(ValidationResult).where(
            and_(
                ValidationResult.molecule_id == molecule_id,
                ValidationResult.user_id == user_id
            )
        ).order_by(ValidationResult.created_at.desc())

        result = await self.db.execute(query)
        return result.scalars().all()