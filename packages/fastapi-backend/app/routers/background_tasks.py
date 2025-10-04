"""Background task monitoring and management API endpoints."""

from fastapi import APIRouter, HTTPException, status, Request
from typing import List, Optional
import structlog

from app.services.background_tasks import (
    get_task_manager, BackgroundTask, TaskStatus
)

logger = structlog.get_logger()
router = APIRouter()


@router.get("/", response_model=List[dict], summary="List background tasks")
async def list_background_tasks(
    request: Request,
    status_filter: Optional[TaskStatus] = None,
    task_type_filter: Optional[str] = None,
    limit: int = 100
) -> List[dict]:
    """
    List background tasks with optional filtering.

    This endpoint allows monitoring of all background tasks including
    reaction validations, IPFS operations, and other async processes.
    """
    correlation_id = getattr(request.state, 'correlation_id', None)

    logger.info(
        "Listing background tasks",
        status_filter=status_filter,
        task_type_filter=task_type_filter,
        limit=limit,
        correlation_id=correlation_id
    )

    task_manager = get_task_manager()
    tasks = task_manager.list_tasks(
        status_filter=status_filter,
        task_type_filter=task_type_filter,
        limit=limit
    )

    # Convert to dictionaries for API response
    task_dicts = [task.to_dict() for task in tasks]

    logger.info(
        "Background tasks listed",
        task_count=len(task_dicts),
        correlation_id=correlation_id
    )

    return task_dicts


@router.get("/{task_id}", response_model=dict, summary="Get background task status")
async def get_background_task(
    task_id: str,
    request: Request
) -> dict:
    """
    Get detailed status information for a specific background task.

    Useful for monitoring the progress of long-running operations
    like complex reaction validations.
    """
    correlation_id = getattr(request.state, 'correlation_id', None)

    logger.info(
        "Getting background task status",
        task_id=task_id,
        correlation_id=correlation_id
    )

    task_manager = get_task_manager()
    task = task_manager.get_task(task_id)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Background task {task_id} not found"
        )

    logger.info(
        "Background task status retrieved",
        task_id=task_id,
        task_status=task.status.value,
        correlation_id=correlation_id
    )

    return task.to_dict()


@router.delete("/{task_id}", summary="Cancel background task")
async def cancel_background_task(
    task_id: str,
    request: Request
) -> dict:
    """
    Cancel a running background task.

    Only tasks in 'running' or 'pending' status can be cancelled.
    """
    correlation_id = getattr(request.state, 'correlation_id', None)

    logger.info(
        "Cancelling background task",
        task_id=task_id,
        correlation_id=correlation_id
    )

    task_manager = get_task_manager()
    success = task_manager.cancel_task(task_id)

    if not success:
        task = task_manager.get_task(task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Background task {task_id} not found"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Task {task_id} cannot be cancelled (status: {task.status.value})"
            )

    logger.info(
        "Background task cancelled",
        task_id=task_id,
        correlation_id=correlation_id
    )

    return {
        "task_id": task_id,
        "status": "cancelled",
        "message": "Task cancelled successfully"
    }


@router.get("/stats/summary", response_model=dict, summary="Get background task statistics")
async def get_background_task_statistics(
    request: Request
) -> dict:
    """
    Get statistical summary of background tasks.

    Provides overview of task counts by status and type,
    average execution times, and system health metrics.
    """
    correlation_id = getattr(request.state, 'correlation_id', None)

    logger.info(
        "Getting background task statistics",
        correlation_id=correlation_id
    )

    task_manager = get_task_manager()
    stats = task_manager.get_task_statistics()

    logger.info(
        "Background task statistics retrieved",
        total_tasks=stats["total_tasks"],
        running_tasks=stats["running_tasks"],
        correlation_id=correlation_id
    )

    return stats


@router.post("/cleanup", summary="Cleanup completed tasks")
async def cleanup_background_tasks(
    request: Request,
    max_age_hours: int = 24
) -> dict:
    """
    Clean up old completed background tasks.

    Removes completed, failed, and cancelled tasks older than
    the specified age to prevent memory bloat.
    """
    correlation_id = getattr(request.state, 'correlation_id', None)

    logger.info(
        "Starting background task cleanup",
        max_age_hours=max_age_hours,
        correlation_id=correlation_id
    )

    task_manager = get_task_manager()
    initial_count = len(task_manager._tasks)

    task_manager.cleanup_completed_tasks(max_age_hours=max_age_hours)

    final_count = len(task_manager._tasks)
    cleaned_count = initial_count - final_count

    logger.info(
        "Background task cleanup completed",
        initial_count=initial_count,
        final_count=final_count,
        cleaned_count=cleaned_count,
        correlation_id=correlation_id
    )

    return {
        "initial_task_count": initial_count,
        "final_task_count": final_count,
        "cleaned_task_count": cleaned_count,
        "max_age_hours": max_age_hours
    }