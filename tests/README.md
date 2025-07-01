# Test Suite

This directory contains the comprehensive test suite for the lerbay project.

## Structure

```
tests/
├── conftest.py                          # Shared pytest fixtures
├── fixtures/
│   ├── __init__.py
│   ├── ebay_responses.py               # Sample eBay API responses
│   ├── gsheets_data.py                 # Mock Google Sheets data
│   └── test_data.py                    # Common test data
├── unit/
│   ├── __init__.py
│   ├── test_ebay_*.py                  # eBay API wrapper tests
│   ├── test_gsheets_*.py               # Google Sheets persistence tests
│   └── test_gworkbook.py               # Google Sheets workbook tests
└── integration/
    ├── __init__.py
    └── test_upload_flow.py             # End-to-end upload workflow tests
```

## Running Tests

### Install test dependencies
```bash
uv sync --group dev
```

### Run all tests
```bash
pytest
```

### Run specific test file
```bash
pytest tests/unit/test_ebay_oauth_manager.py
```

### Run with coverage
```bash
pytest --cov=. --cov-report=html
```

### Run only unit tests
```bash
pytest -m unit tests/unit/
```

### Run only integration tests
```bash
pytest -m integration tests/integration/
```

### Run with verbose output
```bash
pytest -v
```

## Test Philosophy

Each class/module gets two main test methods:

1. **Happy Path Test** (`test_*_happy_path`):
   - Tests the normal, successful flow
   - Verifies all methods work correctly together
   - Uses mock data that succeeds

2. **Unhappy Path Test** (`test_*_unhappy_path`):
   - Tests multiple failure scenarios combined
   - Verifies error handling and edge cases
   - Avoids separate tests for every edge case

Example:
```python
def test_oauth_happy_path(self, mocker, fixtures):
    """Exchange code, save tokens, refresh token, load from file"""
    # Test successful authorization flow

def test_oauth_unhappy_path(self, mocker):
    """Failed exchange, expired tokens, file not found, network errors"""
    # Test multiple failure scenarios combined
```

## Fixtures

### conftest.py

Common fixtures available to all tests:

- `mock_gworkbook`: Mock Google Sheets workbook
- `mock_ebay_oauth_manager`: Mock eBay OAuth manager with valid tokens
- `mock_requests_post`: Mock requests.post()
- `mock_requests_get`: Mock requests.get()
- `mock_requests_request`: Mock requests.request()
- `mock_file_operations`: Mock file I/O
- `mock_datetime`: Mock datetime

### fixtures/

- `ebay_responses.py`: Sample XML responses and JSON data from eBay API
- `gsheets_data.py`: Sample DataFrames and mock sheet data
- `test_data.py`: Common test data structures (configs, items, etc.)

## Mocking Patterns

### Mocking Google Sheets

```python
def test_example(mock_gworkbook):
    df = pd.DataFrame([{"title": "Test", "price": 10.0}])
    mock_gworkbook.df.return_value = df

    persister = GSheetsListingPersister(mock_gworkbook)
    result = persister.get_listing_input_by_title("Test")
```

### Mocking eBay API

```python
def test_example(mocker, mock_requests_post):
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"access_token": "test"}
    mock_requests_post.return_value = mock_response
```

### Mocking HTTP Responses

```python
def test_example(mocker):
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.text = "<xml>...</xml>"
    mocker.patch("requests.post", return_value=mock_response)
```

## Coverage

Current coverage target: **70%+**

View coverage reports:
```bash
pytest --cov=. --cov-report=html
open htmlcov/index.html
```

## Naming Conventions

- Test files: `test_*.py`
- Test classes: `TestClassName`
- Test methods: `test_method_description`
- Fixtures: `mock_*` or descriptive names

Example: `tests/unit/test_ebay_oauth_manager.py`
- `TestEbayOAuthManager.test_oauth_happy_path()`
- `TestEbayOAuthManager.test_oauth_unhappy_path()`

## Adding New Tests

1. Create test file in appropriate directory (`unit/` or `integration/`)
2. Import required fixtures from `conftest.py`
3. Create test class: `class Test<ClassName>:`
4. Implement happy path and unhappy path tests
5. Mark integration tests: `@pytest.mark.integration`

Example:
```python
import pytest
from MyClass import MyClass

class TestMyClass:
    """Tests for MyClass"""

    @pytest.mark.unit
    def test_my_method_happy_path(self, mock_gworkbook):
        """Test successful operation"""
        pass

    @pytest.mark.unit
    def test_my_method_unhappy_path(self, mocker):
        """Test failure scenarios"""
        pass
```
