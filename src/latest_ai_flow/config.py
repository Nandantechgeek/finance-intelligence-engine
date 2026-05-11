"""
Configuration module for latest_ai_flow.

Centralizes environment variables, defaults, and deployment settings.
Supports both local development and AMP cloud deployment.
"""

import os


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

    # Storage Configuration
    # Supported modes: "local" (default), "gcp" (future implementation)
    STORAGE_MODE = os.getenv("STORAGE_MODE", "local")

    # Google Cloud Storage Configuration (placeholder for future integration)
    # Set these environment variables to enable GCP storage in future versions:
    #   GCP_PROJECT_ID: Google Cloud Project ID
    #   GCP_BUCKET_NAME: Cloud Storage bucket name
    #   GCP_CREDENTIALS_PATH: Path to service account JSON credentials file
    #
    # Example environment setup:
    #   export GCP_PROJECT_ID="my-project-123"
    #   export GCP_BUCKET_NAME="my-reports-bucket"
    #   export GCP_CREDENTIALS_PATH="/path/to/service-account-key.json"
    #   export STORAGE_MODE="gcp"
    #
    # Note: Credentials file will be loaded dynamically by the storage layer.
    # This configuration is optional and only required when STORAGE_MODE="gcp".
    GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID", "")
    GCP_BUCKET_NAME = os.getenv("GCP_BUCKET_NAME", "")
    GCP_CREDENTIALS_PATH = os.getenv("GCP_CREDENTIALS_PATH", "")

    # Logging Configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    VERBOSE_MODE = os.getenv("VERBOSE_MODE", "true").lower() in ("true", "1", "yes")

    # Validation Thresholds
    CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.6"))
    MIN_SECTION_LENGTH = int(os.getenv("MIN_SECTION_LENGTH", "5"))

    @classmethod
    def get_storage_mode(cls) -> str:
        """
        Get the configured storage mode.
        
        Returns:
            Storage mode: "local" or "gcp" (or defaults to "local" if unrecognized)
        """
        mode = cls.STORAGE_MODE.lower().strip()
        if mode in ("local", "gcp"):
            return mode
        # Default to local if unrecognized
        return "local"

    @classmethod
    def is_gcp_configured(cls) -> bool:
        """
        Check if GCP storage is properly configured.
        
        Returns:
            True if all required GCP settings are present, False otherwise
        """
        return bool(
            cls.GCP_PROJECT_ID 
            and cls.GCP_BUCKET_NAME 
            and cls.GCP_CREDENTIALS_PATH
        )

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
            f"Storage Mode: {cls.get_storage_mode()}",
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
        
        # Storage configuration validation
        if cls.STORAGE_MODE == "gcp":
            # Warn if GCP mode is set but credentials are incomplete
            if not cls.GCP_PROJECT_ID:
                warnings.append("⚠️ Storage mode is set to 'gcp' but GCP_PROJECT_ID is not configured")
            if not cls.GCP_BUCKET_NAME:
                warnings.append("⚠️ Storage mode is set to 'gcp' but GCP_BUCKET_NAME is not configured")
            if not cls.GCP_CREDENTIALS_PATH:
                warnings.append("⚠️ Storage mode is set to 'gcp' but GCP_CREDENTIALS_PATH is not configured")
        
        return warnings

    @classmethod
    def is_gcp_configured(cls) -> bool:
        """
        Check if all required GCP configuration is present.
        
        Used by future storage layer to determine if GCP initialization should proceed.
        This method does NOT validate credentials file existence or permissions.
        
        Returns:
            True if all GCP fields are populated, False otherwise.
        """
        return bool(
            cls.GCP_PROJECT_ID
            and cls.GCP_BUCKET_NAME
            and cls.GCP_CREDENTIALS_PATH
        )

    @classmethod
    def get_storage_mode(cls) -> str:
        """
        Get the current storage mode.
        
        Returns:
            Storage mode string: "local" or "gcp"
        """
        return cls.STORAGE_MODE.lower() if cls.STORAGE_MODE else "local"
