"""
Example usage of GCP Storage Backend scaffold.

This file demonstrates different ways to use the GCP storage backend,
from simple placeholder operations to future production usage.
"""

from latest_ai_flow.config import Config
from latest_ai_flow.tools import (
    GCPStorageBackend,
    StorageTool,
    LocalStorageBackend,
    get_storage_backend,
    create_storage_tool,
)


def example_1_placeholder_operations():
    """Example 1: Placeholder operations (current behavior)."""
    print("\n=== Example 1: Placeholder Operations ===")

    backend = GCPStorageBackend(
        project_id="my-project",
        bucket_name="my-reports-bucket",
        credentials_path="/path/to/service-account.json"
    )

    # All operations return placeholder messages
    print("\nSaving file:")
    result = backend.save_file("reports/2025/analysis.md", "Report content")
    print(f"  Result: {result}")

    print("\nReading file:")
    result = backend.read_file("reports/2025/analysis.md")
    print(f"  Result: {result}")

    print("\nListing files:")
    result = backend.list_files("reports/2025/")
    print(f"  Result: {result}")

    print("\nDeleting file:")
    result = backend.delete_file("reports/2025/old_report.md")
    print(f"  Result: {result}")


def example_2_storage_tool_wrapper():
    """Example 2: Using GCPStorageBackend via StorageTool wrapper."""
    print("\n=== Example 2: Using StorageTool Wrapper ===")

    # Create backend
    backend = GCPStorageBackend(
        project_id="my-project",
        bucket_name="my-reports-bucket",
        credentials_path="/path/to/service-account.json"
    )

    # Wrap in StorageTool
    tool = StorageTool(backend=backend)

    # Use the tool (same interface as before)
    report_content = "# Stock Analysis Report\n\nSample report content..."
    result = tool.save_file("reports/AAPL_analysis.md", report_content)
    print(f"Save result: {result}")

    # List files
    files = tool.list_files("reports/")
    print(f"Files: {files}")


def example_3_factory_pattern():
    """Example 3: Using factory pattern for automatic backend selection."""
    print("\n=== Example 3: Factory Pattern (Recommended) ===")

    # Set environment variables first:
    # export STORAGE_MODE="gcp"
    # export GCP_PROJECT_ID="my-project"
    # export GCP_BUCKET_NAME="my-bucket"
    # export GCP_CREDENTIALS_PATH="/path/to/creds.json"

    # Factory automatically selects backend based on config
    tool = create_storage_tool()

    print(f"Storage mode: {Config.get_storage_mode()}")
    print(f"GCP configured: {Config.is_gcp_configured()}")

    # Use the tool (factory selected appropriate backend)
    result = tool.save_file("reports/stock_analysis.md", "Report content")
    print(f"Save result: {result}")


def example_4_conditional_backend_selection():
    """Example 4: Conditional backend selection based on config."""
    print("\n=== Example 4: Conditional Backend Selection ===")

    # Check if GCP is properly configured
    if Config.is_gcp_configured():
        print("GCP is configured - using GCPStorageBackend")
        backend = GCPStorageBackend(
            project_id=Config.GCP_PROJECT_ID,
            bucket_name=Config.GCP_BUCKET_NAME,
            credentials_path=Config.GCP_CREDENTIALS_PATH
        )
    else:
        print("GCP not configured or incomplete - using LocalStorageBackend")
        backend = LocalStorageBackend()

    tool = StorageTool(backend=backend)
    result = tool.save_file("reports/analysis.md", "Content")
    print(f"Result: {result}")


def example_5_get_storage_backend_factory():
    """Example 5: Using get_storage_backend() factory function."""
    print("\n=== Example 5: get_storage_backend() Factory ===")

    # This function intelligently selects the backend
    backend = get_storage_backend()

    print(f"Selected backend: {backend.__class__.__name__}")
    print(f"Backend info: {backend}")

    # Use it with StorageTool
    tool = StorageTool(backend=backend)
    result = tool.save_file("reports/analysis.md", "Report content")
    print(f"Save result: {result}")


def example_6_multiple_backends():
    """Example 6: Using different backends in same application."""
    print("\n=== Example 6: Multiple Backends ===")

    # Local storage for development
    local_backend = LocalStorageBackend()
    local_tool = StorageTool(backend=local_backend)

    print("Local storage save:")
    result = local_tool.save_file("output/local_report.md", "Local content")
    print(f"  {result}")

    # GCP backend for testing (returns placeholders)
    gcp_backend = GCPStorageBackend(
        project_id="test-project",
        bucket_name="test-bucket",
        credentials_path="/test/creds.json"
    )
    gcp_tool = StorageTool(backend=gcp_backend)

    print("\nGCP storage save (placeholder):")
    result = gcp_tool.save_file("output/gcp_report.md", "GCP content")
    print(f"  {result}")


def example_7_production_setup():
    """Example 7: Production setup with environment variables."""
    print("\n=== Example 7: Production Setup ===")

    print("\nRequired environment variables for production:")
    print("  STORAGE_MODE=gcp")
    print("  GCP_PROJECT_ID=my-production-project")
    print("  GCP_BUCKET_NAME=production-reports-bucket")
    print("  GCP_CREDENTIALS_PATH=/secure/path/to/service-account.json")

    print("\nWith these variables set:")
    print("  - create_storage_tool() will automatically use GCPStorageBackend")
    print("  - get_storage_backend() will return GCPStorageBackend instance")
    print("  - LocalStorageBackend will be fallback if GCP init fails")

    # In production, you would simply do:
    # tool = create_storage_tool()
    # And it would work with GCP automatically


def example_8_error_handling():
    """Example 8: Error handling with fallback."""
    print("\n=== Example 8: Error Handling ===")

    # This demonstrates how factory handles errors gracefully
    print("\nScenario: GCP_PROJECT_ID missing")
    print("  Config.is_gcp_configured() returns: False")
    print("  get_storage_backend() falls back to: LocalStorageBackend")
    print("  No errors raised - application continues normally")

    print("\nScenario: Invalid credentials file path")
    print("  GCPStorageBackend initialization will log error")
    print("  get_storage_backend() catches error and falls back to: LocalStorageBackend")
    print("  Application continues with local storage")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("GCP Storage Backend - Usage Examples")
    print("="*60)

    # Run examples
    example_1_placeholder_operations()
    example_2_storage_tool_wrapper()
    example_3_factory_pattern()
    example_4_conditional_backend_selection()
    example_5_get_storage_backend_factory()
    example_6_multiple_backends()
    example_7_production_setup()
    example_8_error_handling()

    print("\n" + "="*60)
    print("Examples completed. See code for more details.")
    print("="*60)
