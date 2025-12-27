#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
GUI component for Display controls.

This class encapsulates the UI elements related to view modes,
plotting toggle, and clearing output.
"""

import customtkinter as ctk
from typing import TYPE_CHECKING, Dict, Callable, Any

if TYPE_CHECKING:
    from ..app import (
        SerialSentinelApp,
    )  # To avoid circular import for type hinting if needed


class DisplayFrame(ctk.CTkFrame):
    """
    Manages the UI elements for display settings and actions.
    """

    def __init__(
        self,
        master,
        app_callbacks: Dict[str, Callable],
        ui_vars: Dict[str, ctk.Variable],
    ):
        """
        Initializes the DisplayFrame.

        Args:
            master: The parent widget (customtkinter frame).
            app_callbacks (Dict[str, Callable]): Callbacks to the main application, e.g.,
                                  {'change_view': app.change_view,
                                   'toggle_plotting': app.toggle_plotting,
                                   'clear_all': app.clear_all}
            ui_vars (Dict[str, ctk.Variable]): customtkinter variables from the app, e.g.,
                                   {'view_mode_var': app.view_mode,
                                    'plot_enabled_var': app.plot_enabled}
        """
        super().__init__(master, fg_color="transparent")

        self.app_callbacks = app_callbacks
        self.ui_vars = ui_vars

        self._create_widgets()

    def _create_widgets(self):
        """Creates and places the UI widgets for this frame."""
        self.label_title_display = ctk.CTkLabel(
            self, text="Display", font=ctk.CTkFont(weight="bold")
        )
        self.label_title_display.pack(anchor="w", pady=(5, 5))

        self.label_view = ctk.CTkLabel(self, text="View Mode:")
        self.label_view.pack(anchor="w", pady=(5, 0))

        self.radio_view_both = ctk.CTkRadioButton(
            self,
            text="Both",
            variable=self.ui_vars.get("view_mode_var"),
            value="Both",
            command=self.app_callbacks.get("change_view"),
        )
        self.radio_view_both.pack(anchor="w", padx=10)

        self.radio_view_text = ctk.CTkRadioButton(
            self,
            text="Text Only",
            variable=self.ui_vars.get("view_mode_var"),
            value="Text Only",
            command=self.app_callbacks.get("change_view"),
        )
        self.radio_view_text.pack(anchor="w", padx=10)

        self.radio_view_plot = ctk.CTkRadioButton(
            self,
            text="Plot Only",
            variable=self.ui_vars.get("view_mode_var"),
            value="Plot Only",
            command=self.app_callbacks.get("change_view"),
        )
        self.radio_view_plot.pack(anchor="w", padx=10, pady=(0, 5))

        self.checkbox_plot = ctk.CTkCheckBox(
            self,
            text="Enable Plotting",
            variable=self.ui_vars.get("plot_enabled_var"),
            command=self.app_callbacks.get("toggle_plotting"),
        )
        self.checkbox_plot.pack(anchor="w", pady=(5, 5))
        # The state of this checkbox is more complex and is handled in app.py's update_ui_state for now.
        # If DisplayFrame needs to manage this directly, update_widget_states would be used.

        self.button_clear = ctk.CTkButton(
            self,
            text="Clear Output & Plot",
            command=self.app_callbacks.get("clear_all"),
        )
        self.button_clear.pack(anchor="w", fill="x", pady=(5, 10))

    def update_widget_states(self, plot_checkbox_state: str):
        """
        Updates the state of specific widgets managed by this frame.
        Currently, only the plot_checkbox might need this if its state
        is determined by complex logic in the main app.

        Args:
            plot_checkbox_state (str): The state for the plot checkbox ('normal' or 'disabled').
        """
        if hasattr(self, "checkbox_plot"):  # Check if widget exists
            self.checkbox_plot.configure(state=plot_checkbox_state)


if __name__ == "__main__":
    # Example usage for testing DisplayFrame independently
    root = ctk.CTk()
    root.title("DisplayFrame Test")
    root.geometry("300x350")  # Adjusted size
    ctk.set_appearance_mode("System")

    # --- Mock App Callbacks and UI Variables ---
    def mock_change_view_action():
        print(f"Mock Change View called. Mode: {view_mode_var.get()}")

    def mock_toggle_plotting_action():
        print(f"Mock Toggle Plotting called. Enabled: {plot_enabled_var.get()}")
        # Simulate app's update_ui_state logic for the checkbox
        is_connected_mock = True  # Simulate connected state for testing
        current_view_mode_mock = view_mode_var.get()

        plot_checkbox_state_mock = "disabled"
        if is_connected_mock and current_view_mode_mock != "Text Only":
            plot_checkbox_state_mock = "normal"

        if (
            "display_frame" in locals() and display_frame
        ):  # Check if display_frame is defined
            display_frame.update_widget_states(plot_checkbox_state_mock)

    def mock_clear_all_action():
        print("Mock Clear All called")

    mock_app_callbacks = {
        "change_view": mock_change_view_action,
        "toggle_plotting": mock_toggle_plotting_action,
        "clear_all": mock_clear_all_action,
    }

    view_mode_var = ctk.StringVar(value="Both")
    plot_enabled_var = ctk.BooleanVar(value=False)
    mock_ui_vars = {
        "view_mode_var": view_mode_var,
        "plot_enabled_var": plot_enabled_var,
    }

    # --- Create and Pack the DisplayFrame ---
    # In the actual app, DisplayFrame's master would be app.display_frame (a CTkFrame)
    # For this test, we create a simple CTkFrame as the master.
    main_test_frame = ctk.CTkFrame(root)
    main_test_frame.pack(padx=10, pady=10, fill="both", expand=True)

    display_frame = DisplayFrame(
        master=main_test_frame,
        app_callbacks=mock_app_callbacks,
        ui_vars=mock_ui_vars,
    )
    # DisplayFrame now populates its master (main_test_frame) directly.
    # So, we don't pack display_frame itself, its widgets are packed into main_test_frame.

    # Initial state update for the checkbox (simulating app's logic)
    mock_toggle_plotting_action()  # Call once to set initial state based on defaults

    root.mainloop()
