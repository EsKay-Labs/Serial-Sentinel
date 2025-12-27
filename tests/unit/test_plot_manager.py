"""
Unit tests for the PlotManager class.

Tests cover:
- Initialization and component creation
- Plot updating with data
- Theme color updates
- Plot clearing

Per GEMINI.md §7.3 (Testing Best Practices)
"""
import pytest
from unittest.mock import MagicMock, patch, call
from collections import deque, OrderedDict
import sys

# Mock modules BEFORE importing PlotManager to avoid GUI instantiation
sys.modules["customtkinter"] = MagicMock()
sys.modules["matplotlib"] = MagicMock()
sys.modules["matplotlib.figure"] = MagicMock()
sys.modules["matplotlib.backends.backend_tkagg"] = MagicMock()
sys.modules["matplotlib.axes"] = MagicMock()

from serial_sentinel_gui.core.plot_manager import PlotManager

@pytest.fixture
def mock_dependencies():
    """Mock external dependencies."""
    with patch("serial_sentinel_gui.core.plot_manager.ctk") as mock_ctk, \
         patch("serial_sentinel_gui.core.plot_manager.Figure") as mock_figure, \
         patch("serial_sentinel_gui.core.plot_manager.FigureCanvasTkAgg") as mock_canvas, \
         patch("serial_sentinel_gui.core.plot_manager.NavigationToolbar2Tk") as mock_toolbar:
        
        # Setup Figure mock
        mock_fig_instance = MagicMock()
        mock_ax_instance = MagicMock()
        mock_figure.return_value = mock_fig_instance
        mock_fig_instance.add_subplot.return_value = mock_ax_instance
        
        # Setup Canvas mock
        mock_canvas_instance = MagicMock()
        mock_canvas.return_value = mock_canvas_instance
        
        yield {
            "ctk": mock_ctk,
            "Figure": mock_figure,
            "FigureCanvasTkAgg": mock_canvas,
            "NavigationToolbar2Tk": mock_toolbar,
            "fig": mock_fig_instance,
            "ax": mock_ax_instance,
            "canvas": mock_canvas_instance
        }

@pytest.fixture
def plot_manager(mock_dependencies):
    """Provide a PlotManager instance."""
    master_frame = MagicMock()
    app_theme_methods = {"logger_callback": MagicMock()}
    plot_data_refs = {
        "plot_time": deque([1, 2, 3]),
        "plot_data_series": OrderedDict([("Series1", deque([10, 20, 30]))])
    }
    plot_config = {"plot_colors": ["#FF0000"], "debug_plotting": True}
    
    manager = PlotManager(master_frame, app_theme_methods, plot_data_refs, plot_config)
    return manager

def test_initialization(plot_manager, mock_dependencies):
    """Test PlotManager initialization."""
    assert plot_manager.fig == mock_dependencies["fig"]
    assert plot_manager.ax == mock_dependencies["ax"]
    assert plot_manager.canvas == mock_dependencies["canvas"]
    
    mock_dependencies["Figure"].assert_called_once()
    mock_dependencies["FigureCanvasTkAgg"].assert_called_once()
    mock_dependencies["NavigationToolbar2Tk"].assert_called_once()
    
    # Verify initial style setup
    mock_dependencies["ax"].grid.assert_called_with(True, linestyle="--", alpha=0.7)

def test_update_plot_display_with_data(plot_manager, mock_dependencies):
    """Test updating plot with valid data."""
    plot_manager.update_plot_display()
    
    # Should clear previous plot
    mock_dependencies["ax"].clear.assert_called()
    
    # Should plot data
    mock_dependencies["ax"].plot.assert_called()
    
    # Should draw canvas
    mock_dependencies["canvas"].draw_idle.assert_called()

def test_update_plot_display_no_data(plot_manager, mock_dependencies):
    """Test updating plot with no data."""
    # Reset mock because __init__ calls update_plot_display
    mock_dependencies["ax"].plot.reset_mock()
    
    plot_manager.plot_data_refs["plot_time"] = deque()
    plot_manager.plot_data_refs["plot_data_series"] = OrderedDict()
    
    plot_manager.update_plot_display()
    
    # Should NOT plot data
    mock_dependencies["ax"].plot.assert_not_called()
    
    # Should still draw canvas (empty plot)
    mock_dependencies["canvas"].draw_idle.assert_called()

def test_update_theme_colors_dark(plot_manager, mock_dependencies):
    """Test theme update for Dark mode."""
    mock_dependencies["ctk"].get_appearance_mode.return_value = "Dark"
    
    plot_manager.update_theme_colors()
    
    # Verify dark mode colors
    mock_dependencies["fig"].patch.set_facecolor.assert_called_with("#2B2B2B")
    mock_dependencies["ax"].set_facecolor.assert_called_with("#2B2B2B")
    mock_dependencies["ax"].tick_params.assert_called()

def test_update_theme_colors_light(plot_manager, mock_dependencies):
    """Test theme update for Light mode."""
    mock_dependencies["ctk"].get_appearance_mode.return_value = "Light"
    
    plot_manager.update_theme_colors()
    
    # Verify light mode colors
    mock_dependencies["fig"].patch.set_facecolor.assert_called_with("#EBEBEB")
    mock_dependencies["ax"].set_facecolor.assert_called_with("#EBEBEB")

def test_clear_plot_display_data(plot_manager, mock_dependencies):
    """Test clearing the plot display."""
    plot_manager.clear_plot_display_data()
    
    mock_dependencies["ax"].clear.assert_called()
    mock_dependencies["canvas"].draw_idle.assert_called()


def test_get_toolbar(plot_manager, mock_dependencies):
    """Test getting the toolbar instance."""
    toolbar = plot_manager.get_toolbar()
    assert toolbar is not None


def test_get_canvas_widget(plot_manager, mock_dependencies):
    """Test getting the canvas widget."""
    canvas = plot_manager.get_canvas_widget()
    # Verify it calls the underlying tk canvas
    mock_dependencies["canvas"].get_tk_widget.assert_called()


def test_update_plot_display_multiple_series(plot_manager, mock_dependencies):
    """Test updating plot with multiple data series."""
    plot_manager.plot_data_refs["plot_data_series"] = OrderedDict([
        ("Series1", deque([10, 20, 30])),
        ("Series2", deque([5, 15, 25])),
    ])
    
    mock_dependencies["ax"].plot.reset_mock()
    plot_manager.update_plot_display()
    
    # Should plot each series
    assert mock_dependencies["ax"].plot.call_count >= 2

