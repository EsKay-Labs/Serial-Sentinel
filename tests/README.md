# Serial Sentinel MCP - Testing Guide

## 🧪 Test Structure

Per GEMINI.md §7 - Testing Requirements, this project maintains **90%+ test coverage**

with a focus on reliability and maintainability.

```
tests/
├── conftest.py              # Shared fixtures & pytest configuration
├── unit/                    # Fast, isolated tests (80% of tests)
│   ├── test_serial_manager.py
│   ├── test_plot_manager.py
│   ├── test_ipc_handler.py
│   └── test_utils.py
├── integration/             # Component interaction tests (15%)
│   ├── test_gui_serial_integration.py
│   └── test_ipc_flow.py
├── e2e/                     # End-to-end workflows (5%)
│   └── test_full_session.py
└── fixtures/                # Reusable test fixtures
    ├── serial_fixtures.py   # Mock serial ports
    └── gui_fixtures.py      # Mock GUI components
```

---

## 🚀 Running Tests

### **Quick Start:**

```bash
# Activate virtual environment
.\venv\Scripts\activate

# Run all tests with coverage
pytest

# Run specific test categories
pytest -m unit          # Fast unit tests only
pytest -m integration   # Integration tests
pytest -m "not slow"    # Skip slow tests
```

### **Coverage Reports:**

```bash
# Generate HTML coverage report
pytest --cov=SerialSentinel_GUI --cov-report=html

# Open in browser
start htmlcov/index.html

# Terminal report with missing lines
pytest --cov=SerialSentinel_GUI --cov-report=term-missing
```

### **Continuous Testing (Watch Mode):**

```bash
# Install pytest-watch
pip install pytest-watch

# Auto-run tests on file changes
ptw
```

---

## 📊 Test Markers

Tests are categorized using pytest markers:

| Marker                     | Description                  | Usage                   |
| -------------------------- | ---------------------------- | ----------------------- |
| `@pytest.mark.unit`        | Fast, isolated unit tests    | `pytest -m unit`        |
| `@pytest.mark.integration` | Component interaction tests  | `pytest -m integration` |
| `@pytest.mark.e2e`         | End-to-end workflow tests    | `pytest -m e2e`         |
| `@pytest.mark.slow`        | Tests taking >1 second       | `pytest -m "not slow"`  |
| `@pytest.mark.gui`         | Requires GUI components      | `pytest -m gui`         |
| `@pytest.mark.serial`      | Requires serial port mocking | `pytest -m serial`      |

---

## 🎯 Writing Tests

### **AAA Pattern (Arrange-Act-Assert):**

```python
import pytest
from SerialSentinel_GUI.serial_manager import SerialManager

@pytest.mark.unit
def test_serial_manager_connect_success(mock_serial_class, mock_serial_port):
    # Arrange
    manager = SerialManager()
    manager._serial_class = mock_serial_class

    # Act
    result = manager.connect("COM3", 115200)

    # Assert
    assert result is True
    mock_serial_class.assert_called_once_with("COM3", 115200, timeout=1.0)
    mock_serial_port.open.assert_called_once()
```

### **Using Fixtures:**

```python
@pytest.mark.unit
@pytest.mark.serial
def test_data_reading(mock_serial_port, serial_data_stream):
    # Mock serial port returns data stream
    mock_serial_port.readline.side_effect = serial_data_stream

    # Test code here
    manager = SerialManager()
    manager._serial = mock_serial_port
    line = manager._serial.readline()

    assert line == b"[INFO] System initialized\n"
```

### **Parametrized Tests:**

```python
@pytest.mark.unit
@pytest.mark.parametrize("baud_rate,expected", [
    (9600, True),
    (115200, True),
    (999999, False),  # Invalid rate
])
def test_baud_rate_validation(baud_rate, expected):
    result = validate_baud_rate(baud_rate)
    assert result == expected
```

---

##Coverage Targets

Per GEMINI.md §7.1:

| Component         | Target   | Critical |
| ----------------- | -------- | -------- |
| **Domain Logic**  | 95%+     | 90%+     |
| **Service Layer** | 90%+     | 85%+     |
| **Presentation**  | 70%+     | 60%+     |
| **Overall**       | **90%+** | **80%+** |

**Quality Gates:**

- ✅ Cannot merge PR if coverage < 90%
- ✅ Cannot merge if new code has < 95% coverage
- ✅ Pre-commit hook runs tests automatically

---

## 🔧 Debugging Tests

### **Run Single Test:**

```bash
pytest tests/unit/test_serial_manager.py::test_connect_success -v
```

### **Drop into Debugger on Failure:**

```bash
pytest --pdb
```

### **Print Output:**

```bash
pytest -s  # Show print() statements
pytest --log-cli-level=DEBUG  # Show debug logs
```

### **Last Failed Tests:**

```bash
pytest --lf  # Re-run only failed tests
pytest --ff  # Failed first, then others
```

---

## 🎓 Best Practices

Per GEMINI.md §7.3:

1. **✅ Test Behavior, Not Implementation**

   - Test what the code does, not how it does it
   - Avoid testing private methods directly

2. **✅ One Assertion Per Test (Guideline)**

   - Keep assertions focused
   - Multiple assertions OK if testing related state

3. **✅ Use Fixtures Over Setup/Teardown**

   - More flexible and composable
   - Explicit dependencies

4. **✅ Mock External Dependencies**

   - Serial ports, file I/O, network calls
   - Keeps tests fast and deterministic

5. **✅ Descriptive Test Names**

   - `test_<method>_<scenario>_<expected_result>`
   - Example: `test_connect_when_port_busy_returns_false`

6. **❌ Avoid Test Interdependence**
   - Each test should run in isolation
   - Don't rely on test execution order

---

## 📈 Continuous Integration

Tests run automatically on every:

- Push to any branch
- Pull request creation
- Pre-commit hook (local)

**CI Pipeline:**

```yaml
# .github/workflows/test.yml (to be created)
- Run pytest with coverage
- Upload coverage to Codecov
- Fail if coverage < 90%
- Fail if MyPy strict mode has errors
```

---

## 🐛 Common Issues

### **Import Errors:**

```bash
# Ensure package is importable
pip install -e .

# Or add project root to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

### **Coverage Not Including All Files:**

```bash
# Make sure pytest.ini specifies correct source
# Check --cov= argument points to correct package
pytest --cov=SerialSentinel_GUI --cov-report=term-missing
```

### **MyPy Errors in Tests:**

```bash
# Tests are excluded from strict MyPy by default
# See mypy.ini configuration
```

---

## 📚 Resources

- [Pytest Documentation](https://docs.pytest.org/)
- [Coverage.py Guide](https://coverage.readthedocs.io/)
- [GEMINI .md §7 - Testing Requirements](../GEMINI.md#7-testing-requirements)
- [Python Testing Best Practices](https://realpython.com/pytest-python-testing/)

---

**Last Updated:** 2025-11-28  
**Maintained By:** Serial Sentinel Development Team
