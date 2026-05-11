import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException
from pydantic import BaseModel

from latest_ai_flow.config import Config
from latest_ai_flow.main import (
    QueryType,
    ResearchCrew,
    build_markdown_report,
    classify_query,
    task_output_dict,
    validate_outputs,
)
from latest_ai_flow.output_manager import OutputManager
from latest_ai_flow.execution_manager import (
    ExecutionManager,
    ExecutionStatus,
)
from latest_ai_flow.async_execution import async_run_analysis

logger = logging.getLogger(__name__)

# Initialize execution manager with optional state persistence
STATE_FILE = Path(Config.OUTPUT_DIR) / ".execution_state.json"
execution_manager = ExecutionManager(state_file=STATE_FILE)


class AnalyzeRequest(BaseModel):
    query: str
    recipient_name: Optional[str] = None


class AnalyzeResponse(BaseModel):
    query_type: str
    query: str
    recipient_name: Optional[str] = None
    structured_output: dict[str, Any]
    markdown_report: str
    report_path: str
    warnings: list[str] = []


class AnalyzeAsyncRequest(BaseModel):
    query: str
    recipient_name: Optional[str] = None


class AnalyzeAsyncResponse(BaseModel):
    execution_id: str
    status: str
    query: str
    message: str


class ExecutionStatusResponse(BaseModel):
    execution_id: str
    status: str
    query: str
    query_type: Optional[str] = None
    recipient_name: Optional[str] = None
    progress_message: str = ""
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    elapsed_seconds: Optional[float] = None
    result: Optional[AnalyzeResponse] = None
    error: Optional[str] = None
    error_traceback: Optional[str] = None


class ExecutionListResponse(BaseModel):
    total: int
    executions: list[ExecutionStatusResponse]


app = FastAPI(
    title="Latest AI Flow Finance Analysis API",
    version="0.2.0",
    description="Lightweight FastAPI wrapper with async execution for finance analysis pipeline.",
)


def run_analysis(query: str, recipient_name: Optional[str] = None) -> AnalyzeResponse:
    """Synchronous analysis (blocking)."""
    if not query or not query.strip():
        raise ValueError("The query field is required.")

    query_type, normalized_query = classify_query(query)

    result = ResearchCrew().crew().kickoff(
        inputs={"topic": normalized_query, "query_type": query_type}
    )

    warnings = validate_outputs(result, query_type, normalized_query)
    markdown_report = build_markdown_report(result, query_type)

    output_manager = OutputManager(Config.OUTPUT_DIR, use_storage_backend=False)
    report_path = output_manager.save_report(
        report_content=markdown_report,
        query_type=query_type or "unknown",
        topic=normalized_query,
        timestamp=datetime.now(),
    )

    structured_output = {
        "research_task": task_output_dict(result, "research_task", 0),
        "news_task": task_output_dict(result, "news_task", 1),
        "risk_task": task_output_dict(result, "risk_task", 2),
        "notification_task": task_output_dict(result, "notification_task", 3),
    }

    return AnalyzeResponse(
        query_type=query_type,
        query=query,
        recipient_name=recipient_name,
        structured_output=structured_output,
        markdown_report=markdown_report,
        report_path=str(report_path),
        warnings=warnings,
    )


async def _async_analysis_task(execution_id: str, query: str, recipient_name: Optional[str] = None) -> None:
    """Background task for async analysis."""
    try:
        result_dict = await async_run_analysis(query, recipient_name)
        await execution_manager.set_result(execution_id, result_dict)
        await execution_manager.update_status(
            execution_id,
            ExecutionStatus.COMPLETED,
            "Analysis completed successfully"
        )
    except Exception as e:
        import traceback
        error_msg = str(e)
        error_tb = traceback.format_exc()
        await execution_manager.update_status(
            execution_id,
            ExecutionStatus.FAILED,
            f"Analysis failed",
            error=error_msg,
            error_traceback=error_tb
        )


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest):
    """Synchronous analysis endpoint (blocking)."""
    try:
        return run_analysis(request.query, request.recipient_name)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/analyze-async", response_model=AnalyzeAsyncResponse)
async def analyze_async(request: AnalyzeAsyncRequest, background_tasks: BackgroundTasks):
    """
    Async analysis endpoint (non-blocking).

    Returns immediately with execution ID. Use /status/{execution_id} to check progress.
    """
    try:
        if not request.query or not request.query.strip():
            raise ValueError("The query field is required.")

        # Create execution context
        context = await execution_manager.create_execution(
            request.query, request.recipient_name
        )

        # Schedule background task
        background_tasks.add_task(
            _async_analysis_task,
            context.execution_id,
            request.query,
            request.recipient_name
        )

        return AnalyzeAsyncResponse(
            execution_id=context.execution_id,
            status=ExecutionStatus.PENDING.value,
            query=request.query,
            message="Analysis queued. Use /status/{execution_id} to check progress.",
        )

    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.error(f"Error creating async analysis: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/status/{execution_id}", response_model=ExecutionStatusResponse)
async def get_status(execution_id: str):
    """
    Get the current status of an analysis execution.

    Args:
        execution_id: Execution identifier from /analyze-async response

    Returns:
        Current execution status with progress information
    """
    context = await execution_manager.get_execution(execution_id)

    if not context:
        raise HTTPException(status_code=404, detail="Execution not found")

    # Build response
    response_data = {
        "execution_id": context.execution_id,
        "status": context.status.value,
        "query": context.query,
        "query_type": context.query_type or None,
        "recipient_name": context.recipient_name,
        "progress_message": context.progress_message,
        "started_at": context.started_at.isoformat() if context.started_at else None,
        "completed_at": context.completed_at.isoformat() if context.completed_at else None,
        "elapsed_seconds": context.elapsed_seconds(),
        "error": context.error,
        "error_traceback": context.error_traceback,
    }

    # Include result if execution is completed
    if context.result:
        response_data["result"] = AnalyzeResponse(**context.result)
    else:
        response_data["result"] = None

    return ExecutionStatusResponse(**response_data)


@app.get("/executions", response_model=ExecutionListResponse)
async def list_executions(status: Optional[str] = None, limit: int = 50):
    """
    List recent execution contexts.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)
        limit: Maximum number to return (default: 50)

    Returns:
        List of execution contexts
    """
    try:
        status_filter = None
        if status:
            status_filter = ExecutionStatus(status)

        contexts = execution_manager.list_executions(
            status=status_filter, limit=limit
        )

        executions = []
        for context in contexts:
            response_data = {
                "execution_id": context.execution_id,
                "status": context.status.value,
                "query": context.query,
                "query_type": context.query_type or None,
                "recipient_name": context.recipient_name,
                "progress_message": context.progress_message,
                "started_at": context.started_at.isoformat() if context.started_at else None,
                "completed_at": context.completed_at.isoformat() if context.completed_at else None,
                "elapsed_seconds": context.elapsed_seconds(),
                "error": context.error,
                "error_traceback": context.error_traceback,
                "result": None,
            }
            executions.append(ExecutionStatusResponse(**response_data))

        return ExecutionListResponse(total=len(contexts), executions=executions)

    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@app.post("/cleanup-old-executions")
async def cleanup_old_executions(max_age_hours: int = 24):
    """
    Clean up completed executions older than max_age_hours.

    Args:
        max_age_hours: Age threshold in hours (default: 24)

    Returns:
        Number of executions cleaned up
    """
    count = execution_manager.cleanup_old_executions(max_age_hours=max_age_hours)
    return {"cleaned_up": count, "message": f"Removed {count} old executions"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "executions": {
            "total": len(execution_manager.executions),
            "running": len(execution_manager.list_executions(ExecutionStatus.RUNNING)),
            "pending": len(execution_manager.list_executions(ExecutionStatus.PENDING)),
        },
    }


def run(host: str = "127.0.0.1", port: int = 8000):
    import uvicorn

    uvicorn.run("latest_ai_flow.api:app", host=host, port=port, log_level="info")


if __name__ == "__main__":
    run()
