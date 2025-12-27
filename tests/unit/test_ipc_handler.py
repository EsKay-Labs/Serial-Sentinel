"""
Unit tests for the IPCHandler class.

Tests cover:
- Initialization
- Polling start/stop logic
- Dump trigger handling (file detection, reading, writing, cleanup)
- Error handling during dump

Per GEMINI.md §7.3 (Testing Best Practices)
"""
import pytest
from unittest.mock import MagicMock, patch, mock_open, call
from pathlib import Path
from serial_sentinel_gui.core.ipc_handler import IPCHandler, MCP_SIGNAL_FILE, MCP_PATH_FILE, MCP_GUI_LOG_DIR

@pytest.fixture
def mock_app():
    """Provide a mock application instance conforming to AppProtocol."""
    app = MagicMock()
    app.copy_mode = False
    app.textbox_receive = MagicMock()
    app.textbox_receive.get.return_value = "Mock Serial Data"
    return app

@pytest.fixture
def ipc_handler(mock_app):
    """Provide an IPCHandler instance."""
    return IPCHandler(mock_app)

def test_initialization(ipc_handler, mock_app):
    """Test initial state of IPCHandler."""
    assert ipc_handler.app == mock_app
    assert ipc_handler._mcp_trigger_job is None

def test_start_mcp_trigger_polling(ipc_handler, mock_app):
    """Test starting the polling job."""
    mock_app.after.return_value = "job_id_123"
    
    ipc_handler.start_mcp_trigger_polling()
    
    assert ipc_handler._mcp_trigger_job == "job_id_123"
    mock_app.after.assert_called_once()

def test_start_mcp_trigger_polling_already_running(ipc_handler, mock_app):
    """Test starting polling when already running."""
    ipc_handler._mcp_trigger_job = "existing_job"
    
    ipc_handler.start_mcp_trigger_polling()
    
    # Should not call after again
    mock_app.after.assert_not_called()

def test_stop_mcp_trigger_polling(ipc_handler, mock_app):
    """Test stopping the polling job."""
    ipc_handler._mcp_trigger_job = "job_id_123"
    
    ipc_handler.stop_mcp_trigger_polling()
    
    assert ipc_handler._mcp_trigger_job is None
    mock_app.after_cancel.assert_called_once_with("job_id_123")

def test_check_for_mcp_dump_trigger_no_signal(ipc_handler, mock_app):
    """Test polling when signal file does not exist."""
    with patch("pathlib.Path.exists", return_value=False):
        ipc_handler.check_for_mcp_dump_trigger()
        
        # Should reschedule
        mock_app.after.assert_called_once()
        # Should not log dump
        mock_app.log_message.assert_not_called()

@patch("pathlib.Path.exists", return_value=True)
@patch("pathlib.Path.unlink")
@patch("pathlib.Path.mkdir")
@patch("builtins.open", new_callable=mock_open)
def test_check_for_mcp_dump_trigger_success(mock_file_open, mock_mkdir, mock_unlink, mock_exists, ipc_handler, mock_app):
    """Test successful dump trigger processing."""
    # Setup
    mock_app.copy_mode = False # Textbox disabled
    
    # Execute
    ipc_handler.check_for_mcp_dump_trigger()
    
    # Verify
    # 1. Textbox state handling
    # Should enable (normal), read, then disable
    assert mock_app.textbox_receive.configure.call_count == 2
    mock_app.textbox_receive.configure.assert_has_calls([
        call(state="normal"),
        call(state="disabled")
    ])
    mock_app.textbox_receive.get.assert_called_once_with("1.0", "end-1c")
    
    # 2. File operations
    mock_mkdir.assert_called_once() # Log dir creation
    assert mock_file_open.call_count == 2 # Log file and Path file
    mock_unlink.assert_called_once() # Signal file deletion
    
    # 3. Logging
    mock_app.log_message.assert_called()
    
    # 4. Rescheduling
    mock_app.after.assert_called_once()

@patch("pathlib.Path.exists", return_value=True)
def test_check_for_mcp_dump_trigger_error(mock_exists, ipc_handler, mock_app):
    """Test error handling during dump processing."""
    # Simulate error during textbox access
    mock_app.textbox_receive.get.side_effect = Exception("GUI Error")
    
    ipc_handler.check_for_mcp_dump_trigger()
    
    # Verify error logging
    mock_app.log_message.assert_called_with(
        "[MCP DUMP ERROR] Failed to process dump signal: GUI Error\n"
    )
    
    # Should still reschedule
    mock_app.after.assert_called_once()
