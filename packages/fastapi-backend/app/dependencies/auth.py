"""Authentication dependencies for FastAPI routes."""

from typing import Optional
import uuid

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
import structlog

from app.models.user import User
from app.services.user_service import UserService
from app.auth.jwt_handler import jwt_handler

logger = structlog.get_logger()
security = HTTPBearer(auto_error=False)
security_required = HTTPBearer(auto_error=True)

# Initialize services
user_service = UserService()


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    request: Optional[Request] = None
) -> Optional[User]:
    """Get current user from JWT token, but don't require authentication."""
    if not credentials or not credentials.credentials:
        return None

    try:
        # Decode JWT token using our JWT handler
        payload = jwt_handler.decode_token(credentials.credentials, expected_type="access")

        # Extract user ID from token
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            return None

        user_id = uuid.UUID(user_id_str)

        # Get user from database
        user = await user_service.get_user_by_id(user_id)
        if user is None:
            return None

        if not user.is_active:
            return None

        return user

    except (JWTError, ValueError, Exception) as e:
        logger.warning(
            "Invalid JWT token provided",
            error=str(e),
            token_prefix=credentials.credentials[:20] if credentials else None,
            correlation_id=getattr(request.state, 'correlation_id', None) if request else None
        )
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_required),
    request: Optional[Request] = None
) -> User:
    """Get current user from JWT token, requiring authentication."""
    try:
        # Decode JWT token using our JWT handler
        payload = jwt_handler.decode_token(credentials.credentials, expected_type="access")

        # Extract user ID from token
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token",
                headers={"WWW-Authenticate": "Bearer"},
            )

        user_id = uuid.UUID(user_id_str)

    except (JWTError, ValueError) as e:
        logger.warning(
            "Invalid JWT token",
            error=str(e),
            token_prefix=credentials.credentials[:20],
            correlation_id=getattr(request.state, 'correlation_id', None) if request else None
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user from database
    try:
        user = await user_service.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Inactive user account",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return user

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to get user from database",
            user_id=str(user_id),
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None) if request else None,
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service error"
        )


async def get_current_active_admin_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current user and verify admin privileges."""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user


async def get_current_verified_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current user and verify email is verified."""
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email verification required"
        )
    return current_user


class RoleChecker:
    """Dependency class for role-based access control."""

    def __init__(self, allowed_roles: list[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_user)):
        user_roles = self._get_user_roles(current_user)
        if not any(role in user_roles for role in self.allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {', '.join(self.allowed_roles)}"
            )
        return current_user

    def _get_user_roles(self, user: User) -> list[str]:
        """Extract user roles from user object."""
        roles = ["user"]  # All users have user role
        if user.is_admin:
            roles.append("admin")
        if user.is_verified:
            roles.append("verified")
        return roles


# Pre-configured role checkers
require_admin = RoleChecker(["admin"])
require_verified = RoleChecker(["verified"])


