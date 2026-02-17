# Quick Start - Running Core Component Tests

## 🚀 Fast Setup (5 minutes)

### 1. Install Python 3.11+
Download from: https://www.python.org/downloads/
✅ **Important:** Check "Add Python to PATH" during installation

### 2. Setup Virtual Environment
```powershell
# In project directory
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies
```powershell
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 4. Run Tests
```powershell
python run_tests.py
```

## ✅ Expected Result

```
Running Core Component Tests
============================================================

📋 Running Config tests...
tests/unit/test_config.py ........                    [100%]

📋 Running FileProcessor tests...
tests/unit/test_file_processor.py .......             [100%]

============================================================
Test Summary
============================================================
✅ All core component tests passed!
```

## 📊 What's Being Tested

### Config Class (8 tests)
- ✅ Loads environment variables correctly
- ✅ Uses default values for optional config
- ✅ Validates required configuration
- ✅ Raises errors for missing config

### FileProcessor Class (7 tests)
- ✅ Transforms text content correctly
- ✅ Preserves metadata during processing
- ✅ Validates file formats
- ✅ Handles edge cases (empty files, invalid UTF-8)

## 🔧 Troubleshooting

**Virtual environment won't activate?**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**pytest not found?**
```powershell
pip install -r requirements-dev.txt
```

**Import errors?**
Make sure you're in the project root directory!

## 📝 Task 4 Completion Checklist

- [ ] Python 3.11+ installed
- [ ] Virtual environment created and activated
- [ ] Dependencies installed
- [ ] All Config tests pass (8/8)
- [ ] All FileProcessor tests pass (7/7)
- [ ] Ready to proceed to Task 5 (OpenTelemetry instrumentation)

---

**Need help?** See `SETUP_GUIDE.md` for detailed instructions.
