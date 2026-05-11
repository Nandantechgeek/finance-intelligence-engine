# Integration Guide - Using Async API in Your Applications

## 🚀 Quick Integration Examples

### Example 1: React/JavaScript Frontend

```javascript
// React component for async analysis
import { useState } from 'react';

export function AnalysisForm() {
  const [loading, setLoading] = useState(false);
  const [executionId, setExecutionId] = useState(null);
  const [status, setStatus] = useState(null);
  const [result, setResult] = useState(null);

  // Start async analysis
  const handleSubmit = async (e) => {
    e.preventDefault();
    const query = e.target.query.value;
    
    setLoading(true);
    const resp = await fetch('http://localhost:8000/analyze-async', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query })
    });
    
    const data = await resp.json();
    setExecutionId(data.execution_id);
    setLoading(false);
    
    // Start polling
    pollStatus(data.execution_id);
  };

  // Poll for status
  const pollStatus = async (id) => {
    const interval = setInterval(async () => {
      const resp = await fetch(`http://localhost:8000/status/${id}`);
      const data = await resp.json();
      setStatus(data);
      
      if (data.status === 'completed') {
        setResult(data.result);
        clearInterval(interval);
      } else if (data.status === 'failed') {
        console.error('Analysis failed:', data.error);
        clearInterval(interval);
      }
    }, 5000);
  };

  return (
    <div>
      <form onSubmit={handleSubmit}>
        <input name="query" placeholder="Enter query..." required />
        <button type="submit" disabled={loading}>
          {loading ? 'Submitting...' : 'Analyze'}
        </button>
      </form>

      {status && (
        <div>
          <p>Status: {status.status}</p>
          <p>Elapsed: {status.elapsed_seconds?.toFixed(1)}s</p>
          {status.progress_message && <p>{status.progress_message}</p>}
          
          {result && (
            <div>
              <h3>Results</h3>
              <p>Report: <a href={result.report_path}>{result.report_path}</a></p>
              <p>Type: {result.query_type}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
```

### Example 2: Python CLI Tool

```python
#!/usr/bin/env python
"""CLI tool for async analysis."""

import asyncio
import httpx
import click
from datetime import datetime

@click.command()
@click.option('--query', prompt='Enter query', help='Analysis query')
@click.option('--wait', is_flag=True, help='Wait for completion')
@click.option('--poll-interval', default=5, help='Polling interval in seconds')
def analyze(query, wait, poll_interval):
    """Submit analysis query."""
    asyncio.run(_analyze(query, wait, poll_interval))

async def _analyze(query, wait, poll_interval):
    async with httpx.AsyncClient() as client:
        # Submit
        click.echo("📤 Submitting analysis...")
        resp = await client.post(
            'http://localhost:8000/analyze-async',
            json={'query': query}
        )
        data = resp.json()
        exec_id = data['execution_id']
        
        click.echo(f"✓ Execution ID: {exec_id}")
        click.echo(f"  Status: {data['status']}")
        
        if not wait:
            click.echo(f"\nTo check status later:")
            click.echo(f"  curl http://localhost:8000/status/{exec_id}")
            return
        
        # Poll
        click.echo("\n⏳ Waiting for completion...")
        while True:
            resp = await client.get(f'http://localhost:8000/status/{exec_id}')
            status_data = resp.json()
            
            status = status_data['status']
            elapsed = status_data['elapsed_seconds'] or 0
            
            # Clear line and show status
            click.echo(f"  [{status:10s}] {elapsed:6.1f}s - {status_data['progress_message']}", nl=False)
            click.echo('\r', nl=False)
            
            if status == 'completed':
                result = status_data['result']
                click.echo(f"\n✓ Analysis complete!")
                click.echo(f"  Report: {result['report_path']}")
                click.echo(f"  Type: {result['query_type']}")
                click.echo(f"  Warnings: {len(result['warnings'])}")
                break
            elif status == 'failed':
                click.echo(f"\n✗ Analysis failed!")
                click.echo(f"  Error: {status_data['error']}")
                break
            
            await asyncio.sleep(poll_interval)

if __name__ == '__main__':
    analyze()
```

**Usage:**
```bash
# Start without waiting
python cli.py --query "Apple stock"

# Start and wait for completion
python cli.py --query "Apple stock" --wait

# Custom polling interval
python cli.py --query "Apple stock" --wait --poll-interval 10
```

### Example 3: Async Background Jobs

```python
"""
Async job scheduler for batch processing.
"""

import asyncio
import httpx
from datetime import datetime
from typing import List

class AnalysisScheduler:
    def __init__(self, base_url='http://localhost:8000'):
        self.base_url = base_url
        self.jobs = {}
    
    async def submit_batch(self, queries: List[str]) -> List[str]:
        """Submit multiple queries and return execution IDs."""
        async with httpx.AsyncClient() as client:
            execution_ids = []
            
            for query in queries:
                resp = await client.post(
                    f'{self.base_url}/analyze-async',
                    json={'query': query}
                )
                exec_id = resp.json()['execution_id']
                execution_ids.append(exec_id)
                
                print(f"✓ {query}: {exec_id}")
            
            return execution_ids
    
    async def wait_all(self, execution_ids: List[str], timeout: int = 3600):
        """Wait for all executions to complete."""
        async with httpx.AsyncClient() as client:
            start_time = datetime.now()
            completed = {}
            
            while len(completed) < len(execution_ids):
                # Check elapsed time
                elapsed = (datetime.now() - start_time).total_seconds()
                if elapsed > timeout:
                    raise TimeoutError(f"Batch timed out after {timeout}s")
                
                # Poll all
                tasks = [
                    client.get(f'{self.base_url}/status/{exec_id}')
                    for exec_id in execution_ids
                    if exec_id not in completed
                ]
                
                if not tasks:
                    break
                
                responses = await asyncio.gather(*tasks)
                
                for resp in responses:
                    data = resp.json()
                    exec_id = data['execution_id']
                    status = data['status']
                    
                    if status in ('completed', 'failed'):
                        completed[exec_id] = data
                
                if len(completed) < len(execution_ids):
                    print(f"Progress: {len(completed)}/{len(execution_ids)}")
                    await asyncio.sleep(5)
            
            return completed

# Usage
async def main():
    scheduler = AnalysisScheduler()
    
    # Submit batch
    queries = [
        'Apple stock analysis',
        'Google stock analysis',
        'Microsoft stock analysis',
    ]
    
    print("📤 Submitting batch...")
    exec_ids = await scheduler.submit_batch(queries)
    
    # Wait for all
    print("\n⏳ Waiting for all to complete...")
    results = await scheduler.wait_all(exec_ids)
    
    # Process results
    print("\n📊 Results:")
    for exec_id, result_data in results.items():
        if result_data['status'] == 'completed':
            result = result_data['result']
            print(f"✓ {result['query']}: {result['report_path']}")
        else:
            print(f"✗ {exec_id}: {result_data['error']}")

if __name__ == '__main__':
    asyncio.run(main())
```

### Example 4: FastAPI Application

```python
"""
Example FastAPI app that delegates to analysis API.
"""

from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel
import httpx

app = FastAPI()

class AnalysisRequest(BaseModel):
    query: str
    callback_url: str  # Webhook for results

@app.post("/submit-analysis")
async def submit_analysis(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """Submit analysis and call webhook on completion."""
    
    async def monitor_and_callback():
        async with httpx.AsyncClient() as client:
            # Start analysis
            resp = await client.post(
                'http://localhost:8000/analyze-async',
                json={'query': request.query}
            )
            exec_id = resp.json()['execution_id']
            
            # Poll until done
            while True:
                resp = await client.get(f'http://localhost:8000/status/{exec_id}')
                data = resp.json()
                
                if data['status'] in ('completed', 'failed'):
                    # Send webhook callback
                    await client.post(
                        request.callback_url,
                        json={
                            'execution_id': exec_id,
                            'status': data['status'],
                            'result': data.get('result'),
                            'error': data.get('error')
                        }
                    )
                    break
                
                await asyncio.sleep(5)
    
    background_tasks.add_task(monitor_and_callback)
    
    return {
        'status': 'queued',
        'message': 'Analysis submitted. Results will be sent to callback URL.'
    }
```

**Usage:**
```bash
curl -X POST http://your-app:8000/submit-analysis \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Apple stock",
    "callback_url": "https://your-webhook.example.com/results"
  }'
```

---

## 🔌 Integration Patterns

### Pattern 1: Simple Request-Response (Sync)
```
Client → /analyze → API → Crew → Response → Client
(blocking, 2-5 minutes)
```
**Best for:** Scripts, one-off analysis, when blocking is acceptable

### Pattern 2: Fire-and-Forget (Async)
```
Client → /analyze-async → API → ExecutionManager (return immediately)
                                         ↓
                                   Background Task
                                   → Crew Execution
                                   → State Update
```
**Best for:** Responsive UIs, dashboards, batch processing

### Pattern 3: Polling (Async with Status Checks)
```
Client → /analyze-async → API (immediate)
  ↓
Client polls /status/{id} every 5s
  ↓
Until status == "completed"
  ↓
Result available in response
```
**Best for:** Web applications, mobile apps, progress tracking

### Pattern 4: Webhook Callback (Async + Notification)
```
Client → /analyze-async → API (immediate)
  ↓
API stores callback URL
  ↓
Background task monitors execution
  ↓
On completion → POST to callback URL with results
  ↓
Client receives result via webhook
```
**Best for:** Decoupled systems, event-driven architecture

---

## 📊 Decision Matrix

| Scenario | Endpoint | Why |
|----------|----------|-----|
| CLI script | `/analyze` | Blocking OK, simple |
| Web UI | `/analyze-async` + `/status` | Must be responsive |
| Batch processing | `/analyze-async` x N | Parallel submissions |
| Monitoring dashboard | `/health`, `/executions` | System visibility |
| Cron job | `/analyze` | Background task OK |
| Mobile app | `/analyze-async` + polling | Responsive UI |
| Webhook integration | `/analyze-async` + callback | Decoupled |
| Real-time updates | `/analyze-async` + WebSocket* | Streaming (future) |

*WebSocket support can be added in future version

---

## 🔐 Security Considerations

### API Authentication (Optional)

```python
from fastapi import Depends, HTTPException, Header

async def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != "your-secret-key":
        raise HTTPException(status_code=403, detail="Invalid API key")
    return x_api_key

# Add to endpoints
@app.post("/analyze-async")
async def analyze_async(request: AnalyzeAsyncRequest, 
                        api_key: str = Depends(verify_api_key)):
    # ...
```

### Rate Limiting (Optional)

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.post("/analyze-async")
@limiter.limit("10/minute")
async def analyze_async(request, _: Request):
    # Limited to 10 requests per minute per IP
```

### CORS Configuration (Optional)

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 📈 Scaling Considerations

### Single Instance (Current)
- Handles 10-20 concurrent requests
- State kept in memory
- JSON file persistence
- Suitable for: Small teams, internal tools, testing

### Multi-Instance (Future)
Would require:
1. Shared state store (Redis, PostgreSQL)
2. Load balancer (nginx, HAProxy)
3. Message queue (optional, for webhooks)

### Growth Path
```
Single Instance
    ↓
    (add state persistence)
    ↓
Multi-Instance with Load Balancer
    ↓
    (add queue for webhooks)
    ↓
Fully Distributed System
```

Current implementation provides foundation for all future scaling.

---

## 🐛 Debugging & Troubleshooting

### Enable Debug Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger('latest_ai_flow')
logger.setLevel(logging.DEBUG)
```

### Check Execution Details

```bash
# Get all details for an execution
curl http://localhost:8000/status/a1b2c3d4 | jq .

# Include error traceback
curl http://localhost:8000/status/a1b2c3d4 | jq .error_traceback
```

### Monitor in Real-Time

```bash
# Watch all executions
watch -n 2 'curl -s http://localhost:8000/executions | jq .'

# Watch specific status
watch -n 1 'curl -s http://localhost:8000/status/a1b2c3d4 | jq .'
```

---

## ✅ Testing Checklist

Before deploying to production:

- [ ] Run `test_async_setup.py` - verify all imports
- [ ] Test `/health` endpoint - verify API responds
- [ ] Test `/analyze-async` - submit sample query
- [ ] Test `/status/{id}` - verify status tracking
- [ ] Test `/analyze` - verify sync endpoint still works
- [ ] Test error handling - submit invalid query
- [ ] Test concurrent requests - submit multiple queries
- [ ] Test cleanup - verify old executions cleanup
- [ ] Test persistence - restart API and check state recovery
- [ ] Performance test - measure response times

---

## 📚 Next Steps

1. **Choose your pattern** - Which integration pattern fits your needs?
2. **Pick an example** - Adapt the appropriate code example
3. **Test locally** - Verify with `examples_async_api.py`
4. **Deploy** - Copy files and run API
5. **Monitor** - Use `/health` and `/executions` endpoints
6. **Iterate** - Add features as needed (authentication, rate limiting, etc.)

---

## 📞 Support

For issues or questions:
1. Check `ASYNC_QUICK_START.md` for quick answers
2. Read `ASYNC_API_GUIDE.md` for detailed documentation
3. Review code examples in `examples_async_api.py`
4. Check API logs for error details
5. Use `/health` endpoint to verify system status
