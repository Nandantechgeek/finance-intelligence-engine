def filter_buzzwords(text: str) -> str:
    """Remove or flag generic financial buzzwords and boilerplate phrases."""
    if not text:
        return text
    # List of common buzzwords/phrases to flag or reduce
    buzzwords = [
        "attractive investment opportunity", "favorable changes", "game changer", "cutting-edge", "synergy", "robust growth", "unprecedented", "paradigm shift", "leveraging", "innovative solutions", "holistic approach", "stakeholder engagement", "value proposition", "scalable", "disruptive", "empower", "best-in-class", "world-class", "dynamic market", "unleash potential", "unparalleled", "seamless integration", "strategic expansion", "drive towards digitalization", "corporate sustainability goals", "key challenges include", "maintain a competitive edge", "set for continued growth", "attractive investment", "market momentum", "sector momentum", "market stability", "financial outcomes", "growth trajectory", "market dynamics", "sector sentiment", "sector overview", "market outlook", "growth drivers", "key risks", "leading companies"
    ]
    # Remove or flag buzzwords
    for word in buzzwords:
        text = re.sub(rf"\\b{re.escape(word)}\\b", "[generic removed]", text, flags=re.IGNORECASE)
    # Optionally, flag if too many buzzwords were removed
    if text.count("[generic removed]") > 2:
        text += "\n\n⚠️ Too much generic language detected. Please provide more sector-specific, realistic details."
    return text
from argparse import ArgumentParser
import re
import logging

from pydantic import BaseModel

from crewai.flow import Flow, listen, start

from latest_ai_flow.config import Config
from latest_ai_flow.output_manager import OutputManager
from latest_ai_flow.crews.content_crew.content_crew import ResearchCrew

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class QueryType:
    STOCK_TICKER = "stock_ticker"
    COMPANY_ANALYSIS = "company_analysis"
    SECTOR_ANALYSIS = "sector_analysis"
    COMPARISON = "comparison"
    MARKET_TREND = "market_trend"


def classify_query(query: str) -> tuple[str, str]:
    """
    Classify user query and return (query_type, normalized_query).
    
    Returns:
        Tuple of (query_type, normalized_query)
    """
    query = query.strip()
    
    if not query:
        return QueryType.MARKET_TREND, "stock market trends"
    
    query_lower = query.lower()
    
    if re.match(r"^[A-Z]{1,5}(\s+(Inc|Ltd|Corp|Inc\.))?$", query):
        return QueryType.STOCK_TICKER, query.upper()
    
    if " vs " in query_lower or " vs. " in query_lower:
        return QueryType.COMPARISON, query
    
    if any(keyword in query_lower for keyword in ["sector", "industry", "market analysis", "trending", "growing", "companies in"]):
        return QueryType.SECTOR_ANALYSIS, query
    
    if any(keyword in query_lower for keyword in ["price", "dividend", "earnings", "financial", "performance"]):
        return QueryType.COMPANY_ANALYSIS, query
    
    if any(keyword in query_lower for keyword in ["trend", "forecast", "outlook", "market movement", "volatility"]):
        return QueryType.MARKET_TREND, query
    
    if any(keyword in query_lower for keyword in ["company", "stock", "ticker", "firm", "corporation"]):
        return QueryType.COMPANY_ANALYSIS, query
    
    return QueryType.SECTOR_ANALYSIS, query


class ResearchFlowState(BaseModel):
    topic: str = ""
    query_type: str = ""
    report: str = ""
    report_path: str = ""


def task_output_dict(result, task_name: str, fallback_index: int) -> dict[str, str]:
    for task in result.tasks_output:
        task_name_attr = getattr(task, "name", None) or getattr(task, "task_name", None)
        if task_name_attr == task_name:
            return task.to_dict()

    if len(result.tasks_output) > fallback_index:
        task = result.tasks_output[fallback_index]
        return task.to_dict() if hasattr(task, "to_dict") else {}

    return {}


def is_empty_section(text: str) -> bool:
    """Check if a section is effectively empty."""
    min_length = Config.MIN_SECTION_LENGTH
    return not text or len(text.strip()) < min_length or text.strip().lower() in ["n/a", "none", "unknown", "na"]


def is_hallucinated_company(company_text: str, query: str) -> bool:
    """Detect likely hallucinated company names by checking relevance to query."""
    if not company_text or len(company_text.strip()) < 2:
        return False
    
    company_lower = company_text.lower()
    query_lower = query.lower()
    
    # If it's a known placeholder, it's likely hallucinated
    placeholders = ["company", "firm", "organization", "business", "entity", "unnamed", "fictional"]
    if any(placeholder in company_lower for placeholder in placeholders):
        return True
    
    # For sector queries, check if the response looks like a single company instead of sector
    # (e.g., contains "inc.", "ltd", "corp", "llc" which are company suffixes)
    company_suffixes = [" inc.", " ltd", " corp", " llc", " plc", " sa", " ag", " gmbh"]
    has_company_suffix = any(suffix in company_lower for suffix in company_suffixes)
    
    # If query is about a sector/industry but company text has company-like suffixes,
    # it might be hallucinating a single company for a sector query
    is_sector_query = "sector" in query_lower or "industry" in query_lower
    
    return has_company_suffix and is_sector_query


def get_confidence_score(data: dict) -> float:
    """Extract confidence score from task output."""
    score = data.get("confidence_score")
    if isinstance(score, (int, float)):
        return float(score)
    return 1.0  # Default to high confidence if not provided


def validate_outputs(result, query_type: str, query: str) -> list[str]:
    """
    Validate agent outputs and return list of warnings.
    
    Returns:
        List of validation warnings (empty if all checks pass)
    """
    warnings = []
    
    research = task_output_dict(result, "research_task", 0)
    news = task_output_dict(result, "news_task", 1)
    risk = task_output_dict(result, "risk_task", 2)
    notification = task_output_dict(result, "notification_task", 3)
    
    # Check for empty sections
    if is_empty_section(research.get("summary", "")):
        warnings.append("⚠️ Research summary is empty or too short")
    
    if is_empty_section(news.get("sentiment", "")):
        warnings.append("⚠️ Sentiment analysis is empty or too short")
    
    if is_empty_section(risk.get("risks", "")):
        warnings.append("⚠️ Risk analysis is empty or too short")
    
    if is_empty_section(notification.get("summary", "")):
        warnings.append("⚠️ Recommendation summary is empty or too short")
    
    # Check for hallucinated company names (especially for sector queries)
    company_text = research.get("company", "")
    if query_type == QueryType.SECTOR_ANALYSIS and is_hallucinated_company(company_text, query):
        warnings.append("⚠️ Company field may contain hallucinated single company instead of sector overview")
    
    # Check for low confidence scores
    research_confidence = get_confidence_score(research)
    news_confidence = get_confidence_score(news)
    risk_confidence = get_confidence_score(risk)
    notification_confidence = get_confidence_score(notification)
    
    confidence_threshold = Config.CONFIDENCE_THRESHOLD
    if research_confidence < confidence_threshold:
        warnings.append(f"⚠️ Research confidence is low ({research_confidence:.2f})")
    
    if news_confidence < confidence_threshold:
        warnings.append(f"⚠️ News sentiment confidence is low ({news_confidence:.2f})")
    
    if risk_confidence < confidence_threshold:
        warnings.append(f"⚠️ Risk assessment confidence is low ({risk_confidence:.2f})")
    
    if notification_confidence < confidence_threshold:
        warnings.append(f"⚠️ Recommendation confidence is low ({notification_confidence:.2f})")
    
    return warnings


def build_markdown_report(result, query_type: str = None) -> str:
    research = task_output_dict(result, "research_task", 0)
    news = task_output_dict(result, "news_task", 1)
    risk = task_output_dict(result, "risk_task", 2)
    notification = task_output_dict(result, "notification_task", 3)

    if query_type == QueryType.SECTOR_ANALYSIS:
        report_lines = [
            "# Sector Analysis Report",
            "",
            "## Sector Overview",
            "",
            filter_buzzwords(research.get("summary", "").strip() or "N/A"),
            "",
            "## Leading Companies",
            "",
            filter_buzzwords(research.get("company", "").strip() or "N/A"),
            "",
            "## Growth Drivers",
            "",
            filter_buzzwords(research.get("opportunities", "").strip() or "N/A"),
            "",
            "## Key Risks",
            "",
            filter_buzzwords(risk.get("risks", "").strip() or "N/A"),
            "",
            "## Market Outlook",
            "",
            filter_buzzwords(notification.get("summary", "").strip() or "N/A"),
            "",
            f"**Confidence Score:** {notification.get('confidence_score', 'N/A')}",
        ]
    else:
        report_lines = [
            "# Stock Analysis Report",
            "",
            "## Company Overview",
            "",
            research.get("summary", "").strip() or "N/A",
            "",
            "## Catalysts",
            "",
            research.get("opportunities", "").strip() or "N/A",
            "",
            "## Key Risks",
            "",
            risk.get("risks", "").strip() or "N/A",
            "",
            "## Market Sentiment",
            "",
            news.get("sentiment", "").strip() or "N/A",
            "",
            "## Recommendation Summary",
            "",
            notification.get("summary", "").strip() or "N/A",
            "",
            f"**Confidence Score:** {notification.get('confidence_score', 'N/A')}",
        ]

    return "\n".join(report_lines)


class LatestAiFlow(Flow[ResearchFlowState]):

    @start()
    def prepare_topic(self):
        if not self.state.topic:
            self.state.topic = Config.DEFAULT_TOPIC
        
        self.state.query_type, self.state.topic = classify_query(self.state.topic)
        
        logger.info(f"Query classified as: {self.state.query_type}")
        logger.info(f"Topic normalized to: {self.state.topic}")

    @listen(prepare_topic)
    def run_research(self):
        from datetime import datetime

        logger.info(f"Starting research crew for: {self.state.topic}")
        
        result = ResearchCrew().crew().kickoff(
            inputs={
                "topic": self.state.topic,
                "query_type": self.state.query_type,
            }
        )
        
        logger.info("Research crew execution completed")
        
        # Validate outputs before generating report
        warnings = validate_outputs(result, self.state.query_type, self.state.topic)
        if warnings:
            logger.warning("Validation warnings detected:")
            for warning in warnings:
                logger.warning(f"  {warning}")
        else:
            logger.info("All validation checks passed")
        
        self.state.report = build_markdown_report(result, self.state.query_type)
        logger.info("Markdown report generated")

        output_manager = OutputManager(Config.OUTPUT_DIR)
        report_path = output_manager.save_report(
            report_content=self.state.report,
            query_type=self.state.query_type or "unknown",
            topic=self.state.topic,
            timestamp=datetime.now(),
        )

        self.state.report_path = str(report_path)
        logger.info(f"Report saved to: {self.state.report_path}")

    @listen(run_research)
    def summarize(self):
        logger.info(f"Flow completed. Report available at: {self.state.report_path}")


def kickoff(topic: str | None = None):
    # Log startup configuration
    logger.info(Config.get_startup_info())
    
    # Check for environment warnings
    env_warnings = Config.validate_environment()
    if env_warnings:
        for warning in env_warnings:
            logger.warning(warning)
    
    if topic is None:
        parser = ArgumentParser()
        parser.add_argument("--topic", type=str, help="Stock/company topic to analyze")
        args, _ = parser.parse_known_args()
        topic = args.topic

    inputs = {}
    if topic:
        logger.info(f"Processing query: {topic}")
        inputs["topic"] = topic
    else:
        logger.info(f"Using default topic: {Config.DEFAULT_TOPIC[:60]}...")

    logger.info("Initializing CrewAI flow...")
    LatestAiFlow().kickoff(inputs=inputs if inputs else None)
    logger.info("CrewAI flow execution finished")


if __name__ == "__main__":
    kickoff()