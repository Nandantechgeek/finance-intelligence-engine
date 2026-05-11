# GCP Storage Backend - Integration Guide

## Overview

This guide explains the GCP Storage Backend scaffold that has been added to the project. It provides a lightweight, extensible implementation of the `StorageBackend` interface for Google Cloud Storage.

## Architecture

```
StorageBackend (ABC)
    ├── LocalStorageBackend (fully implemented)
    └── GCPStorageBackend (scaffold - placeholder operations)

StorageTool (facade)
    └── Pluggable backend (switched at runtime based on config)
```

## Files Created

### 1. `src/latest_ai_flow/tools/gcp_storage_backend.py`
Main GCP storage backend implementation.

**Key Components:**
- `GCPStorageBackend` class implementing the `StorageBackend` interface
- Placeholder methods with TODO comments
- `_initialize_client()` method for future credentials setup
- Comprehensive docstrings with implementation examples

**Methods:**
- `save_file(path, content)` - Upload files
- `read_file(path)` - Download files
- `list_files(directory)` - List bucket contents
- `delete_file(path)` - Delete files

### 2. `src/latest_ai_flow/tools/storage_factory.py`
Helper module for backend instantiation and configuration.

**Key Functions:**
- `get_storage_backend()` - Factory function returning configured backend
- `create_storage_tool()` - Create StorageTool with appropriate backend

## Configuration

### Environment Variables

Set these to enable GCP storage (already defined in `config.py`):

```bash
# Enable GCP storage
export STORAGE_MODE="gcp"

# GCP Configuration
export GCP_PROJECT_ID="my-project-123"
export GCP_BUCKET_NAME="my-reports-bucket"
export GCP_CREDENTIALS_PATH="/path/to/service-account-key.json"
```

### Config Methods

**`Config.is_gcp_configured()`** - Check if all GCP fields are populated
```python
if Config.is_gcp_configured():
    backend = GCPStorageBackend(...)
else:
    backend = LocalStorageBackend()
```

**`Config.get_storage_mode()`** - Get normalized storage mode
```python
mode = Config.get_storage_mode()  # Returns "local" or "gcp"
```

## Current Usage (Placeholder Phase)

All operations return placeholder messages. This is intentional - the scaffold is ready for implementation.

```python
from latest_ai_flow.tools import GCPStorageBackend, StorageTool

# Create backend
backend = GCPStorageBackend(
    project_id="my-project",
    bucket_name="my-bucket",
    credentials_path="/path/to/creds.json"
)

# Wrap in StorageTool
tool = StorageTool(backend=backend)

# All operations return placeholder responses
result = tool.save_file("reports/analysis.md", "content")
# Output: "[PLACEHOLDER] Would upload file to GCS at: reports/analysis.md"
```

### Factory Helper (Recommended)

```python
from latest_ai_flow.tools.storage_factory import create_storage_tool

# Auto-selects backend based on Config.STORAGE_MODE
tool = create_storage_tool()

# Operations work the same way
result = tool.save_file("reports/analysis.md", "content")
```

## Future Implementation Steps

### Step 1: Install Dependencies
```bash
pip install google-cloud-storage google-auth
```

### Step 2: Uncomment Client Initialization
In `gcp_storage_backend.py`, change:
```python
# TODO: Initialize GCP client when credentials are available
# self._initialize_client()
```

To:
```python
self._initialize_client()  # Now active
```

### Step 3: Implement `_initialize_client()`
Replace the placeholder with actual credentials loading:

```python
def _initialize_client(self) -> None:
    """Initialize Google Cloud Storage client."""
    from google.oauth2 import service_account
    from google.cloud import storage

    try:
        credentials = service_account.Credentials.from_service_account_file(
            self.credentials_path
        )
        self.client = storage.Client(
            credentials=credentials,
            project=self.project_id
        )
        logger.info("GCP client initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize GCP client: {e}")
        raise
```

### Step 4: Implement Storage Methods
Replace placeholder implementations in each method with actual GCP API calls:

**Example for `save_file()`:**
```python
def save_file(self, path: str, content: str) -> str:
    try:
        bucket = self.client.bucket(self.bucket_name)
        blob = bucket.blob(path)
        blob.upload_from_string(content)
        logger.info(f"File uploaded to {path} ({len(content)} bytes)")
        return f"File saved to GCS: {path}"
    except Exception as e:
        logger.error(f"Upload failed for {path}: {e}")
        return f"Error uploading to GCS: {str(e)}"
```

### Step 5: Add Error Handling
- Handle 404 errors for missing objects
- Handle permission errors
- Add retry logic for transient failures
- Implement logging for operations

### Step 6: Update OutputManager (Optional)
If `OutputManager` should support GCP:

```python
from latest_ai_flow.tools.storage_factory import create_storage_tool

class OutputManager:
    def __init__(self, storage_dir: str):
        self.storage_tool = create_storage_tool()
        # Rest of init...
```

### Step 7: Add Unit Tests
```python
from unittest.mock import MagicMock, patch
from latest_ai_flow.tools import GCPStorageBackend

def test_save_file_with_mock_client():
    backend = GCPStorageBackend(...)
    backend.client = MagicMock()  # Mock the client
    
    result = backend.save_file("test.md", "content")
    backend.client.bucket.assert_called_with("my-bucket")
```

## Backward Compatibility

✅ **Local storage remains default and fully functional**
✅ **No breaking changes to existing code**
✅ **No new required dependencies**
✅ **Graceful fallback if GCP config incomplete**
✅ **Can coexist with local storage**

## Best Practices

### 1. Configuration Validation
Always check `Config.is_gcp_configured()` before using GCP:
```python
if Config.is_gcp_configured():
    backend = GCPStorageBackend(...)
else:
    logger.warning("GCP config incomplete, using local storage")
    backend = LocalStorageBackend()
```

### 2. Use Factory Pattern
Let `get_storage_backend()` handle backend selection:
```python
from latest_ai_flow.tools.storage_factory import get_storage_backend

backend = get_storage_backend()  # Smart selection
```

### 3. Fallback on Error
The factory function automatically falls back to local storage on initialization errors:
```python
backend = get_storage_backend()  # Returns LocalStorageBackend if GCP init fails
```

### 4. Logging
Monitor logs for storage operations:
```
INFO: Initializing storage backend: gcp
INFO: GCP Storage backend initialized: GCPStorageBackend(...)
```

## Deployment Considerations

### Local Development
```bash
export STORAGE_MODE="local"  # No GCP dependencies needed
```

### Production with GCP
```bash
export STORAGE_MODE="gcp"
export GCP_PROJECT_ID="prod-project"
export GCP_BUCKET_NAME="prod-reports"
export GCP_CREDENTIALS_PATH="/secure/path/to/service-account.json"
```

### Service Account Setup
```bash
# Create service account in GCP
gcloud iam service-accounts create reports-backend
gcloud projects add-iam-policy-binding PROJECT_ID \
    --member="serviceAccount:reports-backend@PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/storage.objectAdmin"

# Generate and download JSON key
gcloud iam service-accounts keys create service-account-key.json \
    --iam-account=reports-backend@PROJECT_ID.iam.gserviceaccount.com
```

## Troubleshooting

### "GCP storage mode selected but configuration incomplete"
**Solution:** Set all three environment variables:
- `GCP_PROJECT_ID`
- `GCP_BUCKET_NAME`
- `GCP_CREDENTIALS_PATH`

### "Failed to initialize GCP client"
**Solution:** Check that:
1. Credentials file path is correct and readable
2. Service account has appropriate permissions
3. `google-cloud-storage` is installed: `pip install google-cloud-storage`

### Using local storage in production
**Solution:** It's fine! Just set `STORAGE_MODE="local"` and ensure `OUTPUT_DIR` points to a persistent storage location (e.g., mounted volume).

## Quick Reference

| Task | Code |
|------|------|
| Get configured backend | `from latest_ai_flow.tools.storage_factory import get_storage_backend`<br>`backend = get_storage_backend()` |
| Create storage tool | `from latest_ai_flow.tools.storage_factory import create_storage_tool`<br>`tool = create_storage_tool()` |
| Check GCP config | `from latest_ai_flow.config import Config`<br>`if Config.is_gcp_configured(): ...` |
| Manual GCP backend | `from latest_ai_flow.tools import GCPStorageBackend`<br>`backend = GCPStorageBackend(proj, bucket, creds)` |

## Support

For questions or issues during implementation, refer to:
- `AGENTS.md` - CrewAI reference documentation
- `src/latest_ai_flow/config.py` - Configuration source
- `src/latest_ai_flow/tools/storage_*.py` - Implementation files
- `/memories/repo/gcp-storage-extension.md` - Implementation notes
