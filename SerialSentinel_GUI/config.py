#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Configuration constants for the SerialSentinel application.
"""
from __future__ import annotations
from typing import Dict, List, Tuple, TypeAlias

# --- Type Definitions ---
ColorPair: TypeAlias = Tuple[str, str]  # (Light Mode Color, Dark Mode Color)
Palette: TypeAlias = Dict[str, ColorPair]

# --- Performance & Debugging Constants ---
MAX_DATA_POINTS: int = 1000
PLOT_UPDATE_INTERVAL_MS: int = 250
TEXT_UPDATE_BATCH_SIZE: int = 10
DEBUG_HIGHLIGHTING: bool = False
DEBUG_PLOTTING: bool = False

# --- Font Options ---
DESIRED_FONTS: List[str] = [
    "Consolas",
    "Courier New",
    "Fira Code",
    "Source Code Pro",
    "DejaVu Sans Mono",
    "Lucida Console",
    "Segoe UI",
    "Calibri",
    "Arial",
    "Verdana",
    "Tahoma",
]
DEFAULT_FONT_SIZE: int = 13

# --- Baud Rate Options ---
COMMON_BAUD_RATES: List[str] = [
    "9600",
    "19200",
    "38400",
    "57600",
    "115200",
    "230400",
    "460800",
    "921600",
]
DEFAULT_BAUD_RATE: str = "115200"

# --- Color Palettes ---
COLOR_PALETTES: Dict[str, Palette] = {
    "Default (Auto)": {
        "normal": ("#1F1F1F", "#DCE4EE"),
        "label": ("#555555", "#AAAAAA"),
        "number": ("#007ACC", "#3498DB"),
        "keyword_error": ("#D10000", "#E74C3C"),
        "keyword_warning": ("#E69100", "#F39C12"),
        "keyword_info": ("#008000", "#2ECC71"),
        "timestamp": ("#555555", "#AAAAAA"),
    },
    "Monokai": {
        "normal": (
            "#F8F8F2",
            "#F8F8F2",
        ),
        "label": ("#75715E", "#75715E"),
        "number": ("#AE81FF", "#AE81FF"),
        "keyword_error": ("#F92672", "#F92672"),
        "keyword_warning": ("#E6DB74", "#E6DB74"),
        "keyword_info": ("#A6E22E", "#A6E22E"),
        "timestamp": ("#75715E", "#75715E"),
    },
    "Ocean": {
        "normal": ("#333333", "#CDD3DE"),
        "label": ("#666666", "#8F9AAE"),
        "number": ("#0077CC", "#68A0F0"),
        "keyword_error": ("#CC3333", "#F07178"),
        "keyword_warning": ("#CC7700", "#F0A45D"),
        "keyword_info": ("#008855", "#78CCAA"),
        "timestamp": ("#666666", "#8F9AAE"),
    },
    "Forest": {
        "normal": ("#3A3F34", "#D9E0C2"),
        "label": ("#6A7064", "#8A907E"),
        "number": ("#6A9F54", "#8FBC8F"),
        "keyword_error": ("#B85A5A", "#D98989"),
        "keyword_warning": ("#B8865A", "#D9AA89"),
        "keyword_info": ("#8FBC8F", "#A9D1A9"),
        "timestamp": ("#6A7064", "#8A907E"),
    },
    "High Contrast": {
        "normal": ("#000000", "#FFFFFF"),
        "label": ("#555555", "#BBBBBB"),
        "number": ("#0000FF", "#FFFF00"),
        "keyword_error": ("#FF0000", "#FF0000"),
        "keyword_warning": ("#FF8C00", "#FFA500"),
        "keyword_info": ("#008000", "#00FF00"),
        "timestamp": ("#555555", "#BBBBBB"),
    },
    "Plain Text": {
        "normal": ("#1F1F1F", "#DCE4EE"),
        "label": ("#1F1F1F", "#DCE4EE"),
        "number": ("#1F1F1F", "#DCE4EE"),
        "keyword_error": ("#1F1F1F", "#DCE4EE"),
        "keyword_warning": ("#1F1F1F", "#DCE4EE"),
        "keyword_info": ("#1F1F1F", "#DCE4EE"),
        "timestamp": ("#1F1F1F", "#DCE4EE"),
    },
}
DEFAULT_PALETTE: str = "Default (Auto)"
ALL_HIGHLIGHT_TAGS: List[str] = [
    "normal",
    "label",
    "number",
    "keyword_error",
    "keyword_warning",
    "keyword_info",
    "timestamp",
]
