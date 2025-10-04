"""Authentication endpoints for user registration, login, and password management."""

from datetime import datetime, timedelta
from typing import Optional
import uuid

import structlog
from fastapi import APIRouter, Request, HTTPException, status, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.models.auth import (
    UserRegistration, UserLogin, TokenResponse, TokenRefresh,
    PasswordReset, PasswordResetConfirm, EmailVerification,
    ChangePassword, AuthResponse, PasswordRequirements
)
from app.models.user import User
from app.services.user_service import UserService
from app.auth.jwt_handler import jwt_handler
from app.auth.password import password_handler
from app.dependencies.auth import get_current_user

logger = structlog.get_logger()
router = APIRouter()

# Initialize services
user_service = UserService()


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegistration,
    request: Request
) -> AuthResponse:
    """Register a new user account."""
    try:
        # Validate password strength
        password_issues = password_handler.validate_password_strength(user_data.password)
        if password_issues:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Password does not meet security requirements",
                    "issues": password_issues,
                    "requirements": password_handler.get_password_requirements()
                }
            )

        # Check if user already exists
        existing_user = await user_service.get_user_by_email(user_data.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email address is already registered"
            )

        # Hash password
        hashed_password = password_handler.hash_password(user_data.password)

        # Create user
        new_user = await user_service.create_user(
            email=user_data.email,
            hashed_password=hashed_password,
            full_name=user_data.full_name,
            organization=user_data.organization,
            research_interests=user_data.research_interests
        )

        # Create email verification token
        verification_token = jwt_handler.create_email_verification_token(user_data.email)

        # TODO: Send verification email in production
        logger.info(
            "User registration successful",
            user_id=str(new_user.id),
            email=user_data.email,
            verification_token=verification_token[:20] + "..." if len(verification_token) > 20 else verification_token
        )

        return AuthResponse(
            message="Registration successful. Please check your email for verification instructions.",
            success=True,
            user_id=new_user.id
        )

    except HTTPException:
        raise
    except IntegrityError as e:
        logger.error(
            "Database integrity error during registration",
            email=user_data.email,
            error=str(e),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email address is already registered"
        )
    except Exception as e:
        logger.error(
            "Registration failed",
            email=user_data.email,
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed. Please try again."
        )


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: UserLogin,
    request: Request
) -> TokenResponse:
    """Authenticate user and return JWT tokens."""
    try:
        # Get user by email
        user = await user_service.get_user_by_email(credentials.email)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )

        # Verify password
        if not password_handler.verify_password(credentials.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )

        # Check if user is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is inactive. Please contact support."
            )

        # Create tokens
        access_token_expires = timedelta(minutes=jwt_handler.access_token_expire_minutes)
        refresh_token_expires = timedelta(
            days=jwt_handler.refresh_token_expire_days * (2 if credentials.remember_me else 1)
        )

        access_token = jwt_handler.create_access_token(
            subject=user.id,
            expires_delta=access_token_expires,
            additional_claims={
                "email": user.email,
                "is_admin": user.is_admin,
                "is_verified": user.is_verified
            }
        )

        refresh_token = jwt_handler.create_refresh_token(
            subject=user.id,
            expires_delta=refresh_token_expires
        )

        # Update last login
        await user_service.update_last_login(user.id)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=int(access_token_expires.total_seconds()),
            user_id=user.id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Login failed",
            email=credentials.email,
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed. Please try again."
        )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    token_data: TokenRefresh,
    request: Request
) -> TokenResponse:
    """Refresh access token using refresh token."""
    try:
        # Validate and decode refresh token
        payload = jwt_handler.decode_token(token_data.refresh_token, expected_type="refresh")
        user_id_str = payload.get("sub")

        if not user_id_str:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )

        user_id = uuid.UUID(user_id_str)

        # Get user to ensure they still exist and are active
        user = await user_service.get_user_by_id(user_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token or inactive user"
            )

        # Create new access token
        access_token_expires = timedelta(minutes=jwt_handler.access_token_expire_minutes)
        access_token = jwt_handler.create_access_token(
            subject=user.id,
            expires_delta=access_token_expires,
            additional_claims={
                "email": user.email,
                "is_admin": user.is_admin,
                "is_verified": user.is_verified
            }
        )

        return TokenResponse(
            access_token=access_token,
            refresh_token=token_data.refresh_token,  # Keep the same refresh token
            token_type="bearer",
            expires_in=int(access_token_expires.total_seconds()),
            user_id=user.id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Token refresh failed",
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token refresh failed"
        )


@router.post("/password/reset", response_model=AuthResponse)
async def request_password_reset(
    reset_data: PasswordReset,
    request: Request
) -> AuthResponse:
    """Request password reset token."""
    try:
        # Check if user exists
        user = await user_service.get_user_by_email(reset_data.email)

        # Always return success to prevent email enumeration
        response_message = "If this email address is registered, you will receive password reset instructions."

        if user and user.is_active:
            # Create password reset token
            reset_token = jwt_handler.create_password_reset_token(reset_data.email)

            # TODO: Send password reset email in production
            logger.info(
                "Password reset token created",
                user_id=str(user.id),
                email=reset_data.email,
                reset_token=reset_token[:20] + "..." if len(reset_token) > 20 else reset_token
            )

        return AuthResponse(
            message=response_message,
            success=True
        )

    except Exception as e:
        logger.error(
            "Password reset request failed",
            email=reset_data.email,
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password reset request failed. Please try again."
        )


@router.post("/password/reset/confirm", response_model=AuthResponse)
async def confirm_password_reset(
    reset_data: PasswordResetConfirm,
    request: Request
) -> AuthResponse:
    """Confirm password reset with token and new password."""
    try:
        # Validate password strength
        password_issues = password_handler.validate_password_strength(reset_data.new_password)
        if password_issues:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Password does not meet security requirements",
                    "issues": password_issues,
                    "requirements": password_handler.get_password_requirements()
                }
            )

        # Decode and validate reset token
        email = jwt_handler.get_subject_from_token(reset_data.token, expected_type="password_reset")

        # Get user
        user = await user_service.get_user_by_email(email)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token"
            )

        # Hash new password
        new_hashed_password = password_handler.hash_password(reset_data.new_password)

        # Update user password
        await user_service.update_user_password(user.id, new_hashed_password)

        return AuthResponse(
            message="Password has been reset successfully. Please log in with your new password.",
            success=True,
            user_id=user.id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Password reset confirmation failed",
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password reset failed. Please try again."
        )


@router.post("/email/verify", response_model=AuthResponse)
async def verify_email(
    verification_data: EmailVerification,
    request: Request
) -> AuthResponse:
    """Verify user email address."""
    try:
        # Decode and validate verification token
        email = jwt_handler.get_subject_from_token(
            verification_data.token,
            expected_type="email_verification"
        )

        # Get and update user
        user = await user_service.get_user_by_email(email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification token"
            )

        if user.is_verified:
            return AuthResponse(
                message="Email address is already verified.",
                success=True,
                user_id=user.id
            )

        # Mark email as verified
        await user_service.verify_user_email(user.id)

        return AuthResponse(
            message="Email address has been verified successfully.",
            success=True,
            user_id=user.id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Email verification failed",
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Email verification failed. Please try again."
        )


@router.post("/password/change", response_model=AuthResponse)
async def change_password(
    password_data: ChangePassword,
    request: Request,
    current_user: User = Depends(get_current_user)
) -> AuthResponse:
    """Change user password (requires authentication)."""
    try:
        # Validate current password
        if not password_handler.verify_password(password_data.current_password, current_user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )

        # Validate new password strength
        password_issues = password_handler.validate_password_strength(password_data.new_password)
        if password_issues:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Password does not meet security requirements",
                    "issues": password_issues,
                    "requirements": password_handler.get_password_requirements()
                }
            )

        # Hash new password
        new_hashed_password = password_handler.hash_password(password_data.new_password)

        # Update password
        await user_service.update_user_password(current_user.id, new_hashed_password)

        return AuthResponse(
            message="Password has been changed successfully.",
            success=True,
            user_id=current_user.id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Password change failed",
            user_id=str(current_user.id),
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password change failed. Please try again."
        )


@router.get("/password/requirements", response_model=PasswordRequirements)
async def get_password_requirements() -> PasswordRequirements:
    """Get current password requirements."""
    requirements = password_handler.get_password_requirements()
    return PasswordRequirements(**requirements)