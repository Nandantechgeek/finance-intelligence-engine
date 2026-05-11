# Async Execution & Responsive API Documentation

## Overview

The API has been enhanced with lightweight async execution capabilities to improve responsiveness and enable non-blocking analysis requests. All improvements are **fully local**, **no external infrastructure required**, and **backward compatible** with existing synchronous endpoints.

## Architecture

### Core Components

1. **ExecutionManager** (`execution_manager.py`)
   - Manages execution contexts and state tracking
   - In-memory registry with optional persistence
   - Atomic status updates and error logging
   - Automatic cleanup of old executions

2. **Async Execution Layer** (`async_execution.py`)
   - Thread pool execution of synchronous crew code
   - Non-blocking pipeline orchestration
   - Structured output extraction and validation
   - Report generation and persistence

3. **Enhanced API** (`api.py`)
   - Original synchronous `/analyze` endpoint preserved
   - New async `/analyze-async` endpoint for non-blocking requests
   - Status tracking and progress endpoints
   - Health check and execution management

## Execution Flow

### Synchronous Flow (Blocking)
```
POST /analyze
  ↓
Query Classification
  ↓
Crew Execution (blocks request)
  ↓
Validation & Report Generation
  ↓
Report Persistence
  ↓
Response Returned
```

### Asynchronous Flow (Non-Blocking)
```
POST /analyze-async
  ↓
Create Execution Context
  ↓
Schedule Background Task (return immediately)
  ↓
Background Task Runs (in executor)
  │
  ├─→ Query Classification
  ├─→ Crew Execution (thread pool)
  ├─→ Validation & Report Generation
  ├─→ Report Persistence
  └─→ Update Execution Status
  
GET /status/{execution_id}
  ↓
Return Current Status & Result (if ready)
```

## API Endpoints

### Synchronous Endpoint (Preserved)

#### `POST /analyze` - Blocking Analysis
**Request:**
```json
{
  "query": "AAPL stock analysis",
  "recipient_name": "John Doe"  // optional
}
```

**Response (when complete):**
```json
{
  "query_type": "stock_ticker",
  "query": "AAPL stock analysis",
  "recipient_name": "John Doe",
  "structured_output": {
    "research_task": { ... },
    "news_task": { ... },
    "risk_task": { ... },
    "notification_task": { ... }
  },
  "markdown_report": "# Stock Analysis Report\n...",
  "report_path": "/path/to/report.md",
  "warnings": []
}
```

**Status Codes:**
- `200`: Success
- `422`: Invalid request (missing query)
- `500`: Server error

**Use Case:** Simple requests, immediate results needed, blocking acceptable

---

### Async Endpoints (New)

#### `POST /analyze-async` - Non-Blocking Analysis
**Request:**
```json
{
  "query": "Technology sector analysis",
  "recipient_name": "Jane Smith"  // optional
}
```

**Response (immediate):**
```json
{
  "execution_id": "a1b2c3d4",
  "status": "pending",
  "query": "Technology sector analysis",
  "message": "Analysis queued. Use /status/{execution_id} to check progress."
}
```

**Status Codes:**
- `202`: Accepted, execution queued
- `422`: Invalid request (missing query)
- `500`: Server error

**Use Case:** Long-running analyses, responsive UI, polling for results

**Important:** Always save `execution_id` for status checks.

---

#### `GET /status/{execution_id}` - Check Execution Progress
**Response:**
```json
{
  "execution_id": "a1b2c3d4",
  "status": "running",
  "query": "Technology sector analysis",
  "query_type": "sector_analysis",
  "recipient_name": "Jane Smith",
  "progress_message": "Processing analysis request",
  "started_at": "2026-05-11T14:30:00.123456",
  "completed_at": null,
  "elapsed_seconds": 15.234,
  "result": null,
  "error": null,
  "error_traceback": null
}
```

**Status Values:**
- `pending` - Queued, not started yet
- `running` - Currently executing
- `completed` - Success, `result` field contains full response
- `failed` - Error occurred, check `error` and `error_traceback`
- `cancelled` - Execution was cancelled

**Response When Complete:**
```json
{
  "execution_id": "a1b2c3d4",
  "status": "completed",
  "query": "Technology sector analysis",
  "query_type": "sector_analysis",
  "recipient_name": "Jane Smith",
  "progress_message": "Analysis completed successfully",
  "started_at": "2026-05-11T14:30:00.123456",
  "completed_at": "2026-05-11T14:32:45.678901",
  "elapsed_seconds": 165.555,
  "result": {
    "query_type": "sector_analysis",
    "query": "Technology sector analysis",
    "recipient_name": "Jane Smith",
    "structured_output": { ... },
    "markdown_report": "# Sector Analysis Report\n...",
    "report_path": "/path/to/report.md",
    "warnings": []
  },
  "error": null,
  "error_traceback": null
}
```

**Status Codes:**
- `200`: Status retrieved
- `404`: Execution not found
- `422`: Invalid status filter value

---

#### `GET /executions` - List Recent Executions
**Query Parameters:**
- `status` (optional): Filter by status (pending, running, completed, failed, cancelled)
- `limit` (optional): Maximum results (default: 50)

**Example:** `GET /executions?status=completed&limit=10`

**Response:**
```json
{
  "total": 3,
  "executions": [
    {
      "execution_id": "a1b2c3d4",
      "status": "completed",
      "query": "AAPL analysis",
      "query_type": "stock_ticker",
      "recipient_name": null,
      "progress_message": "Analysis completed successfully",
      "started_at": "2026-05-11T14:30:00.123456",
      "completed_at": "2026-05-11T14:32:45.678901",
      "elapsed_seconds": 165.555,
      "error": null,
      "error_traceback": null
    },
    ...
  ]
}
```

**Use Case:** Dashboard, monitoring, audit trail

---

#### `POST /cleanup-old-executions` - Cleanup Old Executions
**Query Parameters:**
- `max_age_hours` (optional): Age threshold in hours (default: 24)

**Example:** `POST /cleanup-old-executions?max_age_hours=48`

**Response:**
```json
{
  "cleaned_up": 5,
  "message": "Removed 5 old executions"
}
```

**Use Case:** Maintenance, memory management (periodic calls)

---

#### `GET /health` - Health Check
**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2026-05-11T14:35:00.123456",
  "executions": {
    "total": 12,
    "running": 2,
    "pending": 1
  }
}
```

**Use Case:** Monitoring, load balancing, availability checks

---

## Usage Patterns

### Pattern 1: Fire-and-Forget with Polling
```python
import asyncio
import httpx

async def main():
    async with httpx.AsyncClient() as client:
        # Start analysis
        resp = await client.post(
            "http://localhost:8000/analyze-async",
            json={"query": "Apple stock analysis"}
        )
        data = resp.json()
        execution_id = data["execution_id"]
        print(f"Started execution: {execution_id}")
        
        # Poll for completion
        max_attempts = 60  # 5 minutes with 5s intervals
        for attempt in range(max_attempts):
            resp = await client.get(f"http://localhost:8000/status/{execution_id}")
            status_data = resp.json()
            
            if status_data["status"] == "completed":
                print("✓ Analysis completed!")
                print(f"Report: {status_data['result']['report_path']}")
                break
            elif status_data["status"] == "failed":
                print(f"✗ Analysis failed: {status_data['error']}")
                break
            else:
                elapsed = status_data["elapsed_seconds"]
                print(f"Running... ({elapsed:.1f}s)")
                await asyncio.sleep(5)

asyncio.run(main())
```

### Pattern 2: Webhook/Callback (Manual)
```python
# Client polls status endpoint periodically
# Once status == "completed", retrieve result from /status/{execution_id}
```

### Pattern 3: Synchronous (Backward Compatibility)
```python
import httpx

# Use original /analyze endpoint if blocking is acceptable
resp = httpx.post(
    "http://localhost:8000/analyze",
    json={"query": "Tech sector analysis"}
)
result = resp.json()
print(f"Report: {result['report_path']}")
```

### Pattern 4: Batch Processing
```python
import asyncio
import httpx

queries = [
    "Apple stock analysis",
    "Google stock analysis",
    "Microsoft stock analysis",
]

async def submit_batch(queries):
    async with httpx.AsyncClient() as client:
        execution_ids = []
        
        # Submit all queries without waiting
        for query in queries:
            resp = await client.post(
                "http://localhost:8000/analyze-async",
                json={"query": query}
            )
            exec_id = resp.json()["execution_id"]
            execution_ids.append(exec_id)
        
        # Poll all in parallel
        while execution_ids:
            tasks = [
                client.get(f"http://localhost:8000/status/{exec_id}")
                for exec_id in execution_ids
            ]
            responses = await asyncio.gather(*tasks)
            
            results = [r.json() for r in responses]
            completed = [
                r for r in results 
                if r["status"] in ("completed", "failed")
            ]
            
            if completed:
                print(f"Completed: {len(completed)} analyses")
                for result in completed:
                    print(f"  - {result['query']}: {result['status']}")
                execution_ids = [
                    r["execution_id"] for r in results 
                    if r["status"] not in ("completed", "failed")
                ]
            
            await asyncio.sleep(5)

asyncio.run(submit_batch(queries))
```

## Implementation Details

### State Persistence
- Execution state is persisted to `.execution_state.json` in the output directory
- State is automatically loaded on API startup
- Enables recovery if the API process restarts
- Can be disabled by not providing `state_file` parameter

### Thread Pool Execution
- Synchronous crew code runs in a thread pool executor
- Prevents blocking the FastAPI event loop
- Handles by asyncio automatically (no manual configuration needed)
- Scales efficiently with multiple concurrent requests

### Error Handling
- Validation errors → HTTP 422
- Execution errors → captured in `error` and `error_traceback` fields
- Network errors → HTTP 5xx from FastAPI
- Graceful degradation if execution fails mid-pipeline

### Performance Characteristics
- `/analyze-async` responds in <100ms (immediate)
- Typical analysis takes 2-5 minutes (depends on query type)
- Multiple concurrent requests supported (limited by system resources)
- Health endpoint always responds (<10ms)

## Migration from Synchronous

**Old code (synchronous):**
```python
response = client.post("/analyze", json={"query": "..."})
result = response.json()
report_path = result["report_path"]
```

**New code (async-ready):**
```python
# Option 1: Async with polling
response = await client.post("/analyze-async", json={"query": "..."})
execution_id = response.json()["execution_id"]

# Poll until done
while True:
    status = await client.get(f"/status/{execution_id}")
    if status.json()["status"] == "completed":
        result = status.json()["result"]
        report_path = result["report_path"]
        break
    await asyncio.sleep(5)

# Option 2: Keep using sync endpoint (if blocking is acceptable)
response = client.post("/analyze", json={"query": "..."})
result = response.json()
report_path = result["report_path"]
```

## Monitoring & Debugging

### Check API Health
```bash
curl http://localhost:8000/health
```

### List Active Executions
```bash
curl "http://localhost:8000/executions?status=running"
```

### Check Specific Execution
```bash
curl http://localhost:8000/status/a1b2c3d4
```

### Cleanup Old Executions
```bash
curl -X POST "http://localhost:8000/cleanup-old-executions?max_age_hours=24"
```

### View Logs
```bash
# API logs include execution lifecycle events
tail -f logs/*.log
```

## Configuration

### Environment Variables
No new environment variables required. Uses existing config from `Config` class.

### Optional Customization
```python
# In api.py, adjust state file location
STATE_FILE = Path(Config.OUTPUT_DIR) / ".execution_state.json"

# Or disable persistence
execution_manager = ExecutionManager(state_file=None)
```

## Limitations & Design Decisions

### Single Process Limitation
- Execution state is in-memory (survives restarts via JSON file)
- Multiple API processes won't share state
- **Solution:** For multi-process deployments, use a shared state store (future feature)

### No Request Cancellation
- Started executions run to completion
- Can be added in future version if needed

### No Priority Queue
- Executions processed in order
- Can be added if needed for specific use cases

### Crew Verbosity
- Crew execution logs go to stderr
- Consider filtering or redirecting if log volume is high

## Future Enhancements (Optional)

1. **WebSocket Support** - Real-time progress updates instead of polling
2. **Multi-Process State** - Shared state store for horizontal scaling
3. **Request Cancellation** - Ability to cancel running executions
4. **Priority Queues** - Different SLA tiers for different query types
5. **Rate Limiting** - Per-IP or per-key request throttling
6. **Metrics Export** - Prometheus-compatible metrics endpoint
7. **Scheduled Cleanup** - Automatic old execution cleanup

---

## Troubleshooting

### Execution Stays in "RUNNING" Status
- Check API logs for errors
- Verify crew execution completes standalone
- Check system resources (CPU, memory)
- Increase polling interval in client code

### High Memory Usage
- Run cleanup: `POST /cleanup-old-executions?max_age_hours=0`
- Reduce `limit` parameter in `/executions` queries
- Consider disabling state persistence in production

### Status Endpoint Returns 404
- Verify execution_id is correct
- Executions are only stored during current API session (unless state file enabled)
- Check execution_id format (8-char alphanumeric)

### Reports Not Saved
- Check output directory permissions
- Verify `Config.OUTPUT_DIR` is writable
- Check disk space availability
- Review API error logs

---

## Best Practices

1. **Always save execution_id** from `/analyze-async` responses
2. **Use reasonable polling intervals** (5-10 seconds recommended)
3. **Implement timeout logic** in clients (e.g., max 30 minutes)
4. **Call cleanup periodically** to manage state file size
5. **Monitor health endpoint** for system status
6. **Use sync endpoint** if you know request will be fast
7. **Implement exponential backoff** for polling retry logic
8. **Log execution_id** for debugging and audit trails
