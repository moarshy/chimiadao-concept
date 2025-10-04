"""Comprehensive database operations service with async SQLModel."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc, asc, update, delete, Integer
from sqlalchemy.orm import selectinload, joinedload
from typing import List, Optional, Dict, Any, Union, Tuple
import structlog
import uuid
from datetime import datetime, timedelta
from contextlib import asynccontextmanager

from app.database import get_session_factory
from app.models.user import User, UserCreate, UserUpdate
from app.models.molecule import Molecule, MoleculeCreate, MoleculeUpdate
from app.models.reaction import ChemicalReaction, ChemicalReactionCreate, ChemicalReactionUpdate, ReactionStatus, ReactionType
from app.models.validation import ValidationResult, ValidationType, ValidationService, ValidationStatus

logger = structlog.get_logger()


class DatabaseError(Exception):
    """Custom exception for database operations."""
    def __init__(self, message: str, operation: str, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.operation = operation
        self.details = details or {}
        super().__init__(message)


class DatabaseService:
    """Comprehensive database operations service with transaction management."""

    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self._session_factory = get_session_factory() if not db else None

    @asynccontextmanager
    async def get_session(self):
        """Get database session with proper cleanup."""
        if self.db:
            yield self.db
        else:
            async with self._session_factory() as session:
                try:
                    yield session
                finally:
                    await session.close()

    @asynccontextmanager
    async def transaction(self):
        """Database transaction context manager."""
        async with self.get_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    # User Operations
    async def create_user(
        self,
        user_data: UserCreate,
        correlation_id: Optional[str] = None
    ) -> User:
        """Create a new user with proper validation."""

        logger.info(
            "Creating new user",
            email=user_data.email,
            username=user_data.username,
            correlation_id=correlation_id
        )

        async with self.transaction() as session:
            # Check for existing email
            existing_email = await session.execute(
                select(User).where(User.email == user_data.email)
            )
            if existing_email.scalar_one_or_none():
                raise DatabaseError(
                    message=f"User with email {user_data.email} already exists",
                    operation="create_user",
                    details={"email": user_data.email}
                )

            # Check for existing username
            existing_username = await session.execute(
                select(User).where(User.username == user_data.username)
            )
            if existing_username.scalar_one_or_none():
                raise DatabaseError(
                    message=f"User with username {user_data.username} already exists",
                    operation="create_user",
                    details={"username": user_data.username}
                )

            # Create user (password should be hashed by caller)
            user = User(
                email=user_data.email,
                username=user_data.username,
                first_name=user_data.first_name,
                last_name=user_data.last_name,
                hashed_password=user_data.password,  # Assume this is already hashed
                is_active=True,
                is_verified=False
            )

            session.add(user)
            await session.flush()
            await session.refresh(user)

            logger.info(
                "User created successfully",
                user_id=str(user.id),
                email=user.email,
                correlation_id=correlation_id
            )

            return user

    async def get_user_by_id(
        self,
        user_id: uuid.UUID,
        include_stats: bool = False
    ) -> Optional[User]:
        """Get user by ID with optional statistics."""

        async with self.get_session() as session:
            query = select(User).where(User.id == user_id)

            result = await session.execute(query)
            user = result.scalar_one_or_none()

            if user and include_stats:
                # Add user statistics
                user_stats = await self.get_user_statistics(user_id, session)
                user.stats = user_stats  # type: ignore

            return user

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email address."""

        async with self.get_session() as session:
            result = await session.execute(
                select(User).where(User.email == email)
            )
            return result.scalar_one_or_none()

    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""

        async with self.get_session() as session:
            result = await session.execute(
                select(User).where(User.username == username)
            )
            return result.scalar_one_or_none()

    async def update_user(
        self,
        user_id: uuid.UUID,
        updates: UserUpdate,
        correlation_id: Optional[str] = None
    ) -> Optional[User]:
        """Update user with validation for unique fields."""

        logger.info(
            "Updating user",
            user_id=str(user_id),
            correlation_id=correlation_id
        )

        async with self.transaction() as session:
            # Get existing user
            user = await session.get(User, user_id)
            if not user:
                return None

            # Validate unique fields if they're being updated
            update_data = updates.dict(exclude_unset=True)

            if 'email' in update_data and update_data['email'] != user.email:
                existing = await session.execute(
                    select(User).where(
                        and_(User.email == update_data['email'], User.id != user_id)
                    )
                )
                if existing.scalar_one_or_none():
                    raise DatabaseError(
                        message=f"Email {update_data['email']} already exists",
                        operation="update_user",
                        details={"email": update_data['email']}
                    )

            if 'username' in update_data and update_data['username'] != user.username:
                existing = await session.execute(
                    select(User).where(
                        and_(User.username == update_data['username'], User.id != user_id)
                    )
                )
                if existing.scalar_one_or_none():
                    raise DatabaseError(
                        message=f"Username {update_data['username']} already exists",
                        operation="update_user",
                        details={"username": update_data['username']}
                    )

            # Apply updates
            for field, value in update_data.items():
                setattr(user, field, value)

            user.updated_at = datetime.utcnow()

            await session.flush()
            await session.refresh(user)

            logger.info(
                "User updated successfully",
                user_id=str(user_id),
                updated_fields=list(update_data.keys()),
                correlation_id=correlation_id
            )

            return user

    async def update_user_last_login(self, user_id: uuid.UUID) -> bool:
        """Update user's last login timestamp."""

        async with self.transaction() as session:
            result = await session.execute(
                update(User)
                .where(User.id == user_id)
                .values(last_login=datetime.utcnow())
            )
            return result.rowcount > 0

    # Molecule Operations with Advanced Querying
    async def create_molecule_with_validation(
        self,
        molecule_data: MoleculeCreate,
        user_id: uuid.UUID,
        validation_results: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> Molecule:
        """Create molecule with validation results in a single transaction."""

        logger.info(
            "Creating molecule with validation results",
            user_id=str(user_id),
            smiles=molecule_data.smiles,
            is_valid=validation_results.get('is_valid', False),
            correlation_id=correlation_id
        )

        async with self.transaction() as session:
            molecule = Molecule(
                name=molecule_data.name,
                smiles=molecule_data.smiles,
                molecular_formula=molecule_data.molecular_formula,
                molecular_weight=molecule_data.molecular_weight,
                inchi=molecule_data.inchi,
                inchi_key=molecule_data.inchi_key,
                user_id=user_id,
                properties=validation_results.get('properties'),
                is_valid=validation_results.get('is_valid', False),
                validation_errors=validation_results.get('errors'),
                sdf_data=molecule_data.sdf_data,
                mol_block=molecule_data.mol_block
            )

            session.add(molecule)
            await session.flush()

            logger.info(
                "Molecule created with validation",
                molecule_id=str(molecule.id),
                is_valid=molecule.is_valid,
                correlation_id=correlation_id
            )

            return molecule

    async def search_molecules_advanced(
        self,
        user_id: Optional[uuid.UUID] = None,
        search_query: Optional[str] = None,
        molecular_formula: Optional[str] = None,
        molecular_weight_range: Optional[Tuple[float, float]] = None,
        is_valid: Optional[bool] = None,
        has_properties: Optional[bool] = None,
        created_after: Optional[datetime] = None,
        created_before: Optional[datetime] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        skip: int = 0,
        limit: int = 100
    ) -> Tuple[List[Molecule], int]:
        """Advanced molecule search with multiple filters and sorting."""

        async with self.get_session() as session:
            # Base query
            query = select(Molecule)
            count_query = select(func.count(Molecule.id))

            # Apply filters
            conditions = []

            if user_id:
                conditions.append(Molecule.user_id == user_id)

            if search_query:
                search_conditions = or_(
                    Molecule.name.ilike(f"%{search_query}%"),
                    Molecule.smiles.ilike(f"%{search_query}%"),
                    Molecule.inchi.ilike(f"%{search_query}%"),
                    Molecule.molecular_formula.ilike(f"%{search_query}%")
                )
                conditions.append(search_conditions)

            if molecular_formula:
                conditions.append(Molecule.molecular_formula == molecular_formula)

            if molecular_weight_range:
                min_weight, max_weight = molecular_weight_range
                conditions.append(
                    and_(
                        Molecule.molecular_weight >= min_weight,
                        Molecule.molecular_weight <= max_weight
                    )
                )

            if is_valid is not None:
                conditions.append(Molecule.is_valid == is_valid)

            if has_properties is not None:
                if has_properties:
                    conditions.append(Molecule.properties.is_not(None))
                else:
                    conditions.append(Molecule.properties.is_(None))

            if created_after:
                conditions.append(Molecule.created_at >= created_after)

            if created_before:
                conditions.append(Molecule.created_at <= created_before)

            # Apply all conditions
            if conditions:
                query = query.where(and_(*conditions))
                count_query = count_query.where(and_(*conditions))

            # Get total count
            total_result = await session.execute(count_query)
            total_count = total_result.scalar()

            # Apply sorting
            sort_column = getattr(Molecule, sort_by, Molecule.created_at)
            if sort_order.lower() == "asc":
                query = query.order_by(asc(sort_column))
            else:
                query = query.order_by(desc(sort_column))

            # Apply pagination
            query = query.offset(skip).limit(limit)

            # Execute query
            result = await session.execute(query)
            molecules = result.scalars().all()

            return molecules, total_count

    async def get_molecules_with_validation_history(
        self,
        user_id: uuid.UUID,
        molecule_ids: Optional[List[uuid.UUID]] = None,
        limit: int = 100
    ) -> List[Molecule]:
        """Get molecules with their complete validation history."""

        async with self.get_session() as session:
            query = (
                select(Molecule)
                .options(selectinload(Molecule.validation_results))
                .where(Molecule.user_id == user_id)
            )

            if molecule_ids:
                query = query.where(Molecule.id.in_(molecule_ids))

            query = query.order_by(desc(Molecule.created_at)).limit(limit)

            result = await session.execute(query)
            return result.scalars().all()

    # Chemical Reaction Operations with Complex Queries
    async def create_reaction_with_molecules(
        self,
        reaction_data: ChemicalReactionCreate,
        user_id: Optional[uuid.UUID],
        reactant_molecules: List[Molecule],
        product_molecules: List[Molecule],
        catalyst_molecules: List[Molecule] = None,
        correlation_id: Optional[str] = None
    ) -> ChemicalReaction:
        """Create reaction with associated molecule references."""

        logger.info(
            "Creating reaction with molecule associations",
            user_id=str(user_id) if user_id else None,
            reactant_count=len(reactant_molecules),
            product_count=len(product_molecules),
            catalyst_count=len(catalyst_molecules or []),
            correlation_id=correlation_id
        )

        async with self.transaction() as session:
            reaction = ChemicalReaction(
                name=reaction_data.name,
                description=reaction_data.description,
                reaction_type=reaction_data.reaction_type,
                user_id=user_id,
                status=ReactionStatus.PENDING,
                reactant_ids=[str(m.id) for m in reactant_molecules],
                product_ids=[str(m.id) for m in product_molecules],
                catalyst_ids=[str(m.id) for m in (catalyst_molecules or [])],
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

            session.add(reaction)
            await session.flush()

            logger.info(
                "Reaction created with molecule associations",
                reaction_id=str(reaction.id),
                correlation_id=correlation_id
            )

            return reaction

    async def get_reactions_with_analysis(
        self,
        user_id: Optional[uuid.UUID] = None,
        status_filter: Optional[ReactionStatus] = None,
        reaction_type_filter: Optional[ReactionType] = None,
        date_range: Optional[Tuple[datetime, datetime]] = None,
        include_validation_results: bool = True,
        skip: int = 0,
        limit: int = 100
    ) -> Tuple[List[ChemicalReaction], int]:
        """Get reactions with complete analysis and statistics."""

        async with self.get_session() as session:
            # Base queries
            query = select(ChemicalReaction)
            count_query = select(func.count(ChemicalReaction.id))

            # Apply filters
            conditions = []

            if user_id:
                conditions.append(ChemicalReaction.user_id == user_id)

            if status_filter:
                conditions.append(ChemicalReaction.status == status_filter)

            if reaction_type_filter:
                conditions.append(ChemicalReaction.reaction_type == reaction_type_filter)

            if date_range:
                start_date, end_date = date_range
                conditions.append(
                    and_(
                        ChemicalReaction.created_at >= start_date,
                        ChemicalReaction.created_at <= end_date
                    )
                )

            # Apply conditions
            if conditions:
                query = query.where(and_(*conditions))
                count_query = count_query.where(and_(*conditions))

            # Include validation results if requested
            if include_validation_results:
                query = query.options(selectinload(ChemicalReaction.validation_results))

            # Get total count
            total_result = await session.execute(count_query)
            total_count = total_result.scalar()

            # Apply pagination and ordering
            query = (
                query
                .order_by(desc(ChemicalReaction.created_at))
                .offset(skip)
                .limit(limit)
            )

            # Execute query
            result = await session.execute(query)
            reactions = result.scalars().all()

            return reactions, total_count

    # Validation Result Operations
    async def create_validation_result_batch(
        self,
        validation_results: List[Dict[str, Any]],
        correlation_id: Optional[str] = None
    ) -> List[ValidationResult]:
        """Create multiple validation results in a single transaction."""

        logger.info(
            "Creating batch validation results",
            result_count=len(validation_results),
            correlation_id=correlation_id
        )

        async with self.transaction() as session:
            results = []

            for result_data in validation_results:
                validation_result = ValidationResult(**result_data)
                session.add(validation_result)
                results.append(validation_result)

            await session.flush()

            for result in results:
                await session.refresh(result)

            logger.info(
                "Batch validation results created",
                created_count=len(results),
                correlation_id=correlation_id
            )

            return results

    async def get_validation_statistics(
        self,
        user_id: Optional[uuid.UUID] = None,
        date_range: Optional[Tuple[datetime, datetime]] = None
    ) -> Dict[str, Any]:
        """Get comprehensive validation statistics."""

        async with self.get_session() as session:
            # Base conditions
            conditions = []

            if user_id:
                conditions.append(ValidationResult.user_id == user_id)

            if date_range:
                start_date, end_date = date_range
                conditions.append(
                    and_(
                        ValidationResult.created_at >= start_date,
                        ValidationResult.created_at <= end_date
                    )
                )

            base_query = select(ValidationResult)
            if conditions:
                base_query = base_query.where(and_(*conditions))

            # Total validations by status
            status_query = (
                select(ValidationResult.status, func.count(ValidationResult.id))
                .select_from(ValidationResult)
            )
            if conditions:
                status_query = status_query.where(and_(*conditions))
            status_query = status_query.group_by(ValidationResult.status)

            status_result = await session.execute(status_query)
            status_counts = dict(status_result.fetchall())

            # Validations by service
            service_query = (
                select(ValidationResult.service, func.count(ValidationResult.id))
                .select_from(ValidationResult)
            )
            if conditions:
                service_query = service_query.where(and_(*conditions))
            service_query = service_query.group_by(ValidationResult.service)

            service_result = await session.execute(service_query)
            service_counts = dict(service_result.fetchall())

            # Average duration by validation type
            duration_query = (
                select(
                    ValidationResult.validation_type,
                    func.avg(ValidationResult.duration_ms).label('avg_duration')
                )
                .select_from(ValidationResult)
                .where(ValidationResult.duration_ms.is_not(None))
            )
            if conditions:
                duration_query = duration_query.where(and_(*conditions))
            duration_query = duration_query.group_by(ValidationResult.validation_type)

            duration_result = await session.execute(duration_query)
            avg_durations = dict(duration_result.fetchall())

            # Total count
            total_query = select(func.count(ValidationResult.id)).select_from(ValidationResult)
            if conditions:
                total_query = total_query.where(and_(*conditions))

            total_result = await session.execute(total_query)
            total_count = total_result.scalar()

            # Success rate
            success_count = status_counts.get(ValidationStatus.SUCCESS, 0)
            success_rate = (success_count / total_count * 100) if total_count > 0 else 0

            return {
                "total_validations": total_count,
                "status_counts": {status.value: count for status, count in status_counts.items()},
                "service_counts": {service.value: count for service, count in service_counts.items()},
                "average_durations_ms": {vtype.value: float(duration) for vtype, duration in avg_durations.items()},
                "success_rate": round(success_rate, 2),
                "date_range": [d.isoformat() for d in date_range] if date_range else None
            }

    # User Statistics
    async def get_user_statistics(
        self,
        user_id: uuid.UUID,
        session: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get comprehensive user statistics."""

        if session:
            db_session = session
        else:
            db_session = await self.get_session().__aenter__()

        try:
            # Molecule statistics
            molecule_stats = await db_session.execute(
                select(
                    func.count(Molecule.id).label('total'),
                    func.sum(func.cast(Molecule.is_valid, Integer)).label('valid')
                )
                .where(Molecule.user_id == user_id)
            )
            mol_result = molecule_stats.first()
            total_molecules = mol_result.total or 0
            valid_molecules = mol_result.valid or 0

            # Reaction statistics
            reaction_stats = await db_session.execute(
                select(ChemicalReaction.status, func.count(ChemicalReaction.id))
                .where(ChemicalReaction.user_id == user_id)
                .group_by(ChemicalReaction.status)
            )
            reaction_counts = dict(reaction_stats.fetchall())

            # Recent activity
            recent_activity = await db_session.execute(
                select(ValidationResult.validation_type, func.count(ValidationResult.id))
                .where(
                    and_(
                        ValidationResult.user_id == user_id,
                        ValidationResult.created_at >= datetime.utcnow() - timedelta(days=30)
                    )
                )
                .group_by(ValidationResult.validation_type)
            )
            recent_validations = dict(recent_activity.fetchall())

            return {
                "molecules": {
                    "total": total_molecules,
                    "valid": valid_molecules,
                    "invalid": total_molecules - valid_molecules,
                    "validation_rate": (valid_molecules / total_molecules * 100) if total_molecules > 0 else 0
                },
                "reactions": {
                    "total": sum(reaction_counts.values()),
                    "by_status": {status.value: count for status, count in reaction_counts.items()}
                },
                "recent_activity": {
                    "validations_last_30_days": {vtype.value: count for vtype, count in recent_validations.items()},
                    "total_recent_validations": sum(recent_validations.values())
                }
            }

        finally:
            if not session:
                await db_session.__aexit__(None, None, None)

    # Batch Operations
    async def bulk_update_reaction_status(
        self,
        reaction_ids: List[uuid.UUID],
        status: ReactionStatus,
        status_message: Optional[str] = None,
        correlation_id: Optional[str] = None
    ) -> int:
        """Bulk update reaction statuses."""

        logger.info(
            "Bulk updating reaction statuses",
            reaction_count=len(reaction_ids),
            new_status=status.value,
            correlation_id=correlation_id
        )

        async with self.transaction() as session:
            update_values = {
                "status": status,
                "updated_at": datetime.utcnow()
            }

            if status_message:
                update_values["status_message"] = status_message

            result = await session.execute(
                update(ChemicalReaction)
                .where(ChemicalReaction.id.in_(reaction_ids))
                .values(**update_values)
            )

            updated_count = result.rowcount

            logger.info(
                "Bulk reaction status update completed",
                updated_count=updated_count,
                new_status=status.value,
                correlation_id=correlation_id
            )

            return updated_count

    # Data Cleanup Operations
    async def cleanup_orphaned_validations(
        self,
        older_than_days: int = 30,
        correlation_id: Optional[str] = None
    ) -> int:
        """Clean up orphaned validation results."""

        logger.info(
            "Cleaning up orphaned validation results",
            older_than_days=older_than_days,
            correlation_id=correlation_id
        )

        async with self.transaction() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=older_than_days)

            # Find validation results that are orphaned
            result = await session.execute(
                delete(ValidationResult).where(
                    and_(
                        ValidationResult.created_at < cutoff_date,
                        or_(
                            and_(
                                ValidationResult.molecule_id.is_not(None),
                                ~ValidationResult.molecule_id.in_(select(Molecule.id))
                            ),
                            and_(
                                ValidationResult.reaction_id.is_not(None),
                                ~ValidationResult.reaction_id.in_(select(ChemicalReaction.id))
                            )
                        )
                    )
                )
            )

            deleted_count = result.rowcount

            logger.info(
                "Orphaned validation cleanup completed",
                deleted_count=deleted_count,
                correlation_id=correlation_id
            )

            return deleted_count