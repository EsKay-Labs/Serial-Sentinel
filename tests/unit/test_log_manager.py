"""
Unit tests for LogManager.
"""
import pytest
from unittest.mock import MagicMock, patch, mock_open
from pathlib import Path
from src.serial_sentinel_gui.core.log_manager import LogManager

@pytest.fixture
def log_path(tmp_path):
    return tmp_path / "test_logs" / "app.log"

def test_init_creates_directory(log_path):
    assert not log_path.parent.exists()
    LogManager(log_path)
    assert log_path.parent.exists()

def test_log_to_file(log_path):
    manager = LogManager(log_path)
    manager.log_to_file("Test message")
    
    with open(log_path, "r", encoding="utf-8") as f:
        content = f.read()
    assert content == "Test message\n"

def test_log_to_file_handles_newlines(log_path):
    manager = LogManager(log_path)
    manager.log_to_file("Line 1\n")
    manager.log_to_file("Line 2")
    
    with open(log_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    assert len(lines) == 2
    assert lines[0] == "Line 1\n"
    assert lines[1] == "Line 2\n"

def test_save_session_log(tmp_path):
    manager = LogManager(tmp_path / "dummy.log")
    target_file = tmp_path / "saved_session.txt"
    
    content = "Detailed session logs..."
    success = manager.save_session_log(content, str(target_file))
    
    assert success is True
    assert target_file.read_text(encoding="utf-8") == content

def test_save_session_log_error(tmp_path):
    manager = LogManager(tmp_path / "dummy.log")
    # Try to save to a directory which should fail
    target_file = tmp_path
    
    with pytest.raises(Exception):
        manager.save_session_log("content", str(target_file))
