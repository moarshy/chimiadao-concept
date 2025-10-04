"""User management service with authentication integration points."""

from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, Dict, Any, List, Tuple
import structlog
import uuid
from datetime import datetime, timedelta
import bcrypt
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.services.database_service import DatabaseService, DatabaseError
from app.models.user import User, UserCreate, UserUpdate, UserRead, UserInDB
from app.config import settings

logger = structlog.get_logger()

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthenticationError(Exception):
    """Authentication-related errors."""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.details = details or {}
        super().__init__(message)


class UserService:
    """Comprehensive user management service with authentication."""

    def __init__(self, db: Optional[AsyncSession] = None):
        self.db_service = DatabaseService(db)

    # Password Management
    def hash_password(self, password: str) -> str:
        """Hash a password for storing."""
        return pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return pwd_context.verify(plain_password, hashed_password)

    # JWT Token Management
    def create_access_token(
        self,
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create JWT access token."""
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)

        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)

        return encoded_jwt

    def create_refresh_token(
        self,
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create JWT refresh token."""
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(days=settings.refresh_token_expire_days)

        to_encode.update({"exp": expire, "type": "refresh"})
        encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)

        return encoded_jwt

    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify and decode JWT token."""
        try:
            payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
            return payload
        except JWTError as e:
            raise AuthenticationError(
                message=f"Invalid token: {str(e)}",
                details={"token_error": str(e)}
            )

    # User Registration and Authentication
    async def register_user(
        self,
        user_data: UserCreate,
        correlation_id: Optional[str] = None
    ) -> UserRead:
        """Register a new user with password hashing."""

        logger.info(
            "Registering new user",
            email=user_data.email,
            username=user_data.username,
            correlation_id=correlation_id
        )

        # Hash the password
        hashed_password = self.hash_password(user_data.password)

        # Create user data with hashed password
        user_create_data = UserCreate(
            email=user_data.email,
            username=user_data.username,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            password=hashed_password  # This will be the hashed password
        )

        try:
            # Create user in database
            user = await self.db_service.create_user(
                user_data=user_create_data,
                correlation_id=correlation_id
            )

            logger.info(
                "User registered successfully",
                user_id=str(user.id),
                email=user.email,
                correlation_id=correlation_id
            )

            # Return public user data
            return UserRead(
                id=user.id,
                email=user.email,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                is_active=user.is_active,
                is_verified=user.is_verified,
                created_at=user.created_at,
                last_login=user.last_login,
                bio=user.bio,
                institution=user.institution,
                research_interests=user.research_interests
            )

        except DatabaseError as e:
            logger.error(
                "User registration failed",
                error=e.message,
                details=e.details,
                correlation_id=correlation_id
            )
            raise AuthenticationError(
                message=f"Registration failed: {e.message}",
                details=e.details
            )

    async def authenticate_user(
        self,
        email: str,
        password: str,
        correlation_id: Optional[str] = None
    ) -> Optional[User]:
        """Authenticate user with email and password."""

        logger.info(
            "Authenticating user",
            email=email,
            correlation_id=correlation_id
        )

        try:
            # Get user by email
            user = await self.db_service.get_user_by_email(email)

            if not user:
                logger.warning(
                    "Authentication failed - user not found",
                    email=email,
                    correlation_id=correlation_id
                )
                return None

            if not user.is_active:
                logger.warning(
                    "Authentication failed - user inactive",
                    email=email,
                    user_id=str(user.id),
                    correlation_id=correlation_id
                )
                return None

            # Verify password
            if not self.verify_password(password, user.hashed_password):
                logger.warning(
                    "Authentication failed - invalid password",
                    email=email,
                    user_id=str(user.id),
                    correlation_id=correlation_id
                )
                return None

            # Update last login
            await self.db_service.update_user_last_login(user.id)

            logger.info(
                "User authenticated successfully",
                user_id=str(user.id),
                email=email,
                correlation_id=correlation_id
            )

            return user

        except Exception as e:
            logger.error(
                "Authentication error",
                email=email,
                error=str(e),
                correlation_id=correlation_id
            )
            return None

    async def login_user(
        self,
        email: str,
        password: str,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Login user and return tokens."""

        # Authenticate user
        user = await self.authenticate_user(
            email=email,
            password=password,
            correlation_id=correlation_id
        )

        if not user:
            raise AuthenticationError(
                message="Invalid credentials",
                details={"email": email}
            )

        # Create tokens
        token_data = {
            "sub": str(user.id),
            "email": user.email,
            "username": user.username
        }

        access_token = self.create_access_token(data=token_data)
        refresh_token = self.create_refresh_token(data=token_data)

        # Get user statistics
        user_stats = await self.db_service.get_user_statistics(user.id)

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,  # seconds
            "user": {
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "is_verified": user.is_verified,
                "bio": user.bio,
                "institution": user.institution,
                "research_interests": user.research_interests,
                "created_at": user.created_at.isoformat(),
                "last_login": user.last_login.isoformat() if user.last_login else None,
                "statistics": user_stats
            }
        }

    async def refresh_access_token(
        self,
        refresh_token: str,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Refresh access token using refresh token."""

        logger.info(
            "Refreshing access token",
            correlation_id=correlation_id
        )

        try:
            # Verify refresh token
            payload = self.verify_token(refresh_token)

            if payload.get("type") != "refresh":
                raise AuthenticationError(
                    message="Invalid refresh token type",
                    details={"token_type": payload.get("type")}
                )

            user_id = payload.get("sub")
            if not user_id:
                raise AuthenticationError(
                    message="Invalid refresh token payload",
                    details={"payload": payload}
                )

            # Get user from database
            user = await self.db_service.get_user_by_id(uuid.UUID(user_id))
            if not user or not user.is_active:
                raise AuthenticationError(
                    message="User not found or inactive",
                    details={"user_id": user_id}
                )

            # Create new access token
            token_data = {
                "sub": str(user.id),
                "email": user.email,
                "username": user.username
            }

            new_access_token = self.create_access_token(data=token_data)

            logger.info(
                "Access token refreshed successfully",
                user_id=str(user.id),
                correlation_id=correlation_id
            )

            return {
                "access_token": new_access_token,
                "token_type": "bearer",
                "expires_in": settings.access_token_expire_minutes * 60
            }

        except AuthenticationError:
            raise
        except Exception as e:
            logger.error(
                "Token refresh failed",
                error=str(e),
                correlation_id=correlation_id
            )
            raise AuthenticationError(
                message=f"Token refresh failed: {str(e)}",
                details={"error": str(e)}
            )

    async def get_current_user_from_token(
        self,
        token: str,
        correlation_id: Optional[str] = None
    ) -> Optional[User]:
        """Get current user from JWT token."""

        try:
            # Verify token
            payload = self.verify_token(token)

            user_id = payload.get("sub")
            if not user_id:
                return None

            # Get user from database
            user = await self.db_service.get_user_by_id(uuid.UUID(user_id))

            if not user or not user.is_active:
                return None

            return user

        except AuthenticationError:
            logger.warning(
                "Invalid token provided",
                correlation_id=correlation_id
            )
            return None
        except Exception as e:
            logger.error(
                "Error getting user from token",
                error=str(e),
                correlation_id=correlation_id
            )
            return None

    # User Profile Management
    async def get_user_profile(
        self,
        user_id: uuid.UUID,
        include_statistics: bool = True,
        correlation_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Get comprehensive user profile."""

        logger.info(
            "Getting user profile",
            user_id=str(user_id),
            include_statistics=include_statistics,
            correlation_id=correlation_id
        )

        user = await self.db_service.get_user_by_id(user_id, include_stats=include_statistics)

        if not user:
            return None

        profile = {
            "id": str(user.id),
            "email": user.email,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "bio": user.bio,
            "institution": user.institution,
            "research_interests": user.research_interests,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
            "created_at": user.created_at.isoformat(),
            "last_login": user.last_login.isoformat() if user.last_login else None
        }

        if include_statistics and hasattr(user, 'stats'):
            profile["statistics"] = user.stats

        return profile

    async def update_user_profile(
        self,
        user_id: uuid.UUID,
        updates: UserUpdate,
        correlation_id: Optional[str] = None
    ) -> Optional[UserRead]:
        """Update user profile."""

        logger.info(
            "Updating user profile",
            user_id=str(user_id),
            correlation_id=correlation_id
        )

        try:
            updated_user = await self.db_service.update_user(
                user_id=user_id,
                updates=updates,
                correlation_id=correlation_id
            )

            if not updated_user:
                return None

            return UserRead(
                id=updated_user.id,
                email=updated_user.email,
                username=updated_user.username,
                first_name=updated_user.first_name,
                last_name=updated_user.last_name,
                is_active=updated_user.is_active,
                is_verified=updated_user.is_verified,
                created_at=updated_user.created_at,
                last_login=updated_user.last_login,
                bio=updated_user.bio,
                institution=updated_user.institution,
                research_interests=updated_user.research_interests
            )

        except DatabaseError as e:
            logger.error(
                "User profile update failed",
                user_id=str(user_id),
                error=e.message,
                correlation_id=correlation_id
            )
            raise AuthenticationError(
                message=f"Profile update failed: {e.message}",
                details=e.details
            )

    async def change_password(
        self,
        user_id: uuid.UUID,
        current_password: str,
        new_password: str,
        correlation_id: Optional[str] = None
    ) -> bool:
        """Change user password with current password verification."""

        logger.info(
            "Changing user password",
            user_id=str(user_id),
            correlation_id=correlation_id
        )

        # Get current user
        user = await self.db_service.get_user_by_id(user_id)
        if not user:
            raise AuthenticationError(
                message="User not found",
                details={"user_id": str(user_id)}
            )

        # Verify current password
        if not self.verify_password(current_password, user.hashed_password):
            raise AuthenticationError(
                message="Current password is incorrect",
                details={"user_id": str(user_id)}
            )

        # Hash new password
        new_hashed_password = self.hash_password(new_password)

        # Update user with new password
        updates = UserUpdate(password=new_hashed_password)  # Assuming we add password field
        # Note: This would require adding password field to UserUpdate model

        try:
            # For now, we'll update directly through the database service
            # In a real implementation, you'd want to add this to the UserUpdate model
            async with self.db_service.transaction() as session:
                user.hashed_password = new_hashed_password
                user.updated_at = datetime.utcnow()
                await session.flush()

            logger.info(
                "Password changed successfully",
                user_id=str(user_id),
                correlation_id=correlation_id
            )

            return True

        except Exception as e:
            logger.error(
                "Password change failed",
                user_id=str(user_id),
                error=str(e),
                correlation_id=correlation_id
            )
            raise AuthenticationError(
                message=f"Password change failed: {str(e)}",
                details={"error": str(e)}
            )

    # User Search and Management (Admin functions)
    async def search_users(
        self,
        query: Optional[str] = None,
        institution: Optional[str] = None,
        is_active: Optional[bool] = None,
        is_verified: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100,
        correlation_id: Optional[str] = None
    ) -> Tuple[List[UserRead], int]:
        """Search users with filters (admin function)."""

        logger.info(
            "Searching users",
            query=query,
            institution=institution,
            is_active=is_active,
            is_verified=is_verified,
            skip=skip,
            limit=limit,
            correlation_id=correlation_id
        )

        # This would require implementing user search in DatabaseService
        # For now, return empty results
        return [], 0

    async def get_user_statistics_summary(
        self,
        user_id: uuid.UUID,
        date_range: Optional[Tuple[datetime, datetime]] = None,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get comprehensive user statistics."""

        user_stats = await self.db_service.get_user_statistics(user_id)

        # Add validation statistics if date range provided
        if date_range:
            validation_stats = await self.db_service.get_validation_statistics(
                user_id=user_id,
                date_range=date_range
            )
            user_stats["validation_statistics"] = validation_stats

        return user_stats

    async def deactivate_user(
        self,
        user_id: uuid.UUID,
        correlation_id: Optional[str] = None
    ) -> bool:
        """Deactivate a user account."""

        logger.info(
            "Deactivating user",
            user_id=str(user_id),
            correlation_id=correlation_id
        )

        updates = UserUpdate(is_active=False)
        updated_user = await self.db_service.update_user(
            user_id=user_id,
            updates=updates,
            correlation_id=correlation_id
        )

        success = updated_user is not None and not updated_user.is_active

        if success:
            logger.info(
                "User deactivated successfully",
                user_id=str(user_id),
                correlation_id=correlation_id
            )

        return success

    async def update_user_by_id(self, user_id: uuid.UUID, update_data: dict) -> Optional[User]:
        """Update user by ID with provided data."""
        user_update = UserUpdate(**update_data)
        return await self.db_service.update_user_by_id(user_id, user_update)

    async def reactivate_user(self, user_id: uuid.UUID) -> Optional[User]:
        """Reactivate a deactivated user."""
        update_data = UserUpdate(is_active=True)
        return await self.db_service.update_user_by_id(user_id, update_data)

    async def create_user(
        self,
        email: str,
        hashed_password: str,
        full_name: str,
        organization: Optional[str] = None,
        research_interests: Optional[str] = None
    ) -> User:
        """Create a new user with provided data."""
        user_create_data = UserCreate(
            email=email,
            username=email.split('@')[0],  # Use email prefix as username
            hashed_password=hashed_password,
            first_name=full_name.split()[0] if full_name.split() else full_name,
            last_name=' '.join(full_name.split()[1:]) if len(full_name.split()) > 1 else '',
            institution=organization,
            research_interests=research_interests
        )

        user = await self.db_service.create_user(user_data=user_create_data)
        return user

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email address."""
        return await self.db_service.get_user_by_email(email)

    async def get_user_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        """Get user by ID."""
        return await self.db_service.get_user_by_id(user_id)

    async def update_last_login(self, user_id: uuid.UUID) -> None:
        """Update user's last login timestamp."""
        await self.db_service.update_user_last_login(user_id)

    async def update_user_password(self, user_id: uuid.UUID, new_hashed_password: str) -> None:
        """Update user's password."""
        user_update = UserUpdate(hashed_password=new_hashed_password)
        await self.db_service.update_user_by_id(user_id, user_update)

    async def verify_user_email(
        self,
        user_id: uuid.UUID,
        correlation_id: Optional[str] = None
    ) -> bool:
        """Mark user email as verified."""

        logger.info(
            "Verifying user email",
            user_id=str(user_id),
            correlation_id=correlation_id
        )

        updates = UserUpdate(is_verified=True)
        updated_user = await self.db_service.update_user(
            user_id=user_id,
            updates=updates,
            correlation_id=correlation_id
        )

        success = updated_user is not None and updated_user.is_verified

        if success:
            logger.info(
                "User email verified successfully",
                user_id=str(user_id),
                correlation_id=correlation_id
            )

        return success

    async def update_user_by_id(self, user_id: uuid.UUID, update_data: dict) -> Optional[User]:
        """Update user by ID with provided data."""
        user_update = UserUpdate(**update_data)
        return await self.db_service.update_user_by_id(user_id, user_update)

    async def reactivate_user(self, user_id: uuid.UUID) -> Optional[User]:
        """Reactivate a deactivated user."""
        update_data = UserUpdate(is_active=True)
        return await self.db_service.update_user_by_id(user_id, update_data)