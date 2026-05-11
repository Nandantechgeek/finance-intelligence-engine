"""
Storage backend factory and initialization utilities.

This module provides helper functions to instantiate the appropriate storage
backend based on the application configuration. It simplifies the integration
of different storage backends (local, GCP, etc.) into the application.
"""

import logging
from typing import Union

from latest_ai_flow.config import Config
from .storage_tool import StorageBackend, LocalStorageBackend, StorageTool
from .gcp_storage_backend import GCPStorageBackend

logger = logging.getLogger(__name__)


def get_storage_backend() -> StorageBackend:
    """
    Factory function to instantiate the appropriate storage backend.

    Returns the configured storage backend based on Config.STORAGE_MODE.
    Falls back to LocalStorageBackend if configuration is incomplete or
    storage mode is unrecognized.

    Returns:
        StorageBackend: Configured backend instance (LocalStorageBackend or GCPStorageBackend)

    Raises:
        No exceptions - always returns a valid backend instance
    """
    storage_mode = Config.get_storage_mode()

    logger.info(f"Initializing storage backend: {storage_mode}")

    if storage_mode == "gcp":
        # Check if GCP configuration is complete
        if not Config.is_gcp_configured():
            logger.warning(
                "GCP storage mode selected but configuration incomplete. "
                "Falling back to local storage. "
                "Ensure GCP_PROJECT_ID, GCP_BUCKET_NAME, and GCP_CREDENTIALS_PATH are set."
            )
            return LocalStorageBackend()

        try:
            backend = GCPStorageBackend(
                project_id=Config.GCP_PROJECT_ID,
                bucket_name=Config.GCP_BUCKET_NAME,
                credentials_path=Config.GCP_CREDENTIALS_PATH,
            )
            logger.info(
                f"GCP Storage backend initialized: {backend}"
            )
            return backend
        except Exception as e:
            logger.error(f"Failed to initialize GCP backend: {e}. Falling back to local storage.")
            return LocalStorageBackend()

    # Default to local storage for "local" mode or any unrecognized mode
    logger.info("Using local storage backend")
    return LocalStorageBackend()


def create_storage_tool(
    backend: Union[StorageBackend, None] = None
) -> StorageTool:
    """
    Create a StorageTool with the configured or specified backend.

    This helper function creates a StorageTool instance, automatically
    instantiating the appropriate backend if not provided.

    Args:
        backend: Optional StorageBackend instance. If None, uses get_storage_backend()
                to determine the appropriate backend based on config.

    Returns:
        StorageTool: Initialized storage tool with the specified or auto-selected backend

    Example:
        # Auto-select backend from config
        tool = create_storage_tool()

        # Use specific backend
        gcp_backend = GCPStorageBackend(...)
        tool = create_storage_tool(backend=gcp_backend)
    """
    if backend is None:
        backend = get_storage_backend()

    return StorageTool(backend=backend)


# Example usage documentation
"""
USAGE EXAMPLES:

1. Auto-select backend from config:
   ─────────────────────────────────
   from latest_ai_flow.tools.storage_factory import create_storage_tool
   
   tool = create_storage_tool()
   tool.save_file("reports/analysis.md", "Report content...")

2. Use specific backend:
   ──────────────────────
   from latest_ai_flow.tools import GCPStorageBackend
   from latest_ai_flow.tools.storage_factory import create_storage_tool
   
   gcp_backend = GCPStorageBackend(
       project_id="my-project",
       bucket_name="my-bucket",
       credentials_path="/path/to/creds.json"
   )
   tool = create_storage_tool(backend=gcp_backend)
   tool.save_file("reports/analysis.md", "Report content...")

3. In OutputManager (future integration):
   ───────────────────────────────────────
   from latest_ai_flow.tools.storage_factory import get_storage_backend
   
   backend = get_storage_backend()
   # Use backend for file operations
"""
