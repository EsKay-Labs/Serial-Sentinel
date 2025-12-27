"""
Unit tests for DataParser.
"""
import pytest
from src.serial_sentinel_gui.core.data_parser import DataParser

@pytest.fixture
def parser():
    return DataParser()

def test_parse_simple_line(parser):
    line = "Temperature: 25.5"
    result = parser.parse_line(line)
    assert result == {"Temperature": 25.5}

def test_parse_multiple_values(parser):
    line = "Temp: 25.5 Humidity: 60"
    result = parser.parse_line(line)
    assert result == {"Temp": 25.5, "Humidity": 60.0}

def test_parse_negative_values(parser):
    line = "Offset: -10.5"
    result = parser.parse_line(line)
    assert result == {"Offset": -10.5}

def test_parse_no_matches(parser):
    line = "Just some random text info"
    result = parser.parse_line(line)
    assert result == {}

def test_parse_malformed_numbers(parser):
    line = "Value: abc"
    result = parser.parse_line(line)
    assert result == {}

def test_parse_underscores_in_names(parser):
    line = "My_Variable_1: 100"
    result = parser.parse_line(line)
    assert result == {"My_Variable_1": 100.0}
