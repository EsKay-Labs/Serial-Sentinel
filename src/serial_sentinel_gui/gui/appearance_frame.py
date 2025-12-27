#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
GUI component for Appearance controls.

This class encapsulates the UI elements related to font selection
and color palette changes.
"""

import customtkinter as ctk
from typing import TYPE_CHECKING, Dict, Callable, Any, List

if TYPE_CHECKING:
    # To avoid circular import for type hinting if needed
    # from ..app import SerialSentinelApp
    # from ..core.config import DEFAULT_FONT_SIZETTES # If type hinting for palette keys
    pass


class AppearanceFrame(ctk.CTkFrame):
    """
    Manages the UI elements for appearance settings (font, color palette).
    """

    def __init__(
        self,
        master,
        app_callbacks: Dict[str, Callable],
        ui_vars: Dict[str, ctk.Variable],
        static_configs: Dict[str, Any],
    ):
        """
        Initializes the AppearanceFrame.

        Args:
            master: The parent widget (customtkinter frame).
            app_callbacks (Dict[str, Callable]): Callbacks to the main application, e.g.,
                                  {'change_font': app.change_font,
                                   'apply_palette': app.apply_palette}
            ui_vars (Dict[str, ctk.Variable]): customtkinter variables from the app, e.g.,
                                   {'font_family_var': app.font_family,
                                    'font_size_var': app.font_size,
                                    'font_bold_var': app.font_bold,
                                    'color_palette_var': app.color_palette_name}
            static_configs (Dict[str, Any]): Static configuration data, e.g.,
                                   {'available_fonts': app.available_fonts,
                                    'color_palettes_keys': list(COLOR_PALETTES.keys())}
        """
        super().__init__(master, fg_color="transparent")

        self.app_callbacks = app_callbacks
        self.ui_vars = ui_vars
        self.static_configs = static_configs

        self.grid_columnconfigure(
            0, weight=1
        )  # Configure column for internal grid layout
        self._create_widgets()

    def _create_widgets(self):
        """Creates and places the UI widgets for this frame."""
        self.label_title_appearance = ctk.CTkLabel(
            self, text="Appearance", font=ctk.CTkFont(weight="bold")
        )
        self.label_title_appearance.grid(
            row=0, column=0, columnspan=2, pady=(5, 5), sticky="w"
        )

        self.label_font = ctk.CTkLabel(self, text="Output Font:")
        self.label_font.grid(row=1, column=0, columnspan=2, pady=(5, 0), sticky="w")

        self.optionmenu_font_family = ctk.CTkOptionMenu(
            self,
            variable=self.ui_vars.get("font_family_var"),
            values=self.static_configs.get("available_fonts", ["Arial"]),
            command=self.app_callbacks.get("change_font"),
        )
        self.optionmenu_font_family.grid(
            row=2, column=0, columnspan=2, pady=(0, 5), sticky="ew"
        )

        self.frame_font_style = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_font_style.grid(
            row=3, column=0, columnspan=2, pady=(0, 10), sticky="ew"
        )

        self.entry_font_size = ctk.CTkEntry(
            self.frame_font_style,
            textvariable=self.ui_vars.get("font_size_var"),
            width=50,
        )
        self.entry_font_size.pack(side=ctk.LEFT, padx=(0, 10))
        # Bind <Return> to the callback if the callback can handle an event argument or *args
        change_font_callback = self.app_callbacks.get("change_font")
        if change_font_callback:
            self.entry_font_size.bind("<Return>", lambda event: change_font_callback())

        self.checkbox_font_bold = ctk.CTkCheckBox(
            self.frame_font_style,
            text="Bold",
            variable=self.ui_vars.get("font_bold_var"),
            command=self.app_callbacks.get("change_font"),
            width=60,
        )
        self.checkbox_font_bold.pack(side=ctk.LEFT)

        self.label_palette = ctk.CTkLabel(self, text="Color Palette:")
        self.label_palette.grid(row=4, column=0, columnspan=2, pady=(5, 0), sticky="w")

        self.optionmenu_palette = ctk.CTkOptionMenu(
            self,
            variable=self.ui_vars.get("color_palette_var"),
            values=self.static_configs.get("color_palettes_keys", ["Default (Auto)"]),
            command=self.app_callbacks.get("apply_palette"),
        )
        self.optionmenu_palette.grid(
            row=5, column=0, columnspan=2, pady=(0, 10), sticky="ew"
        )


if __name__ == "__main__":
    # Example usage for testing AppearanceFrame independently
    root = ctk.CTk()
    root.title("AppearanceFrame Test")
    root.geometry("300x400")
    ctk.set_appearance_mode("System")

    # Mock data similar to what app.py would provide
    mock_available_fonts = ["Arial", "Consolas", "Courier New", "Times New Roman"]
    mock_color_palettes = {"Default (Auto)": {}, "Dark Amber": {}, "Light Blue": {}}

    def mock_change_font_action(*args):
        print(
            f"Mock Change Font called. Family: {font_family_var.get()}, "
            f"Size: {font_size_var.get()}, Bold: {font_bold_var.get()}"
        )

    def mock_apply_palette_action(*args):
        print(f"Mock Apply Palette called. Palette: {color_palette_var.get()}")

    mock_app_callbacks_appearance = {
        "change_font": mock_change_font_action,
        "apply_palette": mock_apply_palette_action,
    }

    font_family_var = ctk.StringVar(value=mock_available_fonts[0])
    font_size_var = ctk.IntVar(value=12)
    font_bold_var = ctk.BooleanVar(value=False)
    color_palette_var = ctk.StringVar(value=list(mock_color_palettes.keys())[0])

    mock_ui_vars_appearance = {
        "font_family_var": font_family_var,
        "font_size_var": font_size_var,
        "font_bold_var": font_bold_var,
        "color_palette_var": color_palette_var,
    }

    mock_static_configs_appearance = {
        "available_fonts": mock_available_fonts,
        "color_palettes_keys": list(mock_color_palettes.keys()),
    }

    # Create a dummy frame in the root to act as app.appearance_frame (container)
    app_appearance_frame_placeholder = ctk.CTkFrame(root, fg_color="gray70")
    app_appearance_frame_placeholder.pack(padx=10, pady=10, fill="x", expand=True)
    title = ctk.CTkLabel(
        app_appearance_frame_placeholder,
        text="Placeholder for AppearanceFrame's Master",
    )
    title.pack()

    appearance_frame_instance = AppearanceFrame(
        master=app_appearance_frame_placeholder,
        app_callbacks=mock_app_callbacks_appearance,
        ui_vars=mock_ui_vars_appearance,
        static_configs=mock_static_configs_appearance,
    )
    # Make the frame itself visible for testing instantiation
    appearance_frame_instance.configure(fg_color="gray85")
    appearance_frame_instance.pack(padx=5, pady=5, fill="x", expand=True)
    label_in_appearance_frame = ctk.CTkLabel(
        appearance_frame_instance, text="AppearanceFrame Instance (empty)"
    )
    label_in_appearance_frame.pack(padx=10, pady=10)

    root.mainloop()
