#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Manages the plotting area for the SerialSentinel application.

This module handles the creation, updating, and styling of the
Matplotlib plot embedded in the customtkinter UI. It uses TypedDicts
to define the expected structure of configuration dictionaries.
"""
from __future__ import annotations

from typing import Callable, Optional, TypedDict, Any, Deque
from collections import deque, OrderedDict
import customtkinter as ctk

# No longer attempting to import get_value_from_theme
import matplotlib

matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.axes import Axes
import numpy as np


# --- Type Definitions ---

class AppThemeMethods(TypedDict, total=False):
    """Expected structure for app_theme_methods dictionary."""
    logger_callback: Callable[[str], None]
    # Other theme methods can be added here if used

class PlotDataRefs(TypedDict):
    """Expected structure for plot_data_refs dictionary."""
    plot_time: Deque[float]
    plot_data_series: OrderedDict[str, Deque[float]]

class PlotConfig(TypedDict, total=False):
    """Expected structure for plot_config dictionary."""
    plot_colors: list[str]
    debug_plotting: bool



class PlotManager:
    """Manages all aspects of the Matplotlib plot embedded in the UI.
    
    Attributes:
        master_frame: The parent frame for the plot
        app_theme_methods: Dictionary of theme helper methods
        plot_data_refs: References to shared data structures
        plot_colors: List of hex color codes for plotting
        fig: Matplotlib Figure instance
        ax: Matplotlib Axes instance
        canvas: FigureCanvasTkAgg instance
        toolbar: NavigationToolbar2Tk instance
    """

    def __init__(
        self,
        master_frame: ctk.CTkFrame,
        app_theme_methods: AppThemeMethods,
        plot_data_refs: PlotDataRefs,
        plot_config: PlotConfig,
    ) -> None:
        """Initialize the PlotManager.

        Args:
            master_frame: The customtkinter frame where the plot will be embedded.
            app_theme_methods: Dictionary containing app's theme helper methods.
            plot_data_refs: Dictionary containing references to the plot data deques.
            plot_config: Dictionary containing plot configuration.
        """
        self.master_frame: ctk.CTkFrame = master_frame
        self.app_theme_methods: AppThemeMethods = app_theme_methods
        self.plot_data_refs: PlotDataRefs = plot_data_refs
        
        self.plot_colors: list[str] = plot_config.get(
            "plot_colors", ["#1f77b4", "#ff7f0e", "#2ca02c"]
        )  # Default colors
        self._debug_plotting: bool = plot_config.get("debug_plotting", False)

        self._log: Callable[[str], None] = app_theme_methods.get(
            "logger_callback", lambda msg: print(f"PlotManager: {msg}")
        )

        # Matplotlib Figure and Canvas
        self.fig: Figure = Figure(figsize=(5, 3), dpi=100)
        self.ax: Axes = self.fig.add_subplot(111)

        self.canvas: FigureCanvasTkAgg = FigureCanvasTkAgg(self.fig, master=self.master_frame)
        self.canvas_widget: Any = self.canvas.get_tk_widget()
        self.canvas_widget.pack(side=ctk.TOP, fill=ctk.BOTH, expand=True)

        # Navigation Toolbar
        self.toolbar: NavigationToolbar2Tk = NavigationToolbar2Tk(
            self.canvas, self.master_frame, pack_toolbar=False
        )
        # Manually pack toolbar to control its appearance or order if needed
        # For now, let app.py handle packing if it was done there, or pack here.
        # self.toolbar.pack(side=ctk.BOTTOM, fill=ctk.X) # Example packing

        self._setup_initial_plot_style()
        self.update_plot_display()  # Initial draw

    # Removed _resolve_theme_color_value and _get_theme_color_direct
    # as we will use hardcoded fallbacks similar to the original script's effective behavior.

    def _setup_initial_plot_style(self) -> None:
        """Set up the initial plot styling (grid, labels)."""
        self.ax.grid(True, linestyle="--", alpha=0.7)
        self.ax.set_xlabel("Sample")
        self.ax.set_ylabel("Value")
        self.fig.tight_layout()

    def update_theme_colors(self) -> None:
        """Update plot colors using hardcoded defaults based on appearance mode.
        
        Replicates the effective behavior of the original script by checking
        customtkinter's appearance mode and applying appropriate colors.
        """
        if ctk.get_appearance_mode() == "Dark":
            plot_bg_color = "#2B2B2B"  # Standard dark background
            text_color = "#DCE4EE"  # Standard light text on dark background
        else:  # Light mode
            plot_bg_color = "#EBEBEB"  # Standard light background
            text_color = "#1F1F1F"  # Standard dark text on light background

        # self._log(f"PlotManager: Using plot_bg_color='{plot_bg_color}', text_color='{text_color}'")

        self.fig.patch.set_facecolor(plot_bg_color)
        self.ax.set_facecolor(plot_bg_color)

        self.ax.tick_params(axis="x", colors=text_color)
        self.ax.tick_params(axis="y", colors=text_color)
        self.ax.spines["bottom"].set_color(text_color)
        self.ax.spines["top"].set_color(text_color)
        self.ax.spines["left"].set_color(text_color)
        self.ax.spines["right"].set_color(text_color)
        self.ax.xaxis.label.set_color(text_color)
        self.ax.yaxis.label.set_color(text_color)
        self.ax.title.set_color(text_color)

        legend = self.ax.get_legend()
        if legend:
            legend.get_frame().set_facecolor(plot_bg_color)
            for txt in legend.get_texts():
                txt.set_color(text_color)

        self.canvas.draw_idle()

    def update_plot_display(self) -> None:
        """Update the Matplotlib plot with current data from referenced deques."""
        if self._debug_plotting:
            self._log("PlotManager: update_plot_display called.")

        self.ax.clear()  # Clear previous plot
        self._setup_initial_plot_style()  # Re-apply grid and labels

        plot_time = self.plot_data_refs["plot_time"]
        plot_data_series = self.plot_data_refs["plot_data_series"]

        if not plot_time or not plot_data_series:
            if self._debug_plotting:
                self._log("PlotManager: No data to plot.")
            # Draw an empty plot with a placeholder legend if desired
            # Example: self.ax.text(0.5, 0.5, "No data", ha="center", va="center")
            self.ax.legend(loc="upper right")  # Ensure legend area is styled
            self.update_theme_colors()  # Apply theme to empty plot
            self.fig.tight_layout()
            self.canvas.draw_idle()
            return

        max_visible_points = 500
        start_idx = max(0, len(plot_time) - max_visible_points)
        time_data_slice = list(plot_time)[start_idx:]

        for i, (series_name, series_data_deque) in enumerate(plot_data_series.items()):
            color_idx = i % len(self.plot_colors)
            color = self.plot_colors[color_idx]

            visible_data_slice = list(series_data_deque)[start_idx:]

            # Ensure data slices are of same length as time_data_slice for plotting
            # This might be an issue if series_data_deque was not updated in sync with plot_time
            # For now, assume they are synchronized by app.py's logic
            if len(visible_data_slice) == len(time_data_slice):
                self.ax.plot(
                    time_data_slice,
                    visible_data_slice,
                    color=color,
                    linestyle="-",
                    label=series_name,
                    linewidth=2,
                    marker=None,
                )
            else:
                self._log(
                    f"Warning: Data series '{series_name}' length mismatch. Time: {len(time_data_slice)}, Data: {len(visible_data_slice)}"
                )

        self.ax.legend(loc="upper right")
        self.ax.relim()
        self.ax.autoscale_view()

        self.update_theme_colors()  # Apply theme colors before drawing
        self.fig.tight_layout()
        self.canvas.draw_idle()

    def clear_plot_display_data(self) -> None:
        """Clear the plot display. Data itself is managed by app.py."""
        if self._debug_plotting:
            self._log("PlotManager: Clearing plot display.")
        self.ax.clear()
        self._setup_initial_plot_style()
        self.update_theme_colors()  # Re-apply theme to cleared plot
        self.fig.tight_layout()
        self.canvas.draw_idle()

    def get_toolbar(self) -> NavigationToolbar2Tk:
        """Return the Matplotlib navigation toolbar instance."""
        return self.toolbar

    def get_canvas_widget(self) -> Any:
        """Return the Tkinter canvas widget for the plot."""
        return self.canvas_widget


# Example of how app_theme_methods could be structured if passed from app.py:
# theme_helpers = {
#     '_apply_appearance_mode': self._apply_appearance_mode, # from app
#     'logger_callback': self.log_message # from app
# }
# plot_data = {
#     'plot_time': self.plot_time, # from app
#     'plot_data_series': self.plot_data_series # from app
# }
# plot_config_dict = {
#     'plot_colors': self.plot_colors, # from app (or config)
#     'debug_plotting': DEBUG_PLOTTING # from config
# }
