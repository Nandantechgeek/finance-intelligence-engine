# Storage Backend Configuration - Quick Reference

## TL;DR

- **Default:** Local storage (works out-of-the-box, no config needed)
- **To Use GCP:** Set `STORAGE_MODE=gcp` + 3 environment variables
- **Fallback:** Any error → automatic fallback to local storage
- **No Code Changes Required:** Environment-based configuration only

## Quick Setup

### Option 1: Local Storage (Default)
Nothing to do - it just works!

```bash
python -m latest_ai_flow --topic "your query"
```

### Option 2: Prepare for GCP (Future)

```bash
# Set environment variables
export STORAGE_MODE=gcp
export GCP_PROJECT_ID=my-project-123
export GCP_BUCKET_NAME=my-reports-bucket
export GCP_CREDENTIALS_PATH=/path/to/service-account-key.json

# Run - will use GCP if available, fallback to local if not
python -m latest_ai_flow --topic "your query"
```

### Option 3: .env File

Create `.env` in project root:
```
STORAGE_MODE=local
OUTPUT_DIR=outputs

# For GCP (uncomment to enable):
# STORAGE_MODE=gcp
# GCP_PROJECT_ID=my-project
# GCP_BUCKET_NAME=my-bucket
# GCP_CREDENTIALS_PATH=./credentials/service-account.json
```

## Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `STORAGE_MODE` | `local` | Backend to use: `local` or `gcp` |
| `GCP_PROJECT_ID` | (empty) | Google Cloud Project ID |
| `GCP_BUCKET_NAME` | (empty) | Cloud Storage bucket name |
| `GCP_CREDENTIALS_PATH` | (empty) | Path to service account JSON |

## Code Usage

### Basic Usage (No Backend Preference)
```python
from latest_ai_flow.output_manager import OutputManager

manager = OutputManager()  # Uses STORAGE_MODE setting
report_path = manager.save_report(
    report_content="Content",
    query_type="analysis",
    topic="My Topic"
)
```

### Force Local Storage
```python
manager = OutputManager(use_storage_backend=False)  # Always local
```

### Check Configuration
```python
from latest_ai_flow.config import Config

mode = Config.get_storage_mode()              # "local" or "gcp"
is_ready = Config.is_gcp_configured()         # True if all GCP vars set
```

## Troubleshooting

| Issue | Cause | Solution |
|-------|-------|----------|
| "Falling back to local storage" | GCP backend failed | Check logs, verify all GCP vars set |
| Cannot find credentials | Wrong path | Use absolute path or check file exists |
| Reports in wrong location | Wrong config | Check `OUTPUT_DIR` and `STORAGE_MODE` |

## Common Commands

```bash
# View current config
python -c "from latest_ai_flow.config import Config; print(f'Mode: {Config.get_storage_mode()}')"

# Run with local storage (explicit)
STORAGE_MODE=local python -m latest_ai_flow --topic "query"

# Run with GCP (requires full setup)
STORAGE_MODE=gcp GCP_PROJECT_ID=proj GCP_BUCKET_NAME=bucket GCP_CREDENTIALS_PATH=creds.json python -m latest_ai_flow --topic "query"

# Validate configuration
python validation_storage_backends.py
```

## Key Files

- 📖 **[STORAGE_BACKEND_CONFIG.md](STORAGE_BACKEND_CONFIG.md)** - Full configuration guide
- ✅ **[STORAGE_BACKEND_IMPLEMENTATION.md](STORAGE_BACKEND_IMPLEMENTATION.md)** - Implementation details
- 🧪 **[validation_storage_backends.py](validation_storage_backends.py)** - Test/validation script
- ⚙️ **[src/latest_ai_flow/config.py](src/latest_ai_flow/config.py)** - Config methods
- 💾 **[src/latest_ai_flow/output_manager.py](src/latest_ai_flow/output_manager.py)** - Storage integration

## What Happens When

| Scenario | Behavior |
|----------|----------|
| `STORAGE_MODE` not set | Uses local storage (default) |
| `STORAGE_MODE=local` | Uses local filesystem |
| `STORAGE_MODE=gcp` + all GCP vars set | Uses GCP (scaffolded, not implemented) |
| `STORAGE_MODE=gcp` + missing GCP vars | Warns, falls back to local |
| `STORAGE_MODE=gcp` + GCP error | Logs error, falls back to local |
| `STORAGE_MODE=unknown` | Treats as `local` |

## Architecture Quick View

```
Config
  ├─ STORAGE_MODE ──────┐
  ├─ GCP_PROJECT_ID     │
  ├─ GCP_BUCKET_NAME    │
  └─ GCP_CREDENTIALS_PATH
                        ↓
                 get_storage_mode()
                 is_gcp_configured()
                        ↓
            OutputManager._initialize_storage_backend()
                        ↓
              storage_factory.get_storage_backend()
                        ↓
            [LocalStorageBackend] or [GCPStorageBackend]
                        ↓
            [Local Filesystem] or [Google Cloud Storage]
```

## Testing

```bash
# Run all validation tests
python validation_storage_backends.py

# Expected: All 5 tests pass ✓
```

## Production Deployment

1. **Development:** Use default local storage
2. **Staging:** Test with GCP if available
3. **Production:** Set `STORAGE_MODE` and GCP variables as needed

Local storage always works as fallback, so deployment is safe in any scenario.

## Support Resources

- Full Configuration: [`STORAGE_BACKEND_CONFIG.md`](STORAGE_BACKEND_CONFIG.md)
- Implementation Details: [`STORAGE_BACKEND_IMPLEMENTATION.md`](STORAGE_BACKEND_IMPLEMENTATION.md)
- Code: See files listed in "Key Files" section
- Validation: Run `python validation_storage_backends.py`

---

**Need more details?** See the comprehensive documentation in [`STORAGE_BACKEND_CONFIG.md`](STORAGE_BACKEND_CONFIG.md)
