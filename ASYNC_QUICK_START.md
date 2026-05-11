# Async Execution Quick Start

## 🚀 Get Started in 5 Minutes

### 1. Start the API Server
```bash
# In terminal 1
python -m latest_ai_flow.api
```

Expected output:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### 2. Quick Test in Python

```python
import asyncio
import httpx

async def test():
    async with httpx.AsyncClient() as client:
        # Start analysis (non-blocking)
        resp = await client.post(
            "http://localhost:8000/analyze-async",
            json={"query": "Apple stock analysis"}
        )
        exec_id = resp.json()["execution_id"]
        print(f"Started: {exec_id}")
        
        # Check status (once or in a loop)
        resp = await client.get(f"http://localhost:8000/status/{exec_id}")
        print(resp.json())

asyncio.run(test())
```

### 3. Or Use curl

**Start analysis:**
```bash
curl -X POST http://localhost:8000/analyze-async \
  -H "Content-Type: application/json" \
  -d '{"query": "Apple stock analysis"}'
```

Response:
```json
{
  "execution_id": "a1b2c3d4",
  "status": "pending",
  "query": "Apple stock analysis",
  "message": "Analysis queued. Use /status/{execution_id} to check progress."
}
```

**Check status:**
```bash
curl http://localhost:8000/status/a1b2c3d4
```

**List executions:**
```bash
curl http://localhost:8000/executions
```

**Health check:**
```bash
curl http://localhost:8000/health
```

---

## 📊 Endpoint Summary

| Endpoint | Method | Speed | Use Case |
|----------|--------|-------|----------|
| `/analyze` | POST | Blocking | Immediate results needed |
| `/analyze-async` | POST | <100ms | Non-blocking, responsive UI |
| `/status/{id}` | GET | <10ms | Check execution progress |
| `/executions` | GET | <10ms | List recent executions |
| `/health` | GET | <10ms | System monitoring |
| `/cleanup-old-executions` | POST | Fast | Cleanup maintenance |

---

## 🔄 Polling Pattern

```python
import asyncio
import httpx

async def wait_for_result(execution_id):
    async with httpx.AsyncClient() as client:
        max_wait = 600  # 10 minutes
        start = time.time()
        
        while (time.time() - start) < max_wait:
            resp = await client.get(f"http://localhost:8000/status/{execution_id}")
            data = resp.json()
            
            if data["status"] == "completed":
                return data["result"]
            elif data["status"] == "failed":
                raise Exception(f"Failed: {data['error']}")
            
            # Reasonable polling interval
            await asyncio.sleep(5)
        
        raise TimeoutError(f"Execution timed out after {max_wait}s")

# Usage
exec_id = "a1b2c3d4"
result = await wait_for_result(exec_id)
print(f"Report: {result['report_path']}")
```

---

## 💡 Common Scenarios

### Scenario 1: Single Query, Wait for Result
```bash
# Start
EXEC_ID=$(curl -s -X POST http://localhost:8000/analyze-async \
  -H "Content-Type: application/json" \
  -d '{"query":"Apple"}' | jq -r .execution_id)

# Poll until done
while true; do
  STATUS=$(curl -s http://localhost:8000/status/$EXEC_ID | jq -r .status)
  if [ "$STATUS" = "completed" ]; then
    REPORT=$(curl -s http://localhost:8000/status/$EXEC_ID | jq -r .result.report_path)
    echo "✓ Report: $REPORT"
    break
  elif [ "$STATUS" = "failed" ]; then
    echo "✗ Failed"
    break
  fi
  echo "Status: $STATUS, waiting..."
  sleep 5
done
```

### Scenario 2: Batch Analysis
```python
import asyncio
import httpx

queries = ["Apple", "Google", "Microsoft", "Tesla"]

async def batch_analysis():
    async with httpx.AsyncClient() as client:
        # Start all
        executions = []
        for q in queries:
            resp = await client.post(
                "http://localhost:8000/analyze-async",
                json={"query": q}
            )
            executions.append(resp.json())
        
        # Check all
        for exec_data in executions:
            exec_id = exec_data["execution_id"]
            resp = await client.get(f"http://localhost:8000/status/{exec_id}")
            status = resp.json()
            print(f"{exec_data['query']}: {status['status']}")

asyncio.run(batch_analysis())
```

### Scenario 3: Monitor System Load
```bash
# Watch executions in real-time
watch -n 5 'curl -s http://localhost:8000/health | jq .'
```

---

## 🔧 What Changed?

### ✅ Backward Compatible
- Original `/analyze` endpoint still works (blocking)
- All existing code continues to function
- Local execution preserved

### ✨ New Features
- `/analyze-async` for non-blocking requests
- `/status/{id}` to track progress
- `/executions` to list and filter
- `/health` for monitoring
- Execution state persistence (auto-recovery)
- Thread pool execution (prevents event loop blocking)

### 📈 Performance Gains
- `/analyze-async` responds in <100ms (vs 2-5 min for `/analyze`)
- Multiple concurrent requests supported
- Better resource utilization
- Responsive UI/dashboards possible

---

## 🎯 Architecture Highlights

```
┌─────────────────────────────────────┐
│ FastAPI Application                  │
├─────────────────────────────────────┤
│ • Sync endpoint: /analyze            │
│ • Async endpoint: /analyze-async     │
│ • Status endpoint: /status/{id}      │
│ • Monitoring: /health, /executions   │
├─────────────────────────────────────┤
│ ExecutionManager                     │
│ • Tracks execution state             │
│ • In-memory with JSON persistence    │
│ • Handles status updates             │
├─────────────────────────────────────┤
│ Async Execution Layer                │
│ • Thread pool for sync code          │
│ • Non-blocking pipeline              │
│ • Proper error handling              │
├─────────────────────────────────────┤
│ CrewAI Pipeline (Existing)           │
│ • Unmodified crew execution          │
│ • Preserves all functionality         │
└─────────────────────────────────────┘
```

---

## ⚙️ Configuration

**No configuration needed** - uses existing `Config` class.

**Optional customization** (in `api.py`):
```python
# Disable state persistence
execution_manager = ExecutionManager(state_file=None)

# Different state file location
STATE_FILE = Path("/custom/path/.execution_state.json")
```

---

## 📝 Next Steps

1. **Run the API**: `python -m latest_ai_flow.api`
2. **Try a request**: Use curl or Python examples above
3. **Monitor status**: Use `/status/{id}` to track progress
4. **Check examples**: See `examples_async_api.py` for more patterns
5. **Read guide**: See `ASYNC_API_GUIDE.md` for complete documentation

---

## ❓ FAQs

**Q: Do I need to change my existing code?**
A: No! The original `/analyze` endpoint still works. Add async support when you're ready.

**Q: What if the API restarts?**
A: Execution state is persisted to `.execution_state.json` and restored on startup.

**Q: Can I cancel a running execution?**
A: Not in this version. Can be added if needed.

**Q: Does this require Redis/Celery?**
A: No! Everything is local and in-process.

**Q: What about multiple API instances?**
A: Each instance maintains its own state. Use a shared state store for multi-instance setups (future feature).

**Q: How much overhead does async add?**
A: Minimal - only the execution manager and async wrappers (~500 lines total).

---

## 🐛 Troubleshooting

**API won't start**
```bash
# Check for port conflicts
netstat -tuln | grep 8000

# Try different port
python -m latest_ai_flow.api --port 8001
```

**Status check returns 404**
```bash
# Verify execution_id is correct
curl http://localhost:8000/executions  # List all

# Check state persistence
cat outputs/.execution_state.json
```

**Analysis seems slow**
```bash
# Check health
curl http://localhost:8000/health

# Check for other running jobs
curl "http://localhost:8000/executions?status=running"
```

---

## 📚 Learn More

- **Full API Guide**: Read `ASYNC_API_GUIDE.md`
- **Code Examples**: See `examples_async_api.py`
- **Architecture**: Check `src/latest_ai_flow/execution_manager.py`
- **Async Wrappers**: See `src/latest_ai_flow/async_execution.py`
