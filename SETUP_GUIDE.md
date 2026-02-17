# Setup Guide for AWS Lambda S3 Processing Pipeline

## Prerequisites

Before running the tests, you need to have Python installed on your system.

### Installing Python on Windows

1. **Download Python:**
   - Go to [python.org](https://www.python.org/downloads/)
   - Download Python 3.11 or later (recommended: Python 3.11)
   - **Important:** During installation, check "Add Python to PATH"

2. **Verify Installation:**
   ```powershell
   python --version
   # Should output: Python 3.11.x or later
   ```

### Alternative: Using Chocolatey (Windows Package Manager)

```powershell
# Install Chocolatey first (if not installed)
# Then install Python:
choco install python311
```

## Setting Up the Development Environment

### Step 1: Create a Virtual Environment

```powershell
# Navigate to the project directory
cd "D:\sample projects\opentelemetry_test"

# Create a virtual environment
python -m venv venv

# Activate the virtual environment
.\venv\Scripts\Activate.ps1
```

**Note:** If you get an execution policy error, run:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Step 2: Install Dependencies

```powershell
# Install production dependencies
pip install -r requirements.txt

# Install development/test dependencies
pip install -r requirements-dev.txt
```

### Step 3: Verify Installation

```powershell
# Check that pytest is installed
pytest --version

# Check that all packages are installed
pip list
```

## Running the Tests

### Option 1: Run All Core Component Tests

```powershell
# Make sure virtual environment is activated
python run_tests.py
```

### Option 2: Run Tests Individually

```powershell
# Run Config tests
pytest tests/unit/test_config.py -v

# Run FileProcessor tests
pytest tests/unit/test_file_processor.py -v

# Run all unit tests
pytest tests/unit/ -v

# Run with coverage report
pytest tests/unit/ -v --cov=src --cov-report=term-missing
```

### Option 3: Run Specific Test

```powershell
# Run a specific test function
pytest tests/unit/test_config.py::test_validate_succeeds_with_all_required_config -v
```

## Expected Test Results

When you run the tests, you should see output like:

```
tests/unit/test_config.py::test_config_loads_all_environment_variables PASSED
tests/unit/test_config.py::test_config_uses_default_values PASSED
tests/unit/test_config.py::test_validate_succeeds_with_all_required_config PASSED
tests/unit/test_config.py::test_validate_fails_with_missing_input_bucket PASSED
tests/unit/test_config.py::test_validate_fails_with_missing_output_bucket PASSED
tests/unit/test_config.py::test_validate_fails_with_missing_otel_endpoint PASSED
tests/unit/test_config.py::test_validate_fails_with_multiple_missing_vars PASSED
tests/unit/test_config.py::test_config_properties_return_none_when_not_set PASSED

tests/unit/test_file_processor.py::test_process_text_file_with_transformation PASSED
tests/unit/test_file_processor.py::test_process_preserves_metadata PASSED
tests/unit/test_file_processor.py::test_process_unsupported_format_raises_error PASSED
tests/unit/test_file_processor.py::test_process_json_format PASSED
tests/unit/test_file_processor.py::test_process_empty_content PASSED
tests/unit/test_file_processor.py::test_process_no_content_type_assumes_text PASSED
tests/unit/test_file_processor.py::test_process_invalid_utf8_raises_processing_error PASSED

======================== 15 passed in 0.XX s ========================
```

## Troubleshooting

### Issue: "pytest: command not found"

**Solution:** Make sure you've activated the virtual environment and installed dependencies:
```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

### Issue: "ModuleNotFoundError: No module named 'src'"

**Solution:** Make sure you're running tests from the project root directory:
```powershell
cd "D:\sample projects\opentelemetry_test"
pytest tests/unit/ -v
```

### Issue: Virtual environment activation fails

**Solution:** You may need to change the execution policy:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Issue: Tests fail with import errors

**Solution:** Ensure all dependencies are installed:
```powershell
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

## Next Steps

Once all tests pass:

1. ✅ Core components (Config and FileProcessor) are working correctly
2. Continue with Task 5: Implement OpenTelemetry instrumentation
3. Continue with Task 6: Implement S3 client with retry logic

## Code Review Summary

I've reviewed the existing code and created missing tests:

### ✅ FileProcessor (`src/file_processor.py`)
- Correctly transforms text content (uppercase + prefix)
- Preserves metadata during processing
- Validates file formats and raises appropriate errors
- Handles edge cases (empty content, invalid UTF-8)
- All 7 unit tests should pass

### ✅ Config (`src/config.py`)
- Reads configuration from environment variables
- Provides default values for optional config
- Validates required configuration
- Raises descriptive errors for missing config
- All 8 unit tests created and should pass

### Total Tests: 15 unit tests for core components

All code appears to be correctly implemented according to the design specification!
