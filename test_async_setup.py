#!/usr/bin/env python
"""Quick verification script for async execution setup."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_imports():
    """Test all module imports."""
    print("Testing imports...")
    
    try:
        from latest_ai_flow.execution_manager import ExecutionManager, ExecutionStatus
        print("  ✓ execution_manager imports OK")
    except Exception as e:
        print(f"  ✗ execution_manager import failed: {e}")
        return False
    
    try:
        from latest_ai_flow.async_execution import async_run_analysis, async_classify_query
        print("  ✓ async_execution imports OK")
    except Exception as e:
        print(f"  ✗ async_execution import failed: {e}")
        return False
    
    try:
        from latest_ai_flow.api import app, execution_manager
        print("  ✓ api module imports OK")
        print(f"    - FastAPI app: {app.title}")
        
        # Count endpoints
        endpoints = []
        for route in app.routes:
            if hasattr(route, 'path'):
                endpoints.append(route.path)
        print(f"    - Registered endpoints: {len(endpoints)}")
        for ep in sorted(set(endpoints)):
            print(f"      • {ep}")
        
    except Exception as e:
        print(f"  ✗ api import failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


def test_execution_manager():
    """Test ExecutionManager basic functionality."""
    import asyncio
    from latest_ai_flow.execution_manager import ExecutionManager, ExecutionStatus
    
    print("\nTesting ExecutionManager...")
    
    async def run_tests():
        manager = ExecutionManager(state_file=None)  # No persistence for test
        
        # Create execution
        ctx = await manager.create_execution("Test query", "John Doe")
        print(f"  ✓ Created execution: {ctx.execution_id}")
        
        # Update status
        success = await manager.update_status(ctx.execution_id, ExecutionStatus.RUNNING, "Testing")
        print(f"  ✓ Updated status: {success}")
        
        # Get execution
        retrieved = await manager.get_execution(ctx.execution_id)
        print(f"  ✓ Retrieved execution: {retrieved.status.value}")
        
        # List executions
        executions = manager.list_executions()
        print(f"  ✓ Listed {len(executions)} executions")
        
        return True
    
    try:
        result = asyncio.run(run_tests())
        return result
    except Exception as e:
        print(f"  ✗ ExecutionManager test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("Async Execution Setup Verification")
    print("=" * 50)
    
    # Test imports
    if not test_imports():
        print("\n✗ Import tests failed")
        return 1
    
    # Test ExecutionManager
    if not test_execution_manager():
        print("\n✗ ExecutionManager tests failed")
        return 1
    
    print("\n" + "=" * 50)
    print("✓ All verification tests passed!")
    print("\nNext steps:")
    print("1. Start API: python -m latest_ai_flow.api")
    print("2. Test endpoints: python examples_async_api.py")
    print("3. Read guide: cat ASYNC_QUICK_START.md")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
