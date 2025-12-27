"""
Data Parser for Serial Sentinel.

Handles parsing of incoming serial strings to extract:
- Numeric values for plotting
- Key-value pairs (Label: Value)
- Future: JSON objects

Adheres to GEMINI.md Fortress Mode standards.
"""
from __future__ import annotations
import re
from typing import Dict, List, Optional, Deque, Tuple, Pattern

class DataParser:
    """
    Parses raw serial strings into structured data.
    
    Attributes:
        _extract_pattern (Pattern): Regex pattern for "Label: Value" extraction.
    """

    def __init__(self) -> None:
        """Initialize the DataParser with standard patterns."""
        # Generic pattern: "Label: 123.45"
        # Group 1: Label (Alpha + Alphanumeric/Underscore)
        # Group 2: Value (Float/Int, possibly negative)
        self._extract_pattern: Pattern[str] = re.compile(
            r"([A-Za-z][A-Za-z0-9_]*)\s*:\s*(-?\d+\.?\d*)"
        )

    def parse_line(self, message: str) -> Dict[str, float]:
        """
        Extract variable names and values from a log line.

        Args:
            message: The raw string line to parse.

        Returns:
            A dictionary of {label: value} found in the line.
            Returns empty dict if no matches found.
        """
        extracted_data: Dict[str, float] = {}
        
        try:
            matches = self._extract_pattern.finditer(message)
            for match in matches:
                name: str = match.group(1).strip()
                try:
                    value: float = float(match.group(2))
                    extracted_data[name] = value
                except (ValueError, TypeError):
                    # Skip malformed numbers gracefully
                    continue
        except Exception:
            # Fail safe: return parsing so far or empty
            pass
            
        return extracted_data
