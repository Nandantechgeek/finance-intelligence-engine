#!/usr/bin/env python
"""
Validation script for configurable storage backend switching.

This script demonstrates and validates the storage backend configuration system.
Run with: python validation_storage_backends.py
"""

import os
import sys
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def test_config_methods():
    """Test Config class storage methods."""
    print("\n" + "="*70)
    print("TEST 1: Config Methods Validation")
    print("="*70)
    
    from latest_ai_flow.config import Config
    
    # Test get_storage_mode()
    mode = Config.get_storage_mode()
    print(f"✓ Config.get_storage_mode() = '{mode}'")
    assert mode in ("local", "gcp"), f"Invalid mode: {mode}"
    
    # Test is_gcp_configured()
    configured = Config.is_gcp_configured()
    print(f"✓ Config.is_gcp_configured() = {configured}")
    
    # Show all storage config values
    print(f"\nStorage Configuration:")
    print(f"  STORAGE_MODE: {Config.STORAGE_MODE}")
    print(f"  GCP_PROJECT_ID: {Config.GCP_PROJECT_ID or '(not set)'}")
    print(f"  GCP_BUCKET_NAME: {Config.GCP_BUCKET_NAME or '(not set)'}")
    print(f"  GCP_CREDENTIALS_PATH: {Config.GCP_CREDENTIALS_PATH or '(not set)'}")
    
    return True


def test_output_manager_local():
    """Test OutputManager with local storage (default)."""
    print("\n" + "="*70)
    print("TEST 2: OutputManager with Local Storage")
    print("="*70)
    
    from latest_ai_flow.output_manager import OutputManager
    from datetime import datetime
    import tempfile
    
    # Create temporary directory for testing
    with tempfile.TemporaryDirectory() as tmpdir:
        print(f"Using temporary directory: {tmpdir}")
        
        # Initialize OutputManager with local storage backend
        manager = OutputManager(base_dir=tmpdir, use_storage_backend=True)
        print(f"✓ OutputManager initialized (use_storage_backend=True)")
        print(f"  Storage backend: {manager.storage_backend}")
        print(f"  Base directory: {manager.base_dir}")
        
        # Save a test report
        test_content = "# Test Report\n\nThis is a test report."
        report_path = manager.save_report(
            report_content=test_content,
            query_type="test_query",
            topic="Test Topic",
            timestamp=datetime(2026, 5, 11, 14, 30, 0)
        )
        
        print(f"✓ Report saved: {report_path}")
        
        # Verify file exists
        assert report_path.exists(), f"Report file not found: {report_path}"
        print(f"✓ Report file verified to exist")
        
        # Verify content
        with open(report_path) as f:
            saved_content = f.read()
        assert saved_content == test_content, "Report content mismatch"
        print(f"✓ Report content verified")
        
        # Check index
        index_path = Path(tmpdir) / "index.json"
        assert index_path.exists(), "Index file not created"
        print(f"✓ Index file created")
    
    return True


def test_output_manager_forced_local():
    """Test OutputManager with local storage forced."""
    print("\n" + "="*70)
    print("TEST 3: OutputManager with Forced Local Storage")
    print("="*70)
    
    from latest_ai_flow.output_manager import OutputManager
    from datetime import datetime
    import tempfile
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Initialize OutputManager with forced local storage
        manager = OutputManager(base_dir=tmpdir, use_storage_backend=False)
        print(f"✓ OutputManager initialized (use_storage_backend=False)")
        print(f"  Storage backend: {manager.storage_backend}")
        
        # Verify backend is None
        assert manager.storage_backend is None, "Backend should be None"
        print(f"✓ Storage backend is None (forced local)")
        
        # Save a test report
        test_content = "# Forced Local Test\n\nUsing local storage."
        report_path = manager.save_report(
            report_content=test_content,
            query_type="local_test",
            topic="Local Storage Test",
            timestamp=datetime(2026, 5, 11, 14, 35, 0)
        )
        
        print(f"✓ Report saved: {report_path}")
        assert report_path.exists(), "Report file not found"
        print(f"✓ Report file verified")
    
    return True


def test_environment_detection():
    """Test environment variable detection."""
    print("\n" + "="*70)
    print("TEST 4: Environment Variable Detection")
    print("="*70)
    
    from latest_ai_flow.config import Config
    
    # Test default values
    print(f"Current environment configuration:")
    print(f"  STORAGE_MODE (from env): {os.getenv('STORAGE_MODE', 'not set')}")
    print(f"  GCP_PROJECT_ID (from env): {os.getenv('GCP_PROJECT_ID', 'not set')}")
    print(f"  GCP_BUCKET_NAME (from env): {os.getenv('GCP_BUCKET_NAME', 'not set')}")
    print(f"  GCP_CREDENTIALS_PATH (from env): {os.getenv('GCP_CREDENTIALS_PATH', 'not set')}")
    
    print(f"\nParsed configuration:")
    print(f"  Config.STORAGE_MODE: {Config.STORAGE_MODE}")
    print(f"  Config.get_storage_mode(): {Config.get_storage_mode()}")
    print(f"  Config.is_gcp_configured(): {Config.is_gcp_configured()}")
    
    return True


def test_fallback_behavior():
    """Test fallback behavior when backend fails."""
    print("\n" + "="*70)
    print("TEST 5: Fallback Behavior Simulation")
    print("="*70)
    
    from latest_ai_flow.output_manager import OutputManager
    import tempfile
    from pathlib import Path
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a manager with a mock that will fail
        manager = OutputManager(base_dir=tmpdir, use_storage_backend=False)
        
        # Pre-create the query type directory
        query_dir = Path(tmpdir) / "fallback_test"
        query_dir.mkdir(parents=True, exist_ok=True)
        
        # Manually set a failing backend to simulate error
        class FailingBackend:
            def save_file(self, path, content):
                raise Exception("Simulated backend failure")
        
        manager.storage_backend = FailingBackend()
        print(f"✓ Installed failing backend for testing")
        
        # Try to save - should fail over to local storage
        from datetime import datetime
        try:
            report_path = manager.save_report(
                report_content="Test content",
                query_type="fallback_test",
                topic="Testing fallback",
                timestamp=datetime(2026, 5, 11, 14, 40, 0)
            )
            print(f"✓ Report saved despite backend failure: {report_path}")
            assert report_path.exists(), "Report should exist after fallback"
            print(f"✓ Fallback to local storage successful")
            return True
        except Exception as e:
            print(f"✗ Fallback failed: {e}")
            return False


def main():
    """Run all validation tests."""
    print("\n" + "="*70)
    print("STORAGE BACKEND CONFIGURATION VALIDATION")
    print("="*70)
    
    tests = [
        ("Config Methods", test_config_methods),
        ("OutputManager Local Storage", test_output_manager_local),
        ("OutputManager Forced Local", test_output_manager_forced_local),
        ("Environment Detection", test_environment_detection),
        ("Fallback Behavior", test_fallback_behavior),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result, None))
        except Exception as e:
            results.append((test_name, False, str(e)))
            logger.error(f"Test '{test_name}' failed: {e}", exc_info=True)
    
    # Print summary
    print("\n" + "="*70)
    print("VALIDATION SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result, _ in results if result)
    total = len(results)
    
    for test_name, result, error in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")
        if error:
            print(f"       Error: {error}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n✓ All validation tests passed!")
        return 0
    else:
        print(f"\n✗ {total - passed} test(s) failed!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
