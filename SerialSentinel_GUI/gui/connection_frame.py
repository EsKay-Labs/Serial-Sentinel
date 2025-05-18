#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
GUI component for Serial Connection controls.

This class encapsulates the UI elements related to selecting a serial port,
baud rate, and managing the connection (connect/disconnect, refresh).
"""

import customtkinter as ctk


class ConnectionFrame(ctk.CTkFrame):
    """
    Manages the UI elements for serial connection settings and actions.
    """

    def __init__(
        self, master, app_callbacks: dict, ui_vars: dict, static_configs: dict
    ):
        """
        Initializes the ConnectionFrame.

        Args:
            master: The parent widget (customtkinter frame).
            app_callbacks (dict): Callbacks to the main application, e.g.,
                                  {'refresh_ports': app.refresh_ports_action,
                                   'toggle_connection': app.toggle_connection_action,
                                   'port_selected': app.on_port_selection_changed}
            ui_vars (dict): customtkinter variables from the app, e.g.,
                            {'selected_baud_rate_var': app.selected_baud_rate_var,
                             'available_ports_list': app.available_ports_for_optionmenu}
                             (Note: available_ports_list might be better managed internally or updated via a method)
            static_configs (dict): Static configuration data, e.g.,
                                   {'common_baud_rates': COMMON_BAUD_RATES_LIST}
        """
        super().__init__(master, fg_color="transparent")

        self.app_callbacks = app_callbacks
        self.ui_vars = ui_vars
        self.static_configs = static_configs

        self.grid_columnconfigure(0, weight=1)
        # self.grid_columnconfigure(1, weight=0) # For refresh button if side-by-side with port menu

        self._create_widgets()

    def _create_widgets(self):
        """Creates and places the UI widgets for this frame."""

        self.label_title_conn = ctk.CTkLabel(
            self, text="Connection", font=ctk.CTkFont(weight="bold")
        )
        self.label_title_conn.grid(
            row=0, column=0, columnspan=2, pady=(5, 5), sticky="w"
        )

        self.label_port = ctk.CTkLabel(self, text="Port:")
        self.label_port.grid(row=1, column=0, columnspan=2, pady=(5, 0), sticky="w")

        # Port OptionMenu and Refresh Button
        # The 'values' for optionmenu_port will be updated by a method in this class,
        # which is called by the app after refreshing ports.
        self.optionmenu_port = ctk.CTkOptionMenu(
            self,
            values=[""],  # Initial empty or placeholder
            command=self.app_callbacks.get("port_selected"),
        )
        self.optionmenu_port.grid(row=2, column=0, pady=(0, 5), sticky="ew")

        self.button_refresh = ctk.CTkButton(
            self,
            text="Refresh",
            width=60,
            command=self.app_callbacks.get("refresh_ports"),
        )
        self.button_refresh.grid(row=2, column=1, padx=(5, 0), pady=(0, 5), sticky="e")

        self.label_baud = ctk.CTkLabel(self, text="Baud Rate:")
        self.label_baud.grid(row=3, column=0, columnspan=2, pady=(5, 0), sticky="w")

        self.optionmenu_baud = ctk.CTkOptionMenu(
            self,
            variable=self.ui_vars.get("selected_baud_rate_var"),
            values=self.static_configs.get("common_baud_rates", ["115200"]),
        )
        self.optionmenu_baud.grid(
            row=4, column=0, columnspan=2, pady=(0, 10), sticky="ew"
        )

        self.button_connect = ctk.CTkButton(
            self,
            text="Connect",  # Initial text, will be updated by app
            command=self.app_callbacks.get("toggle_connection"),
        )
        self.button_connect.grid(
            row=5, column=0, columnspan=2, pady=(5, 10), sticky="ew"
        )

    def update_port_options(self, port_list: list):
        """Updates the values in the port OptionMenu."""
        self.optionmenu_port.configure(
            values=port_list if port_list else ["No ports found"]
        )
        if port_list and port_list[0] not in ["No ports found", "Error scanning"]:
            # Check if current selection is valid, if not, set to first available
            current_selection = self.optionmenu_port.get()
            if current_selection not in port_list:
                self.optionmenu_port.set(port_list[0])
        elif port_list:  # Handles "No ports found" or "Error scanning"
            self.optionmenu_port.set(port_list[0])
        else:  # Should ideally not happen if port_list is always a list
            self.optionmenu_port.set("---")

    def set_widget_states(self, is_connected: bool):
        """
        Enables or disables widgets based on connection status.

        Args:
            is_connected (bool): True if connected, False otherwise.
        """
        conn_state = "normal" if not is_connected else "disabled"

        self.button_connect.configure(text="Disconnect" if is_connected else "Connect")
        self.optionmenu_port.configure(state=conn_state)
        self.optionmenu_baud.configure(state=conn_state)
        self.button_refresh.configure(state=conn_state)


if __name__ == "__main__":
    # Example usage for testing ConnectionFrame independently
    root = ctk.CTk()
    root.geometry("300x400")
    ctk.set_appearance_mode("System")

    def mock_refresh():
        print("Mock Refresh Ports called")
        # Simulate finding ports
        ports = ["COM1", "COM2", "COM3/ttyUSB0"]
        connection_frame.update_port_options(ports)
        return ports

    def mock_toggle_connection():
        print("Mock Toggle Connection called")
        # Simulate toggling connection state for button text
        current_text = connection_frame.button_connect.cget("text")
        is_now_connected = True if current_text == "Connect" else False
        connection_frame.set_widget_states(is_now_connected)

    def mock_port_selected(choice):
        print(f"Mock Port Selected: {choice}")

    mock_app_callbacks = {
        "refresh_ports": mock_refresh,
        "toggle_connection": mock_toggle_connection,
        "port_selected": mock_port_selected,
    }

    baud_rate_var = ctk.StringVar(value="115200")
    mock_ui_vars = {"selected_baud_rate_var": baud_rate_var}

    mock_static_configs = {
        "common_baud_rates": ["9600", "19200", "57600", "115200", "230400"]
    }

    # Create a dummy frame in the root to act as app.conn_frame
    app_conn_frame_placeholder = ctk.CTkFrame(root)
    app_conn_frame_placeholder.pack(padx=10, pady=10, fill="x")

    connection_frame = ConnectionFrame(
        master=app_conn_frame_placeholder,  # Pass the placeholder
        app_callbacks=mock_app_callbacks,
        ui_vars=mock_ui_vars,
        static_configs=mock_static_configs,
    )
    connection_frame.pack(fill="x", expand=True)  # Pack the ConnectionFrame itself

    # Initial state
    connection_frame.set_widget_states(False)
    connection_frame.update_port_options(["No ports found"])

    root.mainloop()
