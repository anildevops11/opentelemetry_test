#!/usr/bin/env python3
"""
Simple test runner script for core components.

This script can be run to verify that Config and FileProcessor tests pass.
Run with: python run_tests.py
"""

import sys
import subprocess


def main():
    """Run tests for core components."""
    print("=" * 60)
    print("Running Core Component Tests")
    print("=" * 60)
    
    # Check if pytest is available
    try:
        import pytest
    except ImportError:
        print("\n❌ pytest is not installed!")
        print("\nPlease install dependencies first:")
        print("  pip install -r requirements-dev.txt")
        return 1
    
    # Run Config tests
    print("\n📋 Running Config tests...")
    result_config = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/unit/test_config.py", "-v"],
        capture_output=False
    )
    
    # Run FileProcessor tests
    print("\n📋 Running FileProcessor tests...")
    result_processor = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/unit/test_file_processor.py", "-v"],
        capture_output=False
    )
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    if result_config.returncode == 0 and result_processor.returncode == 0:
        print("✅ All core component tests passed!")
        return 0
    else:
        print("❌ Some tests failed. Please review the output above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
