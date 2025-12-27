"""
Serial port testing fixtures.

Provides mock serial port implementations for testing serial communication
without requiring physical hardware.

Per GEMINI.md §7.3 - Testing Best Practices
"""
from __future__ import annotations

import pytest
from typing import Generator, Optional
from unittest.mock import MagicMock, Mock
import serial


@pytest.fixture
def mock_serial_port() -> Generator[MagicMock, None, None]:
    """Provide a mock serial.Serial instance.
    
    This fixture creates a fully mocked serial port that simulates
    basic serial communication without requiring actual hardware.
    
    Yields:
        Mock serial port with configurable behavior
        
    Example:
        >>> def test_connection(mock_serial_port):
        ...     mock_serial_port.in_waiting = 10
        ...     mock_serial_port.readline.return_value = b"Test data\\n"
        ...     manager = SerialManager()
        ...     manager._serial = mock_serial_port
        ...     data = manager._serial.readline()
        ...     assert data == b"Test data\\n"
    """
    mock_port = MagicMock(spec=serial.Serial)
    
    # Default configuration
    mock_port.port = "COM3"
    mock_port.baudrate = 115200
    mock_port.timeout = 1.0
    mock_port.is_open = True
    mock_port.in_waiting = 0
    
    # Configure methods
    mock_port.open.return_value = None
    mock_port.close.return_value = None
    mock_port.read.return_value = b""
    mock_port.readline.return_value = b""
    mock_port.write.return_value = 0
    mock_port.flush.return_value = None
    
    yield mock_port
    
    # Cleanup
    mock_port.reset_mock()


@pytest.fixture
def mock_serial_class(mock_serial_port: MagicMock) -> Generator[Mock, None, None]:
    """Provide a mock for the serial.Serial class constructor.
    
    This allows testing code that instantiates Serial objects directly.
    
    Args:
        mock_serial_port: The mock port instance to return
        
    Yields:
        Mock class that returns the mock_serial_port when called
        
    Example:
        >>> def test_manager_connect(mock_serial_class, mock_serial_port):
        ...     with patch('serial.Serial', mock_serial_class):
        ...         manager = SerialManager()
        ...         result = manager.connect("COM3", 115200)
        ...         assert result is True
        ...         mock_serial_class.assert_called_once_with(
        ...             "COM3", 115200, timeout=1.0
        ...         )
    """
    mock_class = Mock(return_value=mock_serial_port)
    yield mock_class


@pytest.fixture
def serial_data_stream() -> Generator[list[bytes], None, None]:
    """Provide a simulated stream of serial data.
    
    Returns a list of byte strings that can be used to simulate
    realistic serial communication patterns.
    
    Yields:
        List of byte strings representing serial data
        
    Example:
        >>> def test_data_processing(mock_serial_port, serial_data_stream):
        ...     mock_serial_port.readline.side_effect = serial_data_stream
        ...     # ... test serial reading logic
    """
    data_stream = [
        b"[INFO] System initialized\n",
        b"Temperature: 25.5\n",
        b"Humidity: 60\n",
        b"[ERROR] Sensor timeout\n",
        b"[WARNING] Low battery\n",
        b'{"sensor": "DHT22", "temp": 25.5, "humidity": 60}\n',
    ]
    yield data_stream


@pytest.fixture
def mock_serial_ports_list() -> list[str]:
    """Provide a mock list of available serial ports.
    
    Returns:
        List of mock COM port names
        
    Example:
        >>> def test_port_discovery(mock_serial_ports_list):
        ...     with patch('serial.tools.list_ports.comports') as mock_list:
        ...         mock_list.return_value = [
        ...             Mock(device=port) for port in mock_serial_ports_list
        ...         ]
        ...         ports = manager.refresh_ports()
        ...         assert ports == mock_serial_ports_list
    """
    return ["COM1", "COM3", "COM7"]


@pytest.fixture
def mock_serial_exception() -> type[serial.SerialException]:
    """Provide the SerialException class for testing error conditions.
    
    Returns:
        SerialException class
        
    Example:
        >>> def test_connection_failure(mock_serial_port, mock_serial_exception):
        ...     mock_serial_port.open.side_effect = mock_serial_exception("Port in use")
        ...     manager = SerialManager()
        ...     result = manager.connect("COM3", 115200)
        ...     assert result is False
    """
    return serial.SerialException
