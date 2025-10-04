"""User management API endpoints."""

from typing import List, Optional
import uuid

import structlog
from fastapi import APIRouter, Request, HTTPException, status, Depends, Query
from fastapi.responses import JSONResponse

from app.models.auth import UserProfile, UpdateProfile, UserStats
from app.models.user import User
from app.services.user_service import UserService
from app.dependencies.auth import (
    get_current_user, get_current_verified_user, get_current_active_admin_user,
    require_admin, require_verified
)

logger = structlog.get_logger()
router = APIRouter()

# Initialize services
user_service = UserService()


@router.get("/profile", response_model=UserProfile)
async def get_user_profile(
    request: Request,
    current_user: User = Depends(get_current_user)
) -> UserProfile:
    """Get current user's profile."""
    try:
        # Log profile access
            action=AuditAction.READ,
            resource_type=AuditResource.USER,
            description="User profile accessed",
            user_id=current_user.id,
            resource_id=current_user.id,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            correlation_id=getattr(request.state, 'correlation_id', None)
        )

        return UserProfile(
            id=current_user.id,
            email=current_user.email,
            full_name=f"{current_user.first_name} {current_user.last_name}".strip(),
            organization=current_user.institution,
            research_interests=current_user.research_interests,
            is_active=current_user.is_active,
            is_verified=current_user.is_verified,
            is_admin=current_user.is_admin,
            created_at=current_user.created_at,
            updated_at=current_user.updated_at,
            last_login=current_user.last_login
        )

    except Exception as e:
        logger.error(
            "Failed to get user profile",
            user_id=str(current_user.id),
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user profile"
        )


@router.get("/profile/{user_id}", response_model=UserProfile)
async def get_user_profile_by_id(
    user_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_admin)
) -> UserProfile:
    """Get user profile by ID (admin only)."""
    try:
        # Get user by ID
        user = await user_service.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # Log profile access
            action=AuditAction.READ,
            resource_type=AuditResource.USER,
            description=f"Admin accessed user profile: {user.email}",
            user_id=current_user.id,
            resource_id=user.id,
            context={
                "target_user_email": user.email,
                "access_type": "admin_profile_view"
            },
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            correlation_id=getattr(request.state, 'correlation_id', None)
        )

        return UserProfile(
            id=user.id,
            email=user.email,
            full_name=f"{user.first_name} {user.last_name}".strip(),
            organization=user.institution,
            research_interests=user.research_interests,
            is_active=user.is_active,
            is_verified=user.is_verified,
            is_admin=user.is_admin,
            created_at=user.created_at,
            updated_at=user.updated_at,
            last_login=user.last_login
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to get user profile by ID",
            target_user_id=str(user_id),
            admin_user_id=str(current_user.id),
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user profile"
        )


@router.put("/profile", response_model=UserProfile)
async def update_user_profile(
    profile_data: UpdateProfile,
    request: Request,
    current_user: User = Depends(get_current_user)
) -> UserProfile:
    """Update current user's profile."""
    try:
        # Prepare update data
        update_data = {}
        if profile_data.full_name is not None:
            name_parts = profile_data.full_name.strip().split()
            update_data["first_name"] = name_parts[0] if name_parts else ""
            update_data["last_name"] = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""

        if profile_data.organization is not None:
            update_data["institution"] = profile_data.organization

        if profile_data.research_interests is not None:
            update_data["research_interests"] = profile_data.research_interests

        # Update user profile
        updated_user = await user_service.update_user_by_id(current_user.id, update_data)

        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # Log profile update
            action=AuditAction.UPDATE,
            resource_type=AuditResource.USER,
            description="User profile updated",
            user_id=current_user.id,
            resource_id=current_user.id,
            context={
                "updated_fields": list(update_data.keys()),
                "profile_data": profile_data.model_dump(exclude_none=True)
            },
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            correlation_id=getattr(request.state, 'correlation_id', None)
        )

        return UserProfile(
            id=updated_user.id,
            email=updated_user.email,
            full_name=f"{updated_user.first_name} {updated_user.last_name}".strip(),
            organization=updated_user.institution,
            research_interests=updated_user.research_interests,
            is_active=updated_user.is_active,
            is_verified=updated_user.is_verified,
            is_admin=updated_user.is_admin,
            created_at=updated_user.created_at,
            updated_at=updated_user.updated_at,
            last_login=updated_user.last_login
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to update user profile",
            user_id=str(current_user.id),
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user profile"
        )


@router.get("/stats", response_model=UserStats)
async def get_user_statistics(
    request: Request,
    current_user: User = Depends(get_current_user)
) -> UserStats:
    """Get current user's statistics."""
    try:
        # Get user statistics from user service
        stats_data = await user_service.get_user_statistics_summary(current_user.id)

        # Log stats access
            action=AuditAction.READ,
            resource_type=AuditResource.USER,
            description="User statistics accessed",
            user_id=current_user.id,
            resource_id=current_user.id,
            context={
                "stats_type": "user_dashboard"
            },
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            correlation_id=getattr(request.state, 'correlation_id', None)
        )

        # Convert to response model
        return UserStats(
            total_reactions=stats_data.get("total_reactions", 0),
            validated_reactions=stats_data.get("validated_reactions", 0),
            pending_reactions=stats_data.get("pending_reactions", 0),
            failed_reactions=stats_data.get("failed_reactions", 0),
            molecules_analyzed=stats_data.get("molecules_analyzed", 0),
            ipfs_uploads=stats_data.get("ipfs_uploads", 0),
            last_activity=stats_data.get("last_activity"),
            account_age_days=stats_data.get("account_age_days", 0)
        )

    except Exception as e:
        logger.error(
            "Failed to get user statistics",
            user_id=str(current_user.id),
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user statistics"
        )


@router.get("/search", response_model=List[UserProfile])
async def search_users(
    request: Request,
    q: Optional[str] = Query(None, description="Search query for name or email"),
    organization: Optional[str] = Query(None, description="Filter by organization"),
    verified_only: bool = Query(False, description="Show only verified users"),
    active_only: bool = Query(True, description="Show only active users"),
    limit: int = Query(50, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    current_user: User = Depends(require_verified)
) -> List[UserProfile]:
    """Search users (verified users only)."""
    try:
        # Build search parameters
        search_params = {
            "search_query": q,
            "organization": organization,
            "verified_only": verified_only,
            "active_only": active_only,
            "limit": limit,
            "offset": offset
        }

        # Perform search
        users = await user_service.search_users(search_params)

        # Log user search
            action=AuditAction.READ,
            resource_type=AuditResource.USER,
            description="User search performed",
            user_id=current_user.id,
            context={
                "search_params": search_params,
                "results_count": len(users)
            },
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            correlation_id=getattr(request.state, 'correlation_id', None)
        )

        # Convert to response models (limited public info)
        return [
            UserProfile(
                id=user.id,
                email=user.email,
                full_name=f"{user.first_name} {user.last_name}".strip(),
                organization=user.institution,
                research_interests=user.research_interests,
                is_active=user.is_active,
                is_verified=user.is_verified,
                is_admin=False,  # Hide admin status in public search
                created_at=user.created_at,
                updated_at=user.updated_at,
                last_login=None  # Hide last login in public search
            )
            for user in users
        ]

    except Exception as e:
        logger.error(
            "Failed to search users",
            user_id=str(current_user.id),
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search users"
        )


@router.delete("/profile")
async def delete_user_account(
    request: Request,
    current_user: User = Depends(get_current_user)
):
    """Delete user account (soft delete)."""
    try:
        # Deactivate user instead of hard delete
        await user_service.deactivate_user(current_user.id)

        # Log account deletion
            action=AuditAction.DELETE,
            resource_type=AuditResource.USER,
            description="User account deactivated (soft delete)",
            user_id=current_user.id,
            resource_id=current_user.id,
            context={
                "account_deletion_type": "soft_delete",
                "email": current_user.email
            },
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            correlation_id=getattr(request.state, 'correlation_id', None)
        )

        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "message": "Account has been deactivated successfully",
                "user_id": str(current_user.id)
            }
        )

    except Exception as e:
        logger.error(
            "Failed to delete user account",
            user_id=str(current_user.id),
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete account"
        )


@router.post("/reactivate/{user_id}")
async def reactivate_user(
    user_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_admin)
):
    """Reactivate a deactivated user account (admin only)."""
    try:
        # Get target user
        target_user = await user_service.get_user_by_id(user_id)
        if not target_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # Reactivate user
        reactivated_user = await user_service.reactivate_user(user_id)

        if not reactivated_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to reactivate user"
            )

        # Log account reactivation
            action=AuditAction.UPDATE,
            resource_type=AuditResource.USER,
            description=f"Admin reactivated user account: {target_user.email}",
            user_id=current_user.id,
            resource_id=target_user.id,
            context={
                "action_type": "account_reactivation",
                "target_user_email": target_user.email,
                "admin_user_email": current_user.email
            },
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            correlation_id=getattr(request.state, 'correlation_id', None)
        )

        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "message": f"User account {target_user.email} has been reactivated",
                "user_id": str(target_user.id)
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to reactivate user",
            target_user_id=str(user_id),
            admin_user_id=str(current_user.id),
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reactivate user account"
        )


@router.get("/admin/list", response_model=List[UserProfile])
async def list_all_users_admin(
    request: Request,
    include_inactive: bool = Query(False, description="Include inactive users"),
    limit: int = Query(100, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    current_user: User = Depends(require_admin)
) -> List[UserProfile]:
    """List all users (admin only)."""
    try:
        # Build search parameters for admin view
        search_params = {
            "active_only": not include_inactive,
            "limit": limit,
            "offset": offset
        }

        # Perform search
        users = await user_service.search_users(search_params)

        # Log admin user list access
            action=AuditAction.READ,
            resource_type=AuditResource.USER,
            description="Admin accessed user list",
            user_id=current_user.id,
            context={
                "search_params": search_params,
                "results_count": len(users),
                "include_inactive": include_inactive
            },
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            correlation_id=getattr(request.state, 'correlation_id', None)
        )

        # Convert to response models (full admin info)
        return [
            UserProfile(
                id=user.id,
                email=user.email,
                full_name=f"{user.first_name} {user.last_name}".strip(),
                organization=user.institution,
                research_interests=user.research_interests,
                is_active=user.is_active,
                is_verified=user.is_verified,
                is_admin=user.is_admin,
                created_at=user.created_at,
                updated_at=user.updated_at,
                last_login=user.last_login
            )
            for user in users
        ]

    except Exception as e:
        logger.error(
            "Failed to list users for admin",
            admin_user_id=str(current_user.id),
            error=str(e),
            correlation_id=getattr(request.state, 'correlation_id', None),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user list"
        )