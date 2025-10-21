# 🧪 Testing and Logging Documentation

## Overview

The W9 Analyzer includes a comprehensive testing framework and production-ready logging system. This document demonstrates both capabilities in detail.

---

## 🧪 Testing Framework

### Test Suite Structure

The project includes **80+ test cases** across 5 test modules:

```
tests/
├── conftest.py              # Pytest fixtures and configuration
├── test_models.py           # Model validation tests (14 tests)
├── test_database.py         # Database operation tests (15 tests)
├── test_extractor.py        # W9 extraction tests (18 tests)
├── test_query_service.py    # Analytics and query tests (20 tests)
└── test_api.py             # API integration tests (25+ tests)
```

### Running Tests

#### Run All Tests
```bash
# Run full test suite with coverage
pytest tests/ -v --cov=src --cov-report=html

# Run fast without coverage
pytest tests/ -v
```

#### Run Specific Test Modules
```bash
# Model tests only
pytest tests/test_models.py -v

# Database tests only
pytest tests/test_database.py -v

# API tests only
pytest tests/test_api.py -v
```

#### Run Specific Test Cases
```bash
# Run single test
pytest tests/test_models.py::TestW9FormCreate::test_valid_w9_form_create -v

# Run all tests in a class
pytest tests/test_models.py::TestW9FormCreate -v
```

### Test Coverage

#### Example Test Output
```
tests/test_models.py::TestBusinessTypeEnum::test_all_business_types_exist PASSED [  7%]
tests/test_models.py::TestBusinessTypeEnum::test_business_type_values PASSED [ 14%]
tests/test_models.py::TestW9FormCreate::test_valid_w9_form_create PASSED [ 21%]
tests/test_models.py::TestW9FormCreate::test_w9_form_create_minimal PASSED [ 28%]
tests/test_models.py::TestW9FormCreate::test_w9_form_create_invalid_name PASSED [ 35%]
...
======================= 14 passed, 10 warnings in 0.17s ========================
```

### Test Categories

#### 1. Model Tests (`test_models.py`)
Tests Pydantic and SQLAlchemy models:
- ✅ Field validation (length, format, required fields)
- ✅ Enum value validation
- ✅ Business type enumeration
- ✅ Database constraints
- ✅ Model serialization/deserialization

**Example:**
```python
def test_w9_form_create_invalid_name(self):
    """Test W9FormCreate with invalid name."""
    with pytest.raises(ValidationError):
        W9FormCreate(name="")  # Empty name should fail
```

#### 2. Database Tests (`test_database.py`)
Tests database operations:
- ✅ Database initialization
- ✅ Table creation
- ✅ Session management
- ✅ Connection pooling
- ✅ Transaction handling

**Example:**
```python
def test_database_initialization(self):
    """Test database manager initialization."""
    db = DatabaseManager(":memory:")
    assert db.engine is not None
    assert db.SessionLocal is not None
```

#### 3. Extractor Tests (`test_extractor.py`)
Tests W9 form extraction:
- ✅ PDF file handling
- ✅ Image file handling
- ✅ File hash generation
- ✅ OpenAI API integration (mocked)
- ✅ Error handling for invalid files

**Example:**
```python
def test_extract_from_invalid_file_type(self):
    """Test extraction with unsupported file type."""
    extractor = W9Extractor()
    with pytest.raises(ValueError, match="Unsupported file type"):
        extractor.extract_from_file("test.txt")
```

#### 4. Query Service Tests (`test_query_service.py`)
Tests analytics and querying:
- ✅ Business type counting
- ✅ State-based aggregation
- ✅ Name search functionality
- ✅ Summary statistics
- ✅ Natural language queries

**Example:**
```python
def test_count_by_business_type(self, db_session):
    """Test counting forms by business type."""
    service = QueryService(db_session)
    counts = service.count_by_business_type()
    assert isinstance(counts, dict)
    assert sum(counts.values()) == 10  # Total forms
```

#### 5. API Tests (`test_api.py`)
Integration tests for API endpoints:
- ✅ File upload endpoints
- ✅ Query and filter endpoints
- ✅ Analytics endpoints
- ✅ Error response handling
- ✅ Rate limiting behavior

**Example:**
```python
def test_upload_w9_form(self, client, sample_pdf):
    """Test W9 form upload endpoint."""
    response = client.post(
        "/w9/upload",
        files={"file": ("test.pdf", sample_pdf, "application/pdf")}
    )
    assert response.status_code == 201
    assert "id" in response.json()
```

### Test Fixtures

Common fixtures defined in `conftest.py`:
```python
@pytest.fixture
def db_session():
    """Provide a database session for testing."""
    db = DatabaseManager(":memory:")
    db.create_tables()
    with db.get_session() as session:
        yield session

@pytest.fixture
def client():
    """Provide a FastAPI test client."""
    return TestClient(app)

@pytest.fixture
def sample_pdf():
    """Provide sample PDF content for testing."""
    # Returns mock PDF data
    ...
```

---

## 📝 Logging System

### Logging Features

The W9 Analyzer uses **structured JSON logging** with the following features:

#### ✅ Multiple Log Levels
- **DEBUG**: Detailed debugging information
- **INFO**: General operational messages
- **WARNING**: Warning messages for potential issues
- **ERROR**: Error messages with optional exception tracebacks

#### ✅ Structured Format
All logs are in JSON format for easy parsing:
```json
{
    "asctime": "2025-10-20 16:25:44",
    "name": "w9_analyzer",
    "levelname": "ERROR",
    "message": "OpenAI API request failed",
    "error_code": "API_001",
    "status_code": 429,
    "retry_after": "60s"
}
```

#### ✅ Contextual Information
Add custom fields using the `extra` parameter:
```python
logger.info(
    "W9 form uploaded successfully",
    extra={
        "file_name": "acme_corp_w9.pdf",
        "file_size": "245KB",
        "user_id": "user_123"
    }
)
```

#### ✅ Exception Tracking
Full exception tracebacks with `exc_info=True`:
```python
try:
    result = process_w9_form(file)
except Exception as e:
    logger.error(
        "W9 processing failed",
        exc_info=True,
        extra={"file": file.name}
    )
```

### Logging Examples

#### 1. INFO Level - Normal Operations
```python
logger.info("W9 form uploaded successfully", extra={
    "file_name": "acme_corp_w9.pdf",
    "file_size": "245KB",
    "user_id": "user_123"
})
```

**Output:**
```
2025-10-20 16:25:44 - w9_analyzer - INFO - W9 form uploaded successfully
```

#### 2. WARNING Level - Potential Issues
```python
logger.warning("Rate limit threshold approaching", extra={
    "current_requests": 95,
    "limit": 100,
    "window": "1 minute"
})
```

**Output:**
```
2025-10-20 16:25:44 - w9_analyzer - WARNING - Rate limit threshold approaching
```

#### 3. ERROR Level - Errors
```python
logger.error("OpenAI API request failed", extra={
    "error_code": "API_001",
    "status_code": 429,
    "retry_after": "60s"
})
```

**Output:**
```
2025-10-20 16:25:44 - w9_analyzer - ERROR - OpenAI API request failed
```

#### 4. ERROR Level with Exception
```python
try:
    raise ValueError("Invalid TIN format: must be 9 digits")
except Exception as e:
    logger.error(
        "W9 validation failed",
        exc_info=True,
        extra={
            "file": "invalid_w9.pdf",
            "field": "tin",
            "value_received": "12-345"
        }
    )
```

**Output:**
```
2025-10-20 16:25:44 - w9_analyzer - ERROR - W9 validation failed
Traceback (most recent call last):
  File "example.py", line 2, in <module>
    raise ValueError("Invalid TIN format: must be 9 digits")
ValueError: Invalid TIN format: must be 9 digits
```

### Logging Configuration

#### Location
Log configuration is in `src/logger.py`:
```python
import logging
from pythonjsonlogger import jsonlogger

# Configure logger
logger = logging.getLogger("w9_analyzer")
logger.setLevel(logging.INFO)

# File handler with JSON formatting
file_handler = logging.FileHandler("w9_analyzer.log")
json_formatter = jsonlogger.JsonFormatter(
    "%(asctime)s %(name)s %(levelname)s %(message)s"
)
file_handler.setFormatter(json_formatter)

# Console handler with standard formatting
console_handler = logging.StreamHandler()
console_formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
console_handler.setFormatter(console_formatter)

logger.addHandler(file_handler)
logger.addHandler(console_handler)
```

#### Environment Variables
Control logging via `.env`:
```bash
LOG_LEVEL=INFO        # DEBUG, INFO, WARNING, ERROR
LOG_FILE=w9_analyzer.log
```

### API Error Logging

The API automatically logs all errors with context:

#### 404 Errors
```bash
curl "http://localhost:8000/nonexistent-endpoint"
```
**Response:**
```json
{
    "detail": "Not Found"
}
```
**Log:** Automatically logged by FastAPI

#### Validation Errors
```bash
curl -X POST "http://localhost:8000/analytics/query?question="
```
**Response:**
```json
{
    "detail": [
        {
            "type": "string_too_short",
            "loc": ["query", "question"],
            "msg": "String should have at least 1 character"
        }
    ]
}
```
**Log:** Validation errors are automatically logged

#### Application Errors
```python
# In src/api/main.py
try:
    result = extractor.extract_from_file(file_path)
except Exception as e:
    logger.error(f"Error processing W9 form: {e}", exc_info=True)
    raise HTTPException(
        status_code=500,
        detail=f"Error processing W9 form: {str(e)}"
    )
```

---

## 🎯 Error Handling Examples

### 1. File Not Found
```python
try:
    result, hash_val = extractor.extract_from_file("nonexistent.pdf")
except FileNotFoundError as e:
    logger.error(f"File not found: {e}", exc_info=True)
```

**Output:**
```
2025-10-20 16:25:45 - w9_analyzer - ERROR - File not found: nonexistent.pdf
```

### 2. Database Errors
```python
try:
    db = DatabaseManager(database_url="invalid://url")
    db.create_tables()
except Exception as e:
    logger.error(f"Database error: {e}", exc_info=True)
```

**Output:**
```
2025-10-20 16:25:45 - w9_analyzer - ERROR - Database error: ...
Traceback (most recent call last):
  ...
```

### 3. Validation Errors
```python
try:
    form = W9FormCreate(
        name="",  # Invalid
        state="INVALID",  # Invalid
    )
except ValidationError as e:
    logger.error(f"Validation error: {e}", exc_info=False)
```

**Output:**
```
2025-10-20 16:25:45 - w9_analyzer - ERROR - Validation error: ...
```

---

## 🚀 Running the Demonstration

### Interactive Demo Script
```bash
# Run comprehensive demonstration
./venv/bin/python3 scripts/demo_testing_logging.py
```

**This script demonstrates:**
1. ✅ Test suite structure
2. ✅ Logging features overview
3. ✅ All log levels in action
4. ✅ Error handling examples
5. ✅ Sample test execution

### Quick Test Commands
```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific module
pytest tests/test_models.py -v

# Run and show logs
pytest tests/ -v -s
```

### Check Logs
```bash
# View all logs
cat w9_analyzer.log

# View recent logs
tail -50 w9_analyzer.log

# View errors only
grep ERROR w9_analyzer.log

# View JSON formatted logs
cat w9_analyzer.log | jq .
```

---

## 📊 Test Coverage Report

Generate detailed coverage report:
```bash
# Generate HTML coverage report
pytest tests/ --cov=src --cov-report=html

# Open in browser
open htmlcov/index.html
```

**Expected coverage:** 80%+ across all modules

---

## 🔍 Monitoring Logs in Production

### Real-time Log Monitoring
```bash
# Follow logs in real-time
tail -f w9_analyzer.log

# Follow and filter errors
tail -f w9_analyzer.log | grep ERROR

# Follow with JSON parsing
tail -f w9_analyzer.log | jq .
```

### Log Analysis
```bash
# Count error types
grep ERROR w9_analyzer.log | wc -l

# Find specific errors
grep "Database connection failed" w9_analyzer.log

# Extract error codes
grep "error_code" w9_analyzer.log | jq .error_code
```

---

## 📚 Best Practices

### Testing
1. ✅ Run tests before committing code
2. ✅ Maintain >80% code coverage
3. ✅ Write tests for new features
4. ✅ Use fixtures for common setup
5. ✅ Mock external dependencies (OpenAI API, etc.)

### Logging
1. ✅ Use appropriate log levels
2. ✅ Include contextual information with `extra`
3. ✅ Always log exceptions with `exc_info=True`
4. ✅ Use structured logging for production
5. ✅ Monitor logs regularly for errors
6. ✅ Set up log rotation for large deployments

---

## 🎉 Summary

### Testing Capabilities
- ✅ **80+ test cases** covering all major functionality
- ✅ **Unit tests** for models, database, extractors
- ✅ **Integration tests** for API endpoints
- ✅ **Code coverage reporting** with detailed HTML reports
- ✅ **Pytest fixtures** for consistent test setup
- ✅ **Mocking** for external dependencies

### Logging Capabilities
- ✅ **Structured JSON logging** for easy parsing
- ✅ **Multiple log levels** (DEBUG, INFO, WARNING, ERROR)
- ✅ **Exception tracking** with full stack traces
- ✅ **Contextual information** via extra fields
- ✅ **File and console output**
- ✅ **Production-ready** configuration
- ✅ **API error logging** with proper status codes

---

**Version**: 2.0.0
**Last Updated**: October 20, 2025

