"""
Async wrappers for crew execution and analysis operations.

Provides:
- Async-friendly interface to synchronous CrewAI pipeline
- Thread pool execution to prevent event loop blocking
- Structured execution flow with logging
"""

import asyncio
import logging
from datetime import datetime
from typing import Optional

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

logger = logging.getLogger(__name__)


async def async_classify_query(query: str) -> tuple[str, str]:
    """
    Async wrapper for query classification.

    Args:
        query: User query string

    Returns:
        Tuple of (query_type, normalized_query)
    """
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, classify_query, query)


async def async_run_crew(
    topic: str, query_type: str
) -> tuple[str, str, str, dict, dict, dict, dict]:
    """
    Async wrapper for crew execution with structured output extraction.

    Runs the sync crew in a thread pool to avoid blocking the event loop.

    Args:
        topic: Analysis topic
        query_type: Type of query

    Returns:
        Tuple of:
        - query_type
        - topic
        - markdown_report
        - research_output
        - news_output
        - risk_output
        - notification_output
    """
    def _execute_crew():
        logger.info(f"Crew execution started for: {topic}")
        result = ResearchCrew().crew().kickoff(
            inputs={"topic": topic, "query_type": query_type}
        )
        logger.info("Crew execution completed")
        return result

    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, _execute_crew)

    # Extract task outputs
    research_output = task_output_dict(result, "research_task", 0)
    news_output = task_output_dict(result, "news_task", 1)
    risk_output = task_output_dict(result, "risk_task", 2)
    notification_output = task_output_dict(result, "notification_task", 3)

    # Validate and log warnings
    warnings = validate_outputs(result, query_type, topic)
    if warnings:
        logger.warning(f"Validation warnings for execution:")
        for warning in warnings:
            logger.warning(f"  {warning}")

    # Build markdown report
    markdown_report = build_markdown_report(result, query_type)
    logger.info("Markdown report generated")

    return (
        query_type,
        topic,
        markdown_report,
        research_output,
        news_output,
        risk_output,
        notification_output,
    )


async def async_save_report(
    report_content: str,
    query_type: str,
    topic: str,
    timestamp: Optional[datetime] = None,
) -> str:
    """
    Async wrapper for report persistence.

    Args:
        report_content: Markdown report content
        query_type: Type of query
        topic: Analysis topic
        timestamp: Optional timestamp

    Returns:
        Path to saved report
    """
    def _save():
        output_manager = OutputManager(Config.OUTPUT_DIR, use_storage_backend=False)
        report_path = output_manager.save_report(
            report_content=report_content,
            query_type=query_type or "unknown",
            topic=topic,
            timestamp=timestamp or datetime.now(),
        )
        return str(report_path)

    loop = asyncio.get_event_loop()
    report_path = await loop.run_in_executor(None, _save)
    logger.info(f"Report saved to: {report_path}")
    return report_path


async def async_run_analysis(
    query: str, recipient_name: Optional[str] = None
) -> dict:
    """
    Complete async analysis pipeline.

    Orchestrates:
    1. Query classification
    2. Crew execution
    3. Output validation
    4. Report generation
    5. Report persistence

    Args:
        query: User query
        recipient_name: Optional recipient

    Returns:
        Analysis result dictionary with:
        - query_type
        - structured_output (research, news, risk, notification)
        - markdown_report
        - report_path
        - warnings
    """
    if not query or not query.strip():
        raise ValueError("The query field is required.")

    # Classify query
    query_type, normalized_query = await async_classify_query(query)
    logger.info(f"Query classified as: {query_type}")

    # Run crew
    (
        query_type,
        topic,
        markdown_report,
        research_output,
        news_output,
        risk_output,
        notification_output,
    ) = await async_run_crew(normalized_query, query_type)

    # Validate outputs (warnings already generated during crew execution)
    # We extract the validation warnings from the structured outputs
    warnings = []
    
    # Check for empty sections (basic validation)
    if not research_output.get("summary", "").strip():
        warnings.append("⚠️ Research summary is empty or too short")
    if not news_output.get("sentiment", "").strip():
        warnings.append("⚠️ Sentiment analysis is empty or too short")
    if not risk_output.get("risks", "").strip():
        warnings.append("⚠️ Risk analysis is empty or too short")
    if not notification_output.get("summary", "").strip():
        warnings.append("⚠️ Recommendation summary is empty or too short")

    # Save report
    report_path = await async_save_report(
        markdown_report, query_type, topic, datetime.now()
    )

    # Compile result
    return {
        "query_type": query_type,
        "query": query,
        "recipient_name": recipient_name,
        "structured_output": {
            "research_task": research_output,
            "news_task": news_output,
            "risk_task": risk_output,
            "notification_task": notification_output,
        },
        "markdown_report": markdown_report,
        "report_path": report_path,
        "warnings": warnings,
    }
