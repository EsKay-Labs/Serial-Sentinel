"""
UI Manager for Serial Sentinel.

Handles:
- Font management
- Theme/Palette application
- Text highlighting
- View mode switching
- UI state updates

Refactored from app.py to improve cohesion and maintainability.
"""
from __future__ import annotations
from typing import TYPE_CHECKING, Any, Dict, List, Tuple, Optional
import re
import customtkinter as ctk

from ..core.config import (
    COLOR_PALETTES,
    DEFAULT_PALETTE,
    ALL_HIGHLIGHT_TAGS,
    DEBUG_HIGHLIGHTING,
    DEBUG_PLOTTING,
    DEFAULT_FONT_SIZE,
)
from ..core.utils import get_available_fonts, apply_appearance_mode_to_color

if TYPE_CHECKING:
    from ..app import SerialSentinelApp


class UIManager:
    """Manages UI-related logic for the SerialSentinelApp."""

    def __init__(self, app: SerialSentinelApp) -> None:
        """Initialize the UIManager.

        Args:
            app: Reference to the main application instance.
        """
        self.app = app
        self.current_colors: Dict[str, str] = {}

    def get_current_font(self) -> ctk.CTkFont:
        """Get the current font configuration as a CTkFont object."""
        family: str = self.app.font_family.get()
        size: int = self.app.font_size.get()
        weight: str = "bold" if self.app.font_bold.get() else "normal"

        if size < 6:
            size = 6  # Ensure minimum font size
        if family not in self.app.available_fonts:
            family = (
                self.app.available_fonts[0]
                if self.app.available_fonts
                else "TkFixedFont"
            )
            self.app.font_family.set(family)  # Update UI var if fallback is used
        return ctk.CTkFont(family=family, size=size, weight=weight)

    def get_color_from_palette(self, key: str) -> str:
        """Get the appropriate color from the current palette based on light/dark mode."""
        palette: Dict[str, Any] = COLOR_PALETTES.get(
            self.app.color_palette_name.get(), COLOR_PALETTES[DEFAULT_PALETTE]
        )
        color_value: Any = palette.get(
            key, ("#000000", "#FFFFFF")
        )  # Default to black/white

        if isinstance(color_value, (list, tuple)) and len(color_value) == 2:
            # It's a (light_mode_color, dark_mode_color) tuple
            try:
                # Ensure elements are strings before passing to _apply_appearance_mode
                light_color = str(color_value[0])
                dark_color = str(color_value[1])
                resolved_color: str = apply_appearance_mode_to_color(
                    (light_color, dark_color)
                )

                if resolved_color.startswith("#"):
                    return resolved_color
                else:
                    print(
                        f"Warning: Resolved color '{resolved_color}' for key '{key}' is not hex. Using fallback."
                    )
                    # Fallback to one of the tuple colors based on current mode
                    return (
                        dark_color
                        if ctk.get_appearance_mode() == "Dark"
                        else light_color
                    )
            except Exception as e:
                print(
                    f"Error applying appearance mode for key '{key}': {e}. Using fallback."
                )
                # Fallback to one of the tuple colors based on current mode
                return (
                    str(color_value[1])
                    if ctk.get_appearance_mode() == "Dark"
                    else str(color_value[0])
                )
        elif isinstance(color_value, str):
            # It's a single color string, assume it's valid for both modes or mode-independent
            return color_value
        else:
            print(
                f"Warning: Invalid color definition for key '{key}' in palette '{self.app.color_palette_name.get()}'. Using default."
            )
            # Default CTk colors as a last resort
            return "#DCE4EE" if ctk.get_appearance_mode() == "Dark" else "#1F1F1F"

    def update_text_colors(self) -> None:
        """Update text tag colors in the receiving textbox based on the selected palette."""
        self.current_colors = {
            "normal": self.get_color_from_palette("normal"),
            "label": self.get_color_from_palette("label"),
            "number": self.get_color_from_palette("number"),
            "keyword_error": self.get_color_from_palette("keyword_error"),
            "keyword_warning": self.get_color_from_palette("keyword_warning"),
            "keyword_info": self.get_color_from_palette("keyword_info"),
            "timestamp": self.get_color_from_palette("timestamp"),
        }
        # Update tag configurations in the textbox
        if DEBUG_HIGHLIGHTING:
            print(f"Configuring tags with colors: {self.current_colors}")
        for tag_name, color in self.current_colors.items():
            try:
                self.app.textbox_receive.tag_config(tag_name, foreground=color)
            except Exception as e:
                print(f"Error configuring tag '{tag_name}' with color '{color}': {e}")

    def update_ui_state(self) -> None:
        """Enable/disable UI elements based on the current connection status."""
        is_conn: bool = self.app.is_connected
        # conn_state is managed by ConnectionFrame
        disconn_state: str = "normal" if is_conn else "disabled"

        # Delegate connection widget state updates to ConnectionFrame
        if hasattr(self.app, "connection_ui"):
            self.app.connection_ui.set_widget_states(is_connected=is_conn)

        # App-level widgets that are still managed here
        self.app.button_send.configure(state=disconn_state)
        self.app.entry_send.configure(state=disconn_state)

        # Enable plot checkbox only if connected and view mode allows plot
        plot_checkbox_state = (
            disconn_state if self.app.view_mode.get() != "Text Only" else "disabled"
        )
        if hasattr(self.app, "display_ui") and hasattr(
            self.app.display_ui, "update_widget_states"
        ):
            self.app.display_ui.update_widget_states(
                plot_checkbox_state=plot_checkbox_state
            )

        # Stop plotting if disconnected
        if not is_conn and not self.app.copy_mode:
            self.app.stop_plot_update_loop()

    def change_view(self, *args: Any) -> None:
        """Show/hide text and plot areas based on the radio button selection."""
        mode: str = self.app.view_mode.get()
        if DEBUG_PLOTTING:
            print(f"Changing view to: {mode}")

        # First hide text and plot areas
        self.app.textbox_receive.grid_forget()
        self.app.frame_plot.grid_forget()

        # The text control buttons always remain visible at the top

        if mode == "Both":
            # Configure rows for split view
            self.app.frame_right.grid_rowconfigure(1, weight=1)  # Text area
            self.app.frame_right.grid_rowconfigure(2, weight=1)  # Plot area
            # Place both widgets
            self.app.textbox_receive.grid(
                row=1, column=0, padx=0, pady=(0, 5), sticky="nsew"
            )
            self.app.frame_plot.grid(row=2, column=0, padx=0, pady=(0, 0), sticky="nsew")
        elif mode == "Text Only":
            # Configure rows for text only (maximize text area)
            self.app.frame_right.grid_rowconfigure(1, weight=1)  # Text area gets all weight
            self.app.frame_right.grid_rowconfigure(2, weight=0)  # Plot area gets no weight
            # Place only text widget
            self.app.textbox_receive.grid(
                row=1, column=0, rowspan=2, padx=0, pady=(0, 0), sticky="nsew"
            )
            # Ensure plotting is stopped if switching to text only
            self.app.stop_plot_update_loop()
        elif mode == "Plot Only":
            # Configure rows for plot only (maximize plot area)
            self.app.frame_right.grid_rowconfigure(1, weight=0)  # Text area gets no weight
            self.app.frame_right.grid_rowconfigure(2, weight=1)  # Plot area gets all weight
            # Place only plot widget
            self.app.frame_plot.grid(
                row=1, column=0, rowspan=2, padx=0, pady=(0, 0), sticky="nsew"
            )

        self.update_ui_state()

    def change_font(self, *args: Any) -> None:
        """Update the font of the text output area."""
        try:
            new_size: int = self.app.font_size.get()
            if new_size < 6:
                new_size = 6
                self.app.font_size.set(new_size)
            new_font: ctk.CTkFont = self.get_current_font()
            self.app.textbox_receive.configure(font=new_font)
            print(
                f"Font changed to: {self.app.font_family.get()}, Size: {new_size}, Bold: {self.app.font_bold.get()}"
            )
        except ValueError:  # Catches if font_size.get() fails or similar
            print("Invalid font size entered.")
            self.app.font_size.set(DEFAULT_FONT_SIZE)  # Reset to default
            self.change_font()  # Retry with default
        except Exception as e:
            print(f"Error changing font: {e}")

    def apply_palette(self, *args: Any, initial_setup: bool = False) -> None:
        """Apply the selected color palette and re-highlight existing text."""
        print(f"Applying color palette: {self.app.color_palette_name.get()}")
        self.update_text_colors()
        if not initial_setup:
            self.reapply_highlighting()

    def reapply_highlighting(self) -> None:
        """Re-apply highlighting tags to all existing text."""
        if DEBUG_HIGHLIGHTING:
            print("Re-applying highlighting to existing text...")
        self.app.textbox_receive.configure(state="normal")
        # Get all text content
        all_text: str = self.app.textbox_receive.get("1.0", "end-1c")
        # Remove all existing highlight tags first
        for tag in ALL_HIGHLIGHT_TAGS:  # From config.py
            self.app.textbox_receive.tag_remove(tag, "1.0", "end")

        # Re-apply highlighting line by line
        start_index: str = "1.0"
        for line in all_text.splitlines(keepends=True):
            line_start_index = start_index
            line_end_index = f"{start_index}+{len(line)}c"
            # Apply highlighting logic to this specific line range
            self._apply_highlight_to_range(
                line.strip(), line_start_index, line_end_index
            )
            start_index = line_end_index

        self.app.textbox_receive.configure(state="disabled")
        if DEBUG_HIGHLIGHTING:
            print("Re-highlighting complete.")

    def apply_highlight_to_range(
        self, text_chunk_content: str, start_index: str, end_index: str
    ) -> None:
        """Internal helper to apply highlighting logic to a given text range."""
        if not text_chunk_content:
            return

        # Ensure current_colors is populated
        if not self.current_colors:
            self.update_text_colors()

        # Apply default tag first to the entire range
        actual_default_tag: str = "normal"
        self.app.textbox_receive.tag_add(actual_default_tag, start_index, end_index)
        if DEBUG_HIGHLIGHTING:
            print(
                f"Applied '{actual_default_tag}' from {start_index} to {end_index} for chunk: '{text_chunk_content}'"
            )

        # Apply specific tags
        patterns_tags: List[Tuple[str, str]] = [
            (
                r"\b([A-Za-z][A-Za-z0-9_]*)\s*:",
                "label",
            ),  # Any value label, more generic to match any data series name
            (r"\b-?\d+(\.\d+)?\b", "number"),
            (r"\b(error|fail)\b", "keyword_error"),
            (r"\b(warning|warn)\b", "keyword_warning"),
            (r"\b(info|debug|connected|disconnected)\b", "keyword_info"),
        ]

        # Store ranges that have been tagged to avoid double-tagging
        tagged_ranges = []

        for pattern, tag_name in patterns_tags:
            # Use re.finditer on the stripped content to find matches and their relative positions
            for match in re.finditer(
                pattern,
                text_chunk_content,
                re.IGNORECASE if tag_name.startswith("keyword") else 0,
            ):
                match_start_offset = match.start()
                match_end_offset = match.end()

                # Calculate absolute indices in the textbox
                absolute_match_start = f"{start_index}+{match_start_offset}c"
                absolute_match_end = f"{start_index}+{match_end_offset}c"

                # Check for overlaps
                is_overlapped = False
                if tag_name == "number":
                    for t_start, t_end, t_tag in tagged_ranges:
                        if self.app.textbox_receive.compare(
                            absolute_match_start, ">=", t_start
                        ) and self.app.textbox_receive.compare(
                            absolute_match_start, "<", t_end
                        ):
                            is_overlapped = True
                            if DEBUG_HIGHLIGHTING:
                                print(
                                    f"  Skipping number '{match.group(0)}' as it overlaps with tag '{t_tag}'"
                                )
                            break
                if is_overlapped:
                    continue

                # Apply the specific tag
                if DEBUG_HIGHLIGHTING:
                    print(
                        f"  Applying tag '{tag_name}' from {absolute_match_start} to {absolute_match_end} for match '{match.group(0)}'"
                    )
                # Remove default tag ONLY for the specific range being tagged
                self.app.textbox_receive.tag_remove(
                    actual_default_tag, absolute_match_start, absolute_match_end
                )
                self.app.textbox_receive.tag_add(
                    tag_name, absolute_match_start, absolute_match_end
                )
                # Record the tagged range
                tagged_ranges.append(
                    (absolute_match_start, absolute_match_end, tag_name)
                )
