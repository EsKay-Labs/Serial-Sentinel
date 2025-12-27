#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Utility functions for the SerialSentinel application.
"""
from __future__ import annotations

import tkinter.font as tkFont
import customtkinter as ctk
from typing import List, Tuple  # Kept for compatibility if needed, but using built-ins

# Assuming config.py is in the same package (serial_sentinel)
# and utils.py will be in the same directory as config.py
from .config import DESIRED_FONTS


def get_available_fonts() -> list[str]:
    """Return a list of desired fonts that are available on the system.

    Prioritizes fonts listed in `DESIRED_FONTS` from `config.py`.
    If none are found, attempts to add system default fixed and general fonts.
    As a last resort, adds "Courier New".

    Returns:
        List of available font family names.
    """
    system_fonts: list[str] = list(tkFont.families())
    available: list[str] = [font for font in DESIRED_FONTS if font in system_fonts]
    
    if not available:
        try:
            default_fixed: str = tkFont.nametofont("TkFixedFont").actual()["family"]
            if default_fixed not in available:
                available.append(default_fixed)
        except Exception:  # General exception for tkFont issues
            pass
        try:
            default_font: str = tkFont.nametofont("TkDefaultFont").actual()["family"]
            if default_font not in available:
                available.append(default_font)
        except Exception:  # General exception
            # Fallback if default system fonts can't be determined or DESIRED_FONTS is empty
            if not available:  # Ensure we always have at least one font
                available.append("Courier New")
                
    if not available:
        # Final fallback if all else fails (e.g. DESIRED_FONTS was empty and system lookups failed)
        available.append("TkFixedFont")  # A very basic Tkinter default
        
    print(f"Available fonts for selection (from utils): {available}")
    return available


def apply_appearance_mode_to_color(color_tuple: tuple[str, str]) -> str:
    """Select a color from a tuple based on the current customtkinter appearance mode.

    Args:
        color_tuple: A tuple containing (light_mode_color, dark_mode_color).

    Returns:
        The color string appropriate for the current appearance mode.
    """
    if ctk.get_appearance_mode() == "Dark":
        return color_tuple[1]
    return color_tuple[0]
