"""
Pytest Configuration and Shared Fixtures.

This file is automatically loaded by pytest and provides shared fixtures
and configuration for all tests in the SerialSentinel_MCP project.

Per GEMINI.md §7.2 - Test Structure
"""
from __future__ import annotations

import pytest
import sys
from pathlib import Path
from typing import Generator
from unittest.mock import MagicMock

# Load fixtures from other files
pytest_plugins = ["tests.fixtures.serial_fixtures"]

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent

# Add src to sys.path if not present
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))


@pytest.fixture(scope="session")
def project_root() -> Path:
    """Provide the project root directory.
    
    Returns:
        Path to the project root
    """
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def test_data_dir(project_root: Path) -> Path:
    """Provide the test data directory.
    
    Returns:
        Path to tests/data directory
    """
    data_dir = project_root / "tests" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


@pytest.fixture
def mock_logger() -> MagicMock:
    """Provide a mock logger for testing.
    
    Returns:
        Mock logger object
        
    Example:
        >>> def test_logging(mock_logger):
        ...     manager = SerialManager(logger_callback=mock_logger)
        ...     manager.log("Test message")
        ...     mock_logger.assert_called_once_with("Test message")
    """
    return MagicMock()


# Pytest hooks for custom behavior
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "unit: Fast, isolated unit tests"
    )
    config.addinivalue_line(
        "markers", "integration: Tests requiring multiple components"
    )
    config.addinivalue_line(
        "markers", "e2e: End-to-end workflow tests"
    )
    config.addinivalue_line(
        "markers", "slow: Tests that take significant time"
    )
    config.addinivalue_line(
        "markers", "gui: Tests requiring GUI components"
    )
    config.addinivalue_line(
        "markers", "serial: Tests requiring serial port mocking"
    )
