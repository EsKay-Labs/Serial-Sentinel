"""
Unit tests for the UIManager class.

Tests cover:
- Font management
- Theme/Palette application
- View mode switching
- UI state updates
- Text highlighting

Per GEMINI.md §7.3 (Testing Best Practices)
"""
import pytest
from unittest.mock import MagicMock, patch, call
import sys

# Mock modules BEFORE importing UIManager
sys.modules["customtkinter"] = MagicMock()
from serial_sentinel_gui.gui.ui_manager import UIManager

@pytest.fixture
def mock_app():
    """Mock the SerialSentinelApp instance."""
    app = MagicMock()
    
    # Mock UI Variables
    app.font_family = MagicMock()
    app.font_family.get.return_value = "Arial"
    app.font_size = MagicMock()
    app.font_size.get.return_value = 12
    app.font_bold = MagicMock()
    app.font_bold.get.return_value = False
    
    app.color_palette_name = MagicMock()
    app.color_palette_name.get.return_value = "Default"
    
    app.view_mode = MagicMock()
    app.view_mode.get.return_value = "Both"
    
    app.plot_enabled = MagicMock()
    app.plot_enabled.get.return_value = True
    
    # Mock Widgets
    app.textbox_receive = MagicMock()
    app.textbox_receive.get.return_value = "Sample text\nLabel: 123.45"
    app.textbox_receive.index.return_value = "1.0"
    app.textbox_receive.compare.return_value = False # Default no overlap
    
    app.frame_plot = MagicMock()
    app.frame_right = MagicMock()
    app.button_send = MagicMock()
    app.entry_send = MagicMock()
    
    app.available_fonts = ["Arial", "Courier"]
    app.is_connected = False
    app.copy_mode = False
    
    return app

@pytest.fixture
def ui_manager(mock_app):
    """Provide a UIManager instance."""
    return UIManager(mock_app)

def test_get_current_font(ui_manager, mock_app):
    """Test font configuration retrieval."""
    font = ui_manager.get_current_font()
    
    mock_app.font_family.get.assert_called()
    mock_app.font_size.get.assert_called()
    # CTkFont is mocked, so we verify the call to the mock module
    sys.modules["customtkinter"].CTkFont.assert_called_with(
        family="Arial", size=12, weight="normal"
    )

def test_change_font(ui_manager, mock_app):
    """Test changing the font."""
    ui_manager.change_font()
    
    mock_app.textbox_receive.configure.assert_called()

def test_change_view_both(ui_manager, mock_app):
    """Test switching to 'Both' view."""
    mock_app.view_mode.get.return_value = "Both"
    
    ui_manager.change_view()
    
    # Verify grid calls
    mock_app.textbox_receive.grid.assert_called()
    mock_app.frame_plot.grid.assert_called()
    mock_app.frame_right.grid_rowconfigure.assert_any_call(1, weight=1)
    mock_app.frame_right.grid_rowconfigure.assert_any_call(2, weight=1)

def test_change_view_text_only(ui_manager, mock_app):
    """Test switching to 'Text Only' view."""
    mock_app.view_mode.get.return_value = "Text Only"
    
    ui_manager.change_view()
    
    mock_app.textbox_receive.grid.assert_called()
    mock_app.frame_plot.grid_forget.assert_called() # Should be hidden (implied by not calling grid, but grid_forget is called first)
    mock_app.stop_plot_update_loop.assert_called()

def test_update_ui_state_disconnected(ui_manager, mock_app):
    """Test UI state update when disconnected."""
    mock_app.is_connected = False
    
    ui_manager.update_ui_state()
    
    mock_app.button_send.configure.assert_called_with(state="disabled")
    mock_app.entry_send.configure.assert_called_with(state="disabled")
    mock_app.stop_plot_update_loop.assert_called()

def test_update_ui_state_connected(ui_manager, mock_app):
    """Test UI state update when connected."""
    mock_app.is_connected = True
    
    ui_manager.update_ui_state()
    
    mock_app.button_send.configure.assert_called_with(state="normal")
    mock_app.entry_send.configure.assert_called_with(state="normal")

def test_apply_highlight_to_range(ui_manager, mock_app):
    """Test text highlighting logic."""
    text = "Label: 123.45"
    start = "1.0"
    end = "1.13"
    
    ui_manager.apply_highlight_to_range(text, start, end)
    
    # Verify tags applied
    # 'normal' tag
    mock_app.textbox_receive.tag_add.assert_any_call("normal", start, end)
    
    # 'label' tag for "Label:"
    # 'number' tag for "123.45"
    # We can't easily verify exact indices with mocks without complex side effects,
    # but we can verify tag_add was called with these tag names
    tag_calls = [args[0] for args, _ in mock_app.textbox_receive.tag_add.call_args_list]
    assert "normal" in tag_calls
    assert "label" in tag_calls
    assert "number" in tag_calls
