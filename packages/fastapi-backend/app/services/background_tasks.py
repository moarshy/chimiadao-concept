"""Background task management for async processing."""

import asyncio
import structlog
from typing import Dict, Any, Optional, Callable, List
from datetime import datetime, timedelta
import uuid
from enum import Enum

from app.models.reaction import ReactionStatus
from app.services.reaction_service import ReactionService

logger = structlog.get_logger()


class TaskStatus(str, Enum):
    """Background task status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class BackgroundTask:
    """Represents a background task with status tracking."""

    def __init__(
        self,
        task_id: str,
        task_type: str,
        correlation_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.task_id = task_id
        self.task_type = task_type
        self.status = TaskStatus.PENDING
        self.correlation_id = correlation_id
        self.metadata = metadata or {}
        self.created_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.error_message: Optional[str] = None
        self.result: Optional[Dict[str, Any]] = None

    def start(self):
        """Mark task as started."""
        self.status = TaskStatus.RUNNING
        self.started_at = datetime.utcnow()
        logger.info(
            "Background task started",
            task_id=self.task_id,
            task_type=self.task_type,
            correlation_id=self.correlation_id
        )

    def complete(self, result: Optional[Dict[str, Any]] = None):
        """Mark task as completed."""
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        self.result = result
        duration = (self.completed_at - self.started_at).total_seconds() if self.started_at else 0
        logger.info(
            "Background task completed",
            task_id=self.task_id,
            task_type=self.task_type,
            duration_seconds=duration,
            correlation_id=self.correlation_id
        )

    def fail(self, error_message: str):
        """Mark task as failed."""
        self.status = TaskStatus.FAILED
        self.completed_at = datetime.utcnow()
        self.error_message = error_message
        duration = (self.completed_at - self.started_at).total_seconds() if self.started_at else 0
        logger.error(
            "Background task failed",
            task_id=self.task_id,
            task_type=self.task_type,
            error=error_message,
            duration_seconds=duration,
            correlation_id=self.correlation_id
        )

    def cancel(self):
        """Mark task as cancelled."""
        self.status = TaskStatus.CANCELLED
        self.completed_at = datetime.utcnow()
        logger.info(
            "Background task cancelled",
            task_id=self.task_id,
            task_type=self.task_type,
            correlation_id=self.correlation_id
        )

    @property
    def duration(self) -> Optional[float]:
        """Get task duration in seconds."""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None

    def to_dict(self) -> Dict[str, Any]:
        """Convert task to dictionary for API responses."""
        return {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "status": self.status.value,
            "correlation_id": self.correlation_id,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_seconds": self.duration,
            "error_message": self.error_message,
            "result": self.result
        }


class BackgroundTaskManager:
    """Manager for background tasks with in-memory storage."""

    def __init__(self):
        self._tasks: Dict[str, BackgroundTask] = {}
        self._running_tasks: Dict[str, asyncio.Task] = {}

    def create_task(
        self,
        task_type: str,
        correlation_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> BackgroundTask:
        """Create a new background task."""
        task_id = str(uuid.uuid4())
        task = BackgroundTask(
            task_id=task_id,
            task_type=task_type,
            correlation_id=correlation_id,
            metadata=metadata
        )
        self._tasks[task_id] = task
        return task

    async def execute_task(
        self,
        task: BackgroundTask,
        coro_func: Callable,
        *args,
        **kwargs
    ) -> BackgroundTask:
        """Execute a task in the background."""

        async def task_wrapper():
            try:
                task.start()
                result = await coro_func(*args, **kwargs)
                task.complete(result)
            except Exception as e:
                task.fail(str(e))
            finally:
                # Remove from running tasks
                if task.task_id in self._running_tasks:
                    del self._running_tasks[task.task_id]

        # Start the task
        asyncio_task = asyncio.create_task(task_wrapper())
        self._running_tasks[task.task_id] = asyncio_task

        return task

    def get_task(self, task_id: str) -> Optional[BackgroundTask]:
        """Get task by ID."""
        return self._tasks.get(task_id)

    def list_tasks(
        self,
        status_filter: Optional[TaskStatus] = None,
        task_type_filter: Optional[str] = None,
        limit: int = 100
    ) -> List[BackgroundTask]:
        """List tasks with optional filtering."""
        tasks = list(self._tasks.values())

        if status_filter:
            tasks = [t for t in tasks if t.status == status_filter]

        if task_type_filter:
            tasks = [t for t in tasks if t.task_type == task_type_filter]

        # Sort by created_at descending
        tasks.sort(key=lambda t: t.created_at, reverse=True)

        return tasks[:limit]

    def cancel_task(self, task_id: str) -> bool:
        """Cancel a running task."""
        task = self._tasks.get(task_id)
        if not task:
            return False

        if task.status == TaskStatus.RUNNING:
            # Cancel the asyncio task
            asyncio_task = self._running_tasks.get(task_id)
            if asyncio_task:
                asyncio_task.cancel()

            task.cancel()
            return True

        return False

    def cleanup_completed_tasks(self, max_age_hours: int = 24):
        """Clean up old completed tasks."""
        cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
        tasks_to_remove = []

        for task_id, task in self._tasks.items():
            if (task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]
                and task.completed_at
                and task.completed_at < cutoff_time):
                tasks_to_remove.append(task_id)

        for task_id in tasks_to_remove:
            del self._tasks[task_id]

        if tasks_to_remove:
            logger.info(
                "Cleaned up background tasks",
                removed_count=len(tasks_to_remove)
            )

    def get_task_statistics(self) -> Dict[str, Any]:
        """Get statistics about background tasks."""
        total_tasks = len(self._tasks)
        status_counts = {}
        type_counts = {}

        for task in self._tasks.values():
            # Count by status
            status_counts[task.status.value] = status_counts.get(task.status.value, 0) + 1

            # Count by type
            type_counts[task.task_type] = type_counts.get(task.task_type, 0) + 1

        # Calculate average duration for completed tasks
        completed_tasks = [t for t in self._tasks.values() if t.duration is not None]
        avg_duration = sum(t.duration for t in completed_tasks) / len(completed_tasks) if completed_tasks else 0

        return {
            "total_tasks": total_tasks,
            "running_tasks": len(self._running_tasks),
            "status_counts": status_counts,
            "type_counts": type_counts,
            "average_duration_seconds": avg_duration
        }


# Global task manager instance
task_manager = BackgroundTaskManager()


# Convenience functions for specific task types

async def queue_reaction_validation(
    reaction_id: uuid.UUID,
    validation_request: Any,  # ReactionValidationRequest
    orchestrator: Any,  # ValidationOrchestrator
    correlation_id: Optional[str] = None
) -> BackgroundTask:
    """Queue a reaction validation task."""
    from datetime import timedelta

    task = task_manager.create_task(
        task_type="reaction_validation",
        correlation_id=correlation_id,
        metadata={
            "reaction_id": str(reaction_id),
            "reactant_count": len(validation_request.reactant_smiles),
            "product_count": len(validation_request.product_smiles),
            "validate_feasibility": validation_request.validate_feasibility,
            "store_on_blockchain": validation_request.store_on_blockchain
        }
    )

    # Execute the validation
    await task_manager.execute_task(
        task=task,
        coro_func=orchestrator.validate_reaction_async,
        reaction_id=reaction_id,
        validation_request=validation_request,
        correlation_id=correlation_id
    )

    return task


async def queue_ipfs_storage(
    data: Dict[str, Any],
    ipfs_service: Any,  # IPFSService
    correlation_id: Optional[str] = None
) -> BackgroundTask:
    """Queue an IPFS storage task."""

    task = task_manager.create_task(
        task_type="ipfs_storage",
        correlation_id=correlation_id,
        metadata={
            "data_size": len(str(data))
        }
    )

    # Execute the storage
    await task_manager.execute_task(
        task=task,
        coro_func=ipfs_service.store_json,
        data=data,
        correlation_id=correlation_id
    )

    return task


def get_task_manager() -> BackgroundTaskManager:
    """Get the global task manager instance."""
    return task_manager