"""
Unit tests for the SerialManager class.

Tests cover:
- Connection establishment and failure handling
- Disconnection logic
- Data transmission
- Port discovery
- Thread management (mocked)

Per GEMINI.md §7.3 (Testing Best Practices)
"""
import pytest
from unittest.mock import MagicMock, patch, call
import serial
from serial_sentinel_gui.core.serial_manager import SerialManager

@pytest.fixture
def serial_manager():
    """Provide a SerialManager instance with mocked callbacks."""
    mock_logger = MagicMock()
    mock_data_processor = MagicMock()
    manager = SerialManager(logger_callback=mock_logger, data_processor_callback=mock_data_processor)
    return manager

def test_initialization(serial_manager):
    """Test initial state of SerialManager."""
    assert serial_manager.is_connected is False
    assert serial_manager.serial_port is None
    assert serial_manager.reading_thread is None
    assert serial_manager.available_ports == []

@patch("serial.tools.list_ports.comports")
def test_refresh_ports_found(mock_comports, serial_manager, mock_serial_ports_list):
    """Test port discovery when ports are available."""
    # Setup mock return values
    mock_ports = [MagicMock(device=port, description="Desc", hwid="HWID") for port in mock_serial_ports_list]
    mock_comports.return_value = mock_ports

    # Execute
    ports = serial_manager.refresh_ports()

    # Verify
    assert ports == mock_serial_ports_list
    assert serial_manager.available_ports == mock_serial_ports_list
    serial_manager._log.assert_called()

@patch("serial.tools.list_ports.comports")
def test_refresh_ports_none_found(mock_comports, serial_manager):
    """Test port discovery when no ports are found."""
    mock_comports.return_value = []

    ports = serial_manager.refresh_ports()

    assert ports == ["No ports found"]
    assert serial_manager.available_ports == ["No ports found"]

@patch("serial.tools.list_ports.comports")
def test_refresh_ports_error(mock_comports, serial_manager):
    """Test port discovery when an error occurs."""
    mock_comports.side_effect = Exception("Scan error")

    ports = serial_manager.refresh_ports()

    assert ports == ["Error scanning"]
    assert serial_manager.available_ports == ["Error scanning"]

@patch("serial.Serial")
def test_connect_success(mock_serial_class, serial_manager, mock_serial_port):
    """Test successful connection establishment."""
    mock_serial_class.return_value = mock_serial_port
    
    # Mock the thread start to avoid actual threading
    with patch.object(serial_manager, "_start_read_thread", return_value=True) as mock_start_thread:
        result = serial_manager.connect("COM3", "115200")

        assert result is True
        assert serial_manager.is_connected is True
        assert serial_manager.serial_port == mock_serial_port
        mock_serial_class.assert_called_once_with("COM3", 115200, timeout=0.1)
        mock_start_thread.assert_called_once()

@patch("serial.Serial")
def test_connect_failure_serial_exception(mock_serial_class, serial_manager):
    """Test connection failure due to SerialException."""
    mock_serial_class.side_effect = serial.SerialException("Port busy")

    result = serial_manager.connect("COM3", "115200")

    assert result is False
    assert serial_manager.is_connected is False
    assert serial_manager.serial_port is None
    serial_manager._log.assert_called_with("Error connecting to COM3: Port busy")

@patch("serial.Serial")
def test_connect_invalid_baud_rate(mock_serial_class, serial_manager):
    """Test connection with invalid baud rate string."""
    result = serial_manager.connect("COM3", "invalid")

    assert result is False
    assert serial_manager.is_connected is False
    mock_serial_class.assert_not_called()
    serial_manager._log.assert_called_with("Error: Invalid Baud Rate selected 'invalid'.")

def test_disconnect(serial_manager, mock_serial_port):
    """Test disconnection logic."""
    # Setup connected state
    serial_manager.serial_port = mock_serial_port
    serial_manager.is_connected = True
    mock_thread = MagicMock()
    mock_thread.is_alive.return_value = True
    serial_manager.reading_thread = mock_thread

    serial_manager.disconnect()

    assert serial_manager.is_connected is False
    assert serial_manager.serial_port is None
    # stop_thread_flag is set in _ensure_thread_stopped to signal thread to stop,
    # but cleared at the end of disconnect to be ready for next connection.
    assert not serial_manager.stop_thread_flag.is_set()
    mock_serial_port.close.assert_called_once()
    mock_thread.join.assert_called_once()

def test_send_data_success(serial_manager, mock_serial_port):
    """Test sending data successfully."""
    serial_manager.serial_port = mock_serial_port
    serial_manager.is_connected = True
    mock_serial_port.is_open = True

    result = serial_manager.send_data("Hello")

    assert result is True
    mock_serial_port.write.assert_called_once_with(b"Hello\n")

def test_send_data_not_connected(serial_manager):
    """Test sending data when not connected."""
    result = serial_manager.send_data("Hello")

    assert result is False
    serial_manager._log.assert_called_with("Cannot send: Not connected.")

def test_send_data_exception(serial_manager, mock_serial_port):
    """Test handling of write exception."""
    serial_manager.serial_port = mock_serial_port
    serial_manager.is_connected = True
    mock_serial_port.is_open = True
    mock_serial_port.write.side_effect = serial.SerialException("Write failed")

    result = serial_manager.send_data("Hello")

    assert result is False
    serial_manager._log.assert_called_with("Error sending data: Write failed")


def test_pause_reading_when_connected(serial_manager, mock_serial_port):
    """Test pausing reading while connected."""
    serial_manager.serial_port = mock_serial_port
    serial_manager.is_connected = True
    mock_thread = MagicMock()
    mock_thread.is_alive.return_value = True
    serial_manager.reading_thread = mock_thread

    serial_manager.pause_reading()

    assert serial_manager.stop_thread_flag.is_set()
    serial_manager._log.assert_called_with("Pausing serial reading.")


def test_pause_reading_not_connected(serial_manager):
    """Test pause_reading when not connected."""
    serial_manager.is_connected = False

    serial_manager.pause_reading()

    serial_manager._log.assert_called_with(
        "Cannot pause: Not connected or reading thread not active."
    )


def test_resume_reading_success(serial_manager, mock_serial_port):
    """Test resuming reading after pause."""
    serial_manager.serial_port = mock_serial_port
    serial_manager.is_connected = True
    mock_serial_port.is_open = True
    serial_manager.reading_thread = None  # Thread was stopped

    with patch.object(serial_manager, "_start_read_thread", return_value=True) as mock_start:
        result = serial_manager.resume_reading()

    assert result is True
    mock_start.assert_called_once()


def test_resume_reading_not_connected(serial_manager):
    """Test resume_reading when not connected."""
    serial_manager.is_connected = False

    result = serial_manager.resume_reading()

    assert result is False
    serial_manager._log.assert_called_with("Cannot resume: Not connected.")


def test_default_logger():
    """Test the default logger implementation."""
    manager = SerialManager()
    # Should not raise an exception
    manager._default_logger("Test message")
    assert True  # If we got here, it worked


def test_default_data_processor():
    """Test the default data processor implementation."""
    manager = SerialManager()
    # Should not raise an exception
    manager._default_data_processor("Test data")
    assert True  # If we got here, it worked


def test_connect_already_connected(serial_manager, mock_serial_port):
    """Test connect when already connected."""
    serial_manager.is_connected = True
    serial_manager.serial_port = mock_serial_port

    result = serial_manager.connect("COM4", "9600")

    assert result is False
    serial_manager._log.assert_called_with("Already connected. Please disconnect first.")


def test_connect_no_valid_port(serial_manager):
    """Test connect with 'No ports found' placeholder."""
    result = serial_manager.connect("No ports found", "115200")

    assert result is False
    serial_manager._log.assert_called_with("Error: No valid serial port selected.")


def test_disconnect_not_connected(serial_manager):
    """Test disconnect when not connected."""
    serial_manager.is_connected = False

    serial_manager.disconnect()

    serial_manager._log.assert_called_with("Not connected.")

