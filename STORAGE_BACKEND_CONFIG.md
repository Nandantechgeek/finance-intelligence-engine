# Storage Backend Configuration Guide

## Overview

This document explains how to configure and use the storage backend system in the CrewAI Finance Analysis project. The system allows seamless switching between local storage and Google Cloud Storage (GCP) without code changes.

## Quick Start

### Default Configuration (Local Storage)

By default, the application uses **local filesystem storage**. No additional configuration required.

```bash
# Run with default local storage
python -m latest_ai_flow
```

## Storage Modes

### 1. Local Storage (Default)

**Mode Identifier:** `local`

**Requirements:** None

**Description:** Uses the local filesystem to store reports. Ideal for development and testing.

**Configuration:**
```bash
# Explicitly set local storage (optional, this is the default)
export STORAGE_MODE=local
```

**Behavior:**
- Reports are saved to the directory specified by `OUTPUT_DIR` (default: `outputs/`)
- Directory structure: `outputs/<query_type>/<timestamp>.md`
- Index file: `outputs/index.json`

### 2. GCP Storage (Future)

**Mode Identifier:** `gcp`

**Requirements:**
- Google Cloud Storage bucket
- Service account credentials
- All required environment variables set

**Description:** Uses Google Cloud Storage for centralized, scalable report storage.

**Configuration:**

```bash
# Set storage mode to GCP
export STORAGE_MODE=gcp

# Google Cloud Project ID
export GCP_PROJECT_ID=my-project-123

# Cloud Storage bucket name
export GCP_BUCKET_NAME=my-reports-bucket

# Path to service account credentials JSON file
export GCP_CREDENTIALS_PATH=/path/to/service-account-key.json
```

**Example `.env` file:**
```
STORAGE_MODE=gcp
GCP_PROJECT_ID=my-finance-project
GCP_BUCKET_NAME=finance-reports
GCP_CREDENTIALS_PATH=./credentials/gcp-service-account.json

# Other configuration
LLM_MODEL=openai/gpt-4o-mini
OUTPUT_DIR=outputs
```

## Configuration Variables

### Core Storage Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `STORAGE_MODE` | `local` | Storage backend to use: `local` or `gcp` |

### GCP-Specific Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GCP_PROJECT_ID` | Yes (when using GCP) | Google Cloud Project ID |
| `GCP_BUCKET_NAME` | Yes (when using GCP) | Cloud Storage bucket name |
| `GCP_CREDENTIALS_PATH` | Yes (when using GCP) | Path to service account JSON credentials file |

## Fallback Behavior

The system implements **graceful fallback** to ensure reliability:

1. **Local Storage (Primary):** Works out-of-the-box, no dependencies
2. **GCP Storage (Secondary):** Attempts to use if `STORAGE_MODE=gcp` and credentials are configured
3. **Automatic Fallback:** If GCP initialization fails, automatically reverts to local storage

### Fallback Scenarios

| Scenario | Behavior |
|----------|----------|
| `STORAGE_MODE=gcp` but GCP vars are not set | Logs warning, falls back to local storage |
| `STORAGE_MODE=gcp` but credentials file is missing | Logs error, falls back to local storage |
| `STORAGE_MODE=gcp` but GCP client initialization fails | Logs error, falls back to local storage |
| Any other error during GCP operations | Logs error, switches to local storage for that operation |

## Usage Examples

### Example 1: Local Development (Default)

```bash
cd /path/to/latest_ai_flow

# No configuration needed - uses local storage automatically
python -m latest_ai_flow --topic "APPLE stock analysis"
```

Reports are saved to: `outputs/company_analysis/2026_05_11_14_30_45.md`

### Example 2: Using GCP Storage

```bash
# Set up GCP credentials (one-time setup)
export STORAGE_MODE=gcp
export GCP_PROJECT_ID=my-finance-project
export GCP_BUCKET_NAME=research-reports
export GCP_CREDENTIALS_PATH=~/.gcp/service-account.json

# Run analysis - reports automatically saved to GCP
python -m latest_ai_flow --topic "Sector analysis: FinTech"
```

### Example 3: Docker Deployment with Environment Variables

```dockerfile
FROM python:3.10

WORKDIR /app
COPY . .

# Install dependencies
RUN uv install

# Set environment variables at runtime via docker run or docker-compose
ENV STORAGE_MODE=gcp
ENV GCP_PROJECT_ID=production-project
ENV GCP_BUCKET_NAME=prod-reports
ENV GCP_CREDENTIALS_PATH=/app/credentials/gcp-key.json

CMD ["python", "-m", "latest_ai_flow"]
```

### Example 4: Programmatic Usage

```python
from latest_ai_flow.output_manager import OutputManager
from latest_ai_flow.config import Config

# Initialize with configurable storage backend (enabled by default)
output_manager = OutputManager(use_storage_backend=True)

# Save report - uses backend specified in STORAGE_MODE environment variable
report_path = output_manager.save_report(
    report_content="# Analysis Report\n\nContent here...",
    query_type="sector_analysis",
    topic="FinTech companies",
)

# Or force local storage regardless of STORAGE_MODE config
output_manager_local = OutputManager(use_storage_backend=False)
report_path = output_manager_local.save_report(
    report_content="# Analysis Report\n\nContent here...",
    query_type="company_analysis",
    topic="Apple Inc.",
)
```

## Configuration Methods

### Method 1: Environment Variables (Recommended)

```bash
# Unix/Linux/Mac
export STORAGE_MODE=gcp
export GCP_PROJECT_ID=my-project
export GCP_BUCKET_NAME=my-bucket
export GCP_CREDENTIALS_PATH=./credentials.json

# Windows PowerShell
$env:STORAGE_MODE = "gcp"
$env:GCP_PROJECT_ID = "my-project"
$env:GCP_BUCKET_NAME = "my-bucket"
$env:GCP_CREDENTIALS_PATH = ".\credentials.json"
```

### Method 2: .env File

Create a `.env` file in the project root:

```
# Storage Configuration
STORAGE_MODE=gcp
GCP_PROJECT_ID=my-project-123
GCP_BUCKET_NAME=my-reports-bucket
GCP_CREDENTIALS_PATH=./credentials/gcp-service-account.json

# Other Configuration
LLM_MODEL=openai/gpt-4o-mini
OUTPUT_DIR=outputs
LOG_LEVEL=INFO
```

**Note:** The `.env` file is loaded by the configuration system automatically.

### Method 3: Python Configuration

```python
import os

# Set before importing any other modules
os.environ['STORAGE_MODE'] = 'gcp'
os.environ['GCP_PROJECT_ID'] = 'my-project'
os.environ['GCP_BUCKET_NAME'] = 'my-bucket'
os.environ['GCP_CREDENTIALS_PATH'] = '/path/to/credentials.json'

# Now import and use the application
from latest_ai_flow.main import kickoff

kickoff(topic="APPLE stock analysis")
```

## Architecture

### Storage Interface

All storage backends implement the `StorageBackend` abstract base class:

```python
class StorageBackend(ABC):
    @abstractmethod
    def save_file(self, path: str, content: str) -> str: ...
    
    @abstractmethod
    def read_file(self, path: str) -> str: ...
    
    @abstractmethod
    def list_files(self, directory: str) -> List[str]: ...
    
    @abstractmethod
    def delete_file(self, path: str) -> str: ...
```

### Backend Implementations

- **LocalStorageBackend:** File operations on local filesystem (production-ready)
- **GCPStorageBackend:** Google Cloud Storage adapter (scaffold for future use)

### Component Integration

```
main.py
  ↓
OutputManager (with configurable backend)
  ↓
storage_factory.get_storage_backend()
  ↓
[LocalStorageBackend | GCPStorageBackend]
  ↓
[Local Filesystem | Google Cloud Storage]
```

## Checking Storage Configuration

### View Current Configuration

The application logs the storage mode on startup:

```bash
$ python -m latest_ai_flow --topic "test"
2026-05-11 14:30:45 - latest_ai_flow.config - INFO - Storage Mode: local
```

### Programmatic Check

```python
from latest_ai_flow.config import Config

# Get current storage mode
mode = Config.get_storage_mode()
print(f"Storage Mode: {mode}")  # Output: "local" or "gcp"

# Check if GCP is configured
if Config.is_gcp_configured():
    print("GCP is fully configured")
else:
    print("GCP is not configured, using local storage")
```

## Troubleshooting

### Issue: "Falling back to local storage"

**Cause:** GCP backend failed to initialize

**Solutions:**
1. Check that `GCP_PROJECT_ID`, `GCP_BUCKET_NAME`, and `GCP_CREDENTIALS_PATH` are all set
2. Verify credentials file exists and is valid JSON
3. Check that credentials file has proper Google Cloud permissions
4. Review application logs for specific error messages

### Issue: Reports not appearing in GCP bucket

**Cause:** GCP backend not initialized correctly

**Solutions:**
1. Verify `STORAGE_MODE=gcp` is set
2. Check all GCP variables are configured
3. Test credentials file directly with gcloud CLI
4. Ensure service account has `storage.objects.create` permission

### Issue: Cannot read GCP credentials file

**Cause:** File path is incorrect or file doesn't exist

**Solutions:**
1. Use absolute path instead of relative path
2. Verify file permissions (readable by application process)
3. Check file encoding is UTF-8 and is valid JSON
4. On Windows, use forward slashes or raw strings: `r"C:\path\to\credentials.json"`

## Best Practices

1. **Development:** Use local storage (default) for faster iteration
2. **Staging:** Test GCP storage with test bucket and limited credentials
3. **Production:** Use GCP storage with properly scoped service account credentials
4. **Security:** Never commit credentials files to version control
5. **Monitoring:** Enable logging (`LOG_LEVEL=DEBUG`) to track storage operations
6. **Backups:** Regularly backup reports from your storage backend

## Future Enhancements

- Support for AWS S3 storage
- Azure Blob Storage support
- Configurable storage credentials rotation
- Multi-backend redundancy
- Compression for archived reports
- Automatic cleanup policies

## API Reference

### Config Class Methods

```python
Config.get_storage_mode() -> str
    """
    Returns: "local" or "gcp"
    """

Config.is_gcp_configured() -> bool
    """
    Returns: True if all GCP variables are set
    """
```

### OutputManager Class

```python
OutputManager(base_dir: Optional[str] = None, use_storage_backend: bool = True)
    """
    Initialize output manager with optional storage backend support.
    """

OutputManager.save_report(
    report_content: str,
    query_type: str,
    topic: str,
    timestamp: Optional[datetime] = None,
) -> Path
    """
    Save report using configured storage backend (with fallback to local).
    """
```

### Storage Factory Functions

```python
get_storage_backend() -> StorageBackend
    """
    Factory function that returns appropriate backend based on Config.STORAGE_MODE.
    Automatically falls back to LocalStorageBackend if GCP fails.
    """

create_storage_tool(backend: Union[StorageBackend, None] = None) -> StorageTool
    """
    Create a StorageTool with specified backend (or auto-selected from config).
    """
```

## Migration Guide

### Migrating from Local to GCP Storage

1. **Prepare GCP resources:**
   ```bash
   # Create GCP project, service account, bucket, etc.
   gcloud projects create my-finance-project
   gcloud storage buckets create gs://my-reports-bucket
   ```

2. **Update environment:**
   ```bash
   export STORAGE_MODE=gcp
   export GCP_PROJECT_ID=my-finance-project
   export GCP_BUCKET_NAME=my-reports-bucket
   export GCP_CREDENTIALS_PATH=./gcp-service-account.json
   ```

3. **Verify configuration:**
   ```bash
   python -c "from latest_ai_flow.config import Config; print(f'Mode: {Config.get_storage_mode()}, Configured: {Config.is_gcp_configured()}')"
   ```

4. **Test with a single report:**
   ```bash
   python -m latest_ai_flow --topic "test query"
   ```

5. **Verify report in GCP:**
   Check the bucket in Google Cloud Console or via:
   ```bash
   gsutil ls gs://my-reports-bucket/
   ```

## Support

For issues or questions about storage backend configuration:
1. Check the troubleshooting section above
2. Review application logs (`LOG_LEVEL=DEBUG`)
3. Refer to [DEPLOYMENT.md](DEPLOYMENT.md) for deployment-specific guidance
4. Check project README for general setup instructions
