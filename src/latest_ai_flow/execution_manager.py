"""
Lightweight execution management for long-running analysis tasks.

Provides:
- Local async execution wrapper around CrewAI pipeline
- Execution context tracking and status updates
- In-memory job registry with persistence
- Structured logging for execution monitoring
"""

import asyncio
import logging
import uuid
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Optional
from dataclasses import dataclass, asdict
import json

logger = logging.getLogger(__name__)


class ExecutionStatus(str, Enum):
    """Status states for execution tracking."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ExecutionContext:
    """Context and metadata for a single execution."""
    execution_id: str
    status: ExecutionStatus = ExecutionStatus.PENDING
    query: str = ""
    query_type: str = ""
    recipient_name: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[dict] = None
    error: Optional[str] = None
    error_traceback: Optional[str] = None
    progress_message: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary, serializing datetime objects."""
        data = asdict(self)
        data["status"] = self.status.value
        if self.started_at:
            data["started_at"] = self.started_at.isoformat()
        else:
            data["started_at"] = None
        if self.completed_at:
            data["completed_at"] = self.completed_at.isoformat()
        else:
            data["completed_at"] = None
        return data

    def elapsed_seconds(self) -> Optional[float]:
        """Get elapsed time in seconds if execution started."""
        if not self.started_at:
            return None
        end = self.completed_at or datetime.now()
        return (end - self.started_at).total_seconds()


class ExecutionManager:
    """Manages async execution contexts and state tracking."""

    def __init__(self, state_file: Optional[Path] = None):
        """
        Initialize execution manager.

        Args:
            state_file: Optional path to persist execution state (for recovery)
        """
        self.executions: dict[str, ExecutionContext] = {}
        self.state_file = state_file
        self._lock = asyncio.Lock()
        self._load_state()

    def _load_state(self) -> None:
        """Load persisted state from file if it exists."""
        if self.state_file and self.state_file.exists():
            try:
                with open(self.state_file, "r") as f:
                    data = json.load(f)
                    for exec_id, exec_data in data.items():
                        # Reconstruct ExecutionContext from persisted data
                        exec_data["status"] = ExecutionStatus(exec_data["status"])
                        if exec_data["started_at"]:
                            exec_data["started_at"] = datetime.fromisoformat(
                                exec_data["started_at"]
                            )
                        if exec_data["completed_at"]:
                            exec_data["completed_at"] = datetime.fromisoformat(
                                exec_data["completed_at"]
                            )
                        self.executions[exec_id] = ExecutionContext(**exec_data)
                logger.info(
                    f"Loaded {len(self.executions)} execution contexts from state file"
                )
            except Exception as e:
                logger.warning(f"Failed to load execution state: {e}")

    def _save_state(self) -> None:
        """Persist execution state to file for recovery."""
        if not self.state_file:
            return
        try:
            state_data = {
                exec_id: ctx.to_dict() for exec_id, ctx in self.executions.items()
            }
            self.state_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.state_file, "w") as f:
                json.dump(state_data, f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to save execution state: {e}")

    async def create_execution(
        self, query: str, recipient_name: Optional[str] = None
    ) -> ExecutionContext:
        """
        Create a new execution context.

        Args:
            query: User query string
            recipient_name: Optional recipient name

        Returns:
            Newly created ExecutionContext
        """
        async with self._lock:
            execution_id = str(uuid.uuid4())[:8]
            context = ExecutionContext(
                execution_id=execution_id,
                query=query,
                recipient_name=recipient_name,
            )
            self.executions[execution_id] = context
            logger.info(f"Created execution context: {execution_id}")
            return context

    async def get_execution(self, execution_id: str) -> Optional[ExecutionContext]:
        """
        Retrieve execution context by ID.

        Args:
            execution_id: Execution identifier

        Returns:
            ExecutionContext if found, None otherwise
        """
        async with self._lock:
            return self.executions.get(execution_id)

    async def update_status(
        self,
        execution_id: str,
        status: ExecutionStatus,
        progress_message: str = "",
        error: Optional[str] = None,
        error_traceback: Optional[str] = None,
    ) -> bool:
        """
        Update execution status with optional error details.

        Args:
            execution_id: Execution identifier
            status: New status
            progress_message: Optional progress update message
            error: Optional error message
            error_traceback: Optional detailed error traceback

        Returns:
            True if update succeeded, False if execution not found
        """
        async with self._lock:
            context = self.executions.get(execution_id)
            if not context:
                return False

            context.status = status
            if progress_message:
                context.progress_message = progress_message
            if error:
                context.error = error
            if error_traceback:
                context.error_traceback = error_traceback

            if status == ExecutionStatus.RUNNING and not context.started_at:
                context.started_at = datetime.now()
                logger.info(
                    f"Execution {execution_id} started - query: {context.query}"
                )

            elif status in (ExecutionStatus.COMPLETED, ExecutionStatus.FAILED):
                context.completed_at = datetime.now()
                elapsed = context.elapsed_seconds()
                elapsed_str = f"{elapsed:.2f}s" if elapsed is not None else "unknown"
                logger.info(
                    f"Execution {execution_id} {status.value} in {elapsed_str}"
                )

            self._save_state()
            return True

    async def set_result(
        self, execution_id: str, result: dict
    ) -> bool:
        """
        Store execution result.

        Args:
            execution_id: Execution identifier
            result: Result dictionary

        Returns:
            True if update succeeded, False if execution not found
        """
        async with self._lock:
            context = self.executions.get(execution_id)
            if not context:
                return False
            context.result = result
            self._save_state()
            return True

    async def execute_with_context(
        self,
        execution_id: str,
        async_fn: Callable[[], Any],
        query_type: Optional[str] = None,
    ) -> None:
        """
        Execute an async function within an execution context.

        Handles status updates, error logging, and cleanup.

        Args:
            execution_id: Execution identifier
            async_fn: Async callable to execute
            query_type: Optional query type for context
        """
        try:
            await self.update_status(
                execution_id,
                ExecutionStatus.RUNNING,
                "Processing analysis request"
            )

            result = await async_fn()

            await self.set_result(execution_id, result)
            await self.update_status(
                execution_id,
                ExecutionStatus.COMPLETED,
                "Analysis completed successfully"
            )

        except asyncio.CancelledError:
            await self.update_status(
                execution_id,
                ExecutionStatus.CANCELLED,
                "Execution cancelled by user"
            )
            logger.info(f"Execution {execution_id} cancelled")

        except Exception as e:
            import traceback

            error_msg = str(e)
            error_tb = traceback.format_exc()

            await self.update_status(
                execution_id,
                ExecutionStatus.FAILED,
                f"Analysis failed: {error_msg}",
                error=error_msg,
                error_traceback=error_tb
            )
            logger.error(
                f"Execution {execution_id} failed: {error_msg}\n{error_tb}"
            )

    def list_executions(
        self, status: Optional[ExecutionStatus] = None, limit: int = 50
    ) -> list[ExecutionContext]:
        """
        List execution contexts.

        Args:
            status: Filter by status (None = all)
            limit: Maximum number to return

        Returns:
            List of ExecutionContext objects, most recent first
        """
        contexts = list(self.executions.values())

        if status:
            contexts = [c for c in contexts if c.status == status]

        # Sort by started_at descending (most recent first)
        contexts.sort(
            key=lambda c: c.started_at or datetime.min,
            reverse=True
        )

        return contexts[:limit]

    def cleanup_old_executions(self, max_age_hours: int = 24) -> int:
        """
        Remove completed executions older than max_age_hours.

        Args:
            max_age_hours: Age threshold in hours

        Returns:
            Number of executions cleaned up
        """
        from datetime import timedelta

        cutoff = datetime.now() - timedelta(hours=max_age_hours)
        ids_to_remove = [
            exec_id
            for exec_id, ctx in self.executions.items()
            if ctx.completed_at and ctx.completed_at < cutoff
        ]

        for exec_id in ids_to_remove:
            del self.executions[exec_id]

        if ids_to_remove:
            logger.info(f"Cleaned up {len(ids_to_remove)} old execution contexts")
            self._save_state()

        return len(ids_to_remove)


async def run_in_executor(sync_fn: Callable, *args, **kwargs) -> Any:
    """
    Run a synchronous function in a thread pool executor.

    Prevents blocking the event loop for sync operations.

    Args:
        sync_fn: Synchronous function to execute
        *args: Positional arguments
        **kwargs: Keyword arguments

    Returns:
        Function result
    """
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, sync_fn, *args, **kwargs)
