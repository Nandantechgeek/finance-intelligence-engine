#!/usr/bin/env python
"""
Example usage of async analysis API endpoints.

Demonstrates:
- Starting async analysis
- Polling for status
- Handling results
- Error handling
"""

import asyncio
import httpx
import time
from datetime import datetime


async def example_1_simple_async():
    """Example 1: Simple async analysis with polling."""
    print("\n" + "="*60)
    print("Example 1: Simple Async Analysis with Polling")
    print("="*60)
    
    async with httpx.AsyncClient() as client:
        # Start analysis
        print("\n1. Starting async analysis...")
        response = await client.post(
            "http://localhost:8000/analyze-async",
            json={"query": "AAPL stock analysis"}
        )
        
        if response.status_code != 202:
            print(f"Error: {response.text}")
            return
        
        data = response.json()
        execution_id = data["execution_id"]
        print(f"   ✓ Execution started: {execution_id}")
        print(f"   Message: {data['message']}")
        
        # Poll for status
        print("\n2. Polling for completion...")
        max_attempts = 120  # 10 minutes with 5s intervals
        start_time = time.time()
        
        for attempt in range(max_attempts):
            response = await client.get(f"http://localhost:8000/status/{execution_id}")
            status_data = response.json()
            
            status = status_data["status"]
            elapsed = status_data["elapsed_seconds"]
            progress = status_data.get("progress_message", "")
            
            if status == "completed":
                print(f"\n   ✓ Analysis completed in {elapsed:.1f}s!")
                print(f"\n3. Analysis Results:")
                result = status_data["result"]
                print(f"   - Query Type: {result['query_type']}")
                print(f"   - Report Path: {result['report_path']}")
                print(f"   - Warnings: {len(result['warnings'])}")
                if result['warnings']:
                    for warning in result['warnings']:
                        print(f"     • {warning}")
                break
                
            elif status == "failed":
                print(f"\n   ✗ Analysis failed!")
                print(f"   Error: {status_data['error']}")
                print(f"   Traceback: {status_data.get('error_traceback', 'N/A')}")
                break
                
            else:
                elapsed_display = elapsed if elapsed else 0
                print(f"   [{attempt+1:3d}] Status: {status:10s} | Elapsed: {elapsed_display:6.1f}s | {progress}")
                await asyncio.sleep(5)
        else:
            print("\n   ✗ Polling timeout after 10 minutes")


async def example_2_batch_processing():
    """Example 2: Batch processing multiple queries."""
    print("\n" + "="*60)
    print("Example 2: Batch Processing Multiple Queries")
    print("="*60)
    
    queries = [
        "Apple stock analysis",
        "Technology sector analysis",
        "Market trends 2026",
    ]
    
    async with httpx.AsyncClient() as client:
        # Submit all queries
        print(f"\n1. Submitting {len(queries)} queries...")
        execution_ids = []
        
        for query in queries:
            response = await client.post(
                "http://localhost:8000/analyze-async",
                json={"query": query}
            )
            exec_id = response.json()["execution_id"]
            execution_ids.append((exec_id, query))
            print(f"   ✓ {query}: {exec_id}")
        
        # Poll all in parallel
        print(f"\n2. Monitoring {len(execution_ids)} executions...")
        active = list(execution_ids)
        completed = []
        failed = []
        max_wait = 600  # 10 minutes
        start_time = time.time()
        
        while active and (time.time() - start_time) < max_wait:
            tasks = [
                client.get(f"http://localhost:8000/status/{exec_id}")
                for exec_id, _ in active
            ]
            responses = await asyncio.gather(*tasks)
            results = [r.json() for r in responses]
            
            # Check for completions
            still_active = []
            for i, (exec_id, query) in enumerate(active):
                result = results[i]
                status = result["status"]
                
                if status == "completed":
                    completed.append((exec_id, query, result))
                    print(f"   ✓ Completed: {query} ({result['elapsed_seconds']:.1f}s)")
                elif status == "failed":
                    failed.append((exec_id, query, result))
                    print(f"   ✗ Failed: {query} - {result['error']}")
                else:
                    still_active.append((exec_id, query))
            
            active = still_active
            
            if active:
                print(f"\n   Waiting... ({len(active)} still running)")
                await asyncio.sleep(5)
        
        # Summary
        print(f"\n3. Batch Summary:")
        print(f"   ✓ Completed: {len(completed)}")
        print(f"   ✗ Failed: {len(failed)}")
        print(f"   ⏱ Still running: {len(active)}")
        
        for exec_id, query, result in completed:
            print(f"\n   Report for '{query}':")
            print(f"   - Path: {result['result']['report_path']}")
            print(f"   - Type: {result['result']['query_type']}")


async def example_3_error_handling():
    """Example 3: Error handling and edge cases."""
    print("\n" + "="*60)
    print("Example 3: Error Handling and Edge Cases")
    print("="*60)
    
    async with httpx.AsyncClient() as client:
        # Test 1: Empty query
        print("\n1. Testing invalid request (empty query)...")
        response = await client.post(
            "http://localhost:8000/analyze-async",
            json={"query": ""}
        )
        if response.status_code == 422:
            print(f"   ✓ Correctly rejected: {response.json()['detail']}")
        
        # Test 2: Missing query field
        print("\n2. Testing invalid request (missing query)...")
        response = await client.post(
            "http://localhost:8000/analyze-async",
            json={"recipient_name": "John"}
        )
        if response.status_code in (422, 400):
            print(f"   ✓ Correctly rejected")
        
        # Test 3: Invalid execution ID
        print("\n3. Testing invalid execution ID...")
        response = await client.get("http://localhost:8000/status/invalid_id")
        if response.status_code == 404:
            print(f"   ✓ Correctly returned 404: {response.json()['detail']}")
        
        # Test 4: Successful start
        print("\n4. Testing valid async request...")
        response = await client.post(
            "http://localhost:8000/analyze-async",
            json={
                "query": "Quick test",
                "recipient_name": "Test User"
            }
        )
        if response.status_code == 202:
            data = response.json()
            print(f"   ✓ Execution started: {data['execution_id']}")
            print(f"   Status: {data['status']}")


async def example_4_monitoring():
    """Example 4: System monitoring and health checks."""
    print("\n" + "="*60)
    print("Example 4: System Monitoring and Health Checks")
    print("="*60)
    
    async with httpx.AsyncClient() as client:
        # Health check
        print("\n1. Health check...")
        response = await client.get("http://localhost:8000/health")
        health = response.json()
        print(f"   Status: {health['status']}")
        print(f"   Timestamp: {health['timestamp']}")
        print(f"   Total Executions: {health['executions']['total']}")
        print(f"   Running: {health['executions']['running']}")
        print(f"   Pending: {health['executions']['pending']}")
        
        # List recent executions
        print("\n2. Recent executions (all)...")
        response = await client.get("http://localhost:8000/executions?limit=5")
        data = response.json()
        print(f"   Total: {data['total']}")
        for exec_data in data['executions'][:3]:
            status = exec_data['status']
            elapsed = exec_data['elapsed_seconds'] or 0
            print(f"   - {exec_data['execution_id']}: {status:10s} ({elapsed:6.1f}s) - {exec_data['query'][:40]}")
        
        # List completed executions
        print("\n3. Recent completed executions...")
        response = await client.get("http://localhost:8000/executions?status=completed&limit=3")
        data = response.json()
        print(f"   Total completed: {data['total']}")
        for exec_data in data['executions']:
            elapsed = exec_data['elapsed_seconds'] or 0
            print(f"   - {exec_data['execution_id']}: {elapsed:6.1f}s - {exec_data['query'][:40]}")


async def example_5_sync_vs_async():
    """Example 5: Compare sync vs async endpoints."""
    print("\n" + "="*60)
    print("Example 5: Sync vs Async Comparison")
    print("="*60)
    
    query = "AAPL stock"
    
    async with httpx.AsyncClient() as client:
        # Async variant (non-blocking)
        print(f"\n1. Async endpoint (non-blocking): {query}")
        start = time.time()
        response = await client.post(
            "http://localhost:8000/analyze-async",
            json={"query": query}
        )
        elapsed_async = time.time() - start
        data = response.json()
        exec_id = data["execution_id"]
        print(f"   ✓ Response time: {elapsed_async*1000:.1f}ms")
        print(f"   Execution ID: {exec_id}")
        print(f"   Status: {data['status']}")
        
        # Sync variant (blocking)
        print(f"\n2. Sync endpoint (blocking): {query}")
        start = time.time()
        try:
            response = await client.post(
                "http://localhost:8000/analyze",
                json={"query": query},
                timeout=300  # 5 minute timeout
            )
            elapsed_sync = time.time() - start
            if response.status_code == 200:
                result = response.json()
                print(f"   ✓ Response time: {elapsed_sync:.1f}s")
                print(f"   Report path: {result['report_path']}")
            else:
                print(f"   ✗ Error: {response.status_code}")
        except asyncio.TimeoutError:
            print(f"   ✗ Timeout after 5 minutes")
        
        print(f"\n3. Comparison:")
        print(f"   Async response: {elapsed_async*1000:.1f}ms (immediate)")
        print(f"   Then: Poll /status/{exec_id} every 5 seconds")
        print(f"   Use async for: Responsive UI, concurrent requests")
        print(f"   Use sync for: Simple scripts, immediate results")


async def main():
    """Run all examples."""
    print("\nFinance Analysis API - Usage Examples")
    print("======================================")
    print(f"Starting at {datetime.now().isoformat()}")
    print("\nMake sure the API is running: python -m latest_ai_flow.api")
    
    try:
        # Test connectivity
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:8000/health", timeout=5)
            if response.status_code == 200:
                print("✓ API is running")
            else:
                print("✗ API returned error")
                return
    except Exception as e:
        print(f"✗ Cannot connect to API: {e}")
        return
    
    # Run examples
    try:
        # Uncomment the examples you want to run:
        
        # await example_1_simple_async()
        # await example_2_batch_processing()
        await example_3_error_handling()
        await example_4_monitoring()
        await example_5_sync_vs_async()
        
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    
    print(f"\n\nCompleted at {datetime.now().isoformat()}")


if __name__ == "__main__":
    asyncio.run(main())
