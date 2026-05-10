"""
Configuration module for latest_ai_flow.

Centralizes environment variables, defaults, and deployment settings.
Supports both local development and AMP cloud deployment.
"""

import os
from typing import Optional


class Config:
    """Application configuration from environment variables and defaults."""

    # Environment detection
    IS_AMP_DEPLOYMENT = os.getenv("CREWAI_AMP", "").lower() in ("true", "1", "yes")
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")  # "development" or "production"

    # LLM Configuration
    LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-4o-mini")
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2000"))

    # Default Query Topic (used only if no --topic provided)
    DEFAULT_TOPIC = os.getenv(
        "DEFAULT_TOPIC",
        "Fast growing non banking finance companies listed in India in 2025 and 2026"
    )

    # Output Configuration
    OUTPUT_DIR = os.getenv("OUTPUT_DIR", "outputs")
    PRESERVE_REPORT_TIMESTAMPS = os.getenv("PRESERVE_REPORT_TIMESTAMPS", "true").lower() in ("true", "1", "yes")

    # Logging Configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    VERBOSE_MODE = os.getenv("VERBOSE_MODE", "true").lower() in ("true", "1", "yes")

    # Validation Thresholds
    CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.6"))
    MIN_SECTION_LENGTH = int(os.getenv("MIN_SECTION_LENGTH", "5"))

    @classmethod
    def get_startup_info(cls) -> str:
        """Return formatted startup information for logging."""
        lines = [
            "═" * 60,
            "CrewAI Research Flow - Startup Configuration",
            "═" * 60,
            f"Environment: {cls.ENVIRONMENT}",
            f"AMP Deployment: {cls.IS_AMP_DEPLOYMENT}",
            f"LLM Model: {cls.LLM_MODEL}",
            f"Default Topic: {cls.DEFAULT_TOPIC[:50]}..." if len(cls.DEFAULT_TOPIC) > 50 else f"Default Topic: {cls.DEFAULT_TOPIC}",
            f"Output Directory: {cls.OUTPUT_DIR}",
            f"Verbose Mode: {cls.VERBOSE_MODE}",
            "═" * 60,
        ]
        return "\n".join(lines)

    @classmethod
    def validate_environment(cls) -> list[str]:
        """Check for required environment variables and return warnings."""
        warnings = []
        
        if not os.getenv("OPENAI_API_KEY") and not os.getenv("ANTHROPIC_API_KEY") and not os.getenv("GROQ_API_KEY"):
            warnings.append("⚠️ No LLM API key found (OPENAI_API_KEY, ANTHROPIC_API_KEY, or GROQ_API_KEY)")
        
        return warnings
