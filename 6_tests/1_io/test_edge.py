
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, mock_open
import json
import csv
from datetime import datetime
from diswet.io.edge import EdgeIngestor

# Check if paho.mqtt is available
try:
    import paho.mqtt.client as mqtt
    HAS_MQTT = True
except ImportError:
    HAS_MQTT = False

@pytest.fixture
def mock_mqtt_client():
    with patch("paho.mqtt.client.Client") as mock:
        client_instance = MagicMock()
        mock.return_value = client_instance
        yield client_instance

@pytest.mark.skipif(not HAS_MQTT, reason="paho-mqtt not installed")
class TestEdgeIngestor:
    
    def test_init_success(self, tmp_path, mock_mqtt_client):
        """Test initialization creates output file with header."""
        output_file = tmp_path / "edge_buffer.csv"
        ingestor = EdgeIngestor("localhost", 1883, "test/topic", output_file)
        
        assert ingestor.broker == "localhost"
        assert ingestor.port == 1883
        assert ingestor.topic == "test/topic"
        assert output_file.exists()
        
        # Check header
        with open(output_file, "r") as f:
            reader = csv.reader(f)
            header = next(reader)
            assert header == ["timestamp", "T2M", "RH2M", "kWh", "device_id"]

    def test_on_connect(self, tmp_path, mock_mqtt_client):
        """Test MQTT connection callback."""
        output_file = tmp_path / "edge_buffer.csv"
        ingestor = EdgeIngestor("localhost", 1883, "test/topic", output_file)
        
        # Simulate successful connection
        ingestor._on_connect(mock_mqtt_client, None, None, 0)
        mock_mqtt_client.subscribe.assert_called_with("test/topic")
        
        # Simulate failed connection (just logs error, shouldn't crash)
        ingestor._on_connect(mock_mqtt_client, None, None, 1)

    def test_on_message_valid(self, tmp_path, mock_mqtt_client):
        """Test processing of a valid message."""
        output_file = tmp_path / "edge_buffer.csv"
        ingestor = EdgeIngestor("localhost", 1883, "test/topic", output_file)
        
        msg = MagicMock()
        payload = json.dumps({
            "timestamp": "2023-01-01 10:00:00",
            "T2M": 25.5,
            "RH2M": 60,
            "kWh": 1.2,
            "device_id": "sensor-01"
        })
        msg.payload.decode.return_value = payload
        
        ingestor._on_message(mock_mqtt_client, None, msg)
        
        with open(output_file, "r") as f:
            lines = f.readlines()
            assert len(lines) == 2
            assert "25.5" in lines[1]
            assert "sensor-01" in lines[1]

    def test_on_message_missing_t2m(self, tmp_path, mock_mqtt_client):
        """Test that data without T2M is skipped."""
        output_file = tmp_path / "edge_buffer.csv"
        ingestor = EdgeIngestor("localhost", 1883, "test/topic", output_file)
        
        msg = MagicMock()
        payload = json.dumps({
            "timestamp": "2023-01-01 10:00:00",
            "kWh": 1.2
        })
        msg.payload.decode.return_value = payload
        
        ingestor._on_message(mock_mqtt_client, None, msg)
        
        # Should not write
        with open(output_file, "r") as f:
            lines = f.readlines()
            assert len(lines) == 1  # Header only

    def test_on_message_invalid_t2m_type(self, tmp_path, mock_mqtt_client):
        """Test that data with non-numeric T2M is skipped."""
        output_file = tmp_path / "edge_buffer.csv"
        ingestor = EdgeIngestor("localhost", 1883, "test/topic", output_file)
        
        msg = MagicMock()
        payload = json.dumps({
            "T2M": "not-a-number"
        })
        msg.payload.decode.return_value = payload
        
        ingestor._on_message(mock_mqtt_client, None, msg)
        
        with open(output_file, "r") as f:
            lines = f.readlines()
            assert len(lines) == 1

    def test_on_message_suspicious_t2m_value(self, tmp_path, mock_mqtt_client):
        """Test that physically suspicious T2M values are still recorded (for audit) but logged."""
        output_file = tmp_path / "edge_buffer.csv"
        ingestor = EdgeIngestor("localhost", 1883, "test/topic", output_file)
        
        msg = MagicMock()
        # 100C is physically unlikely but valid float
        payload = json.dumps({
            "T2M": 100.0, 
            "device_id": "sensor-heat"
        })
        msg.payload.decode.return_value = payload
        
        with patch("diswet.io.edge.logger") as mock_logger:
            ingestor._on_message(mock_mqtt_client, None, msg)
            
            # Should have logged a warning
            mock_logger.warning.assert_called()
            args, _ = mock_logger.warning.call_args
            assert "Suspicious T2M value" in args[0]
            
            # But SHOULD still write to file
            with open(output_file, "r") as f:
                lines = f.readlines()
                assert len(lines) == 2
                assert "100.0" in lines[1]

    def test_on_message_auto_timestamp(self, tmp_path, mock_mqtt_client):
        """Test that timestamp is automatically added if missing."""
        output_file = tmp_path / "edge_buffer.csv"
        ingestor = EdgeIngestor("localhost", 1883, "test/topic", output_file)
        
        msg = MagicMock()
        payload = json.dumps({
            "T2M": 25.0
        })
        msg.payload.decode.return_value = payload
        
        ingestor._on_message(mock_mqtt_client, None, msg)
        
        with open(output_file, "r") as f:
            lines = f.readlines()
            assert len(lines) == 2
            # Check format roughly (YYYY-MM-DD)
            current_year = str(datetime.now().year)
            assert current_year in lines[1]

    def test_on_message_invalid_json(self, tmp_path, mock_mqtt_client):
        """Test handling of invalid JSON."""
        output_file = tmp_path / "edge_buffer.csv"
        ingestor = EdgeIngestor("localhost", 1883, "test/topic", output_file)
        
        msg = MagicMock()
        msg.payload.decode.return_value = "{invalid_json}"
        
        ingestor._on_message(mock_mqtt_client, None, msg)
        
        with open(output_file, "r") as f:
            lines = f.readlines()
            assert len(lines) == 1

    def test_on_message_non_dict_json(self, tmp_path, mock_mqtt_client):
        """Test handling of JSON that is not a dictionary (e.g. list)."""
        output_file = tmp_path / "edge_buffer.csv"
        ingestor = EdgeIngestor("localhost", 1883, "test/topic", output_file)
        
        msg = MagicMock()
        msg.payload.decode.return_value = "[1, 2, 3]"
        
        ingestor._on_message(mock_mqtt_client, None, msg)
        
        with open(output_file, "r") as f:
            lines = f.readlines()
            assert len(lines) == 1

    def test_on_message_invalid_rh2m(self, tmp_path, mock_mqtt_client):
        """Test handling of invalid RH2M values (outside 0-100)."""
        output_file = tmp_path / "edge_buffer.csv"
        ingestor = EdgeIngestor("localhost", 1883, "test/topic", output_file)
        
        msg = MagicMock()
        payload = json.dumps({
            "T2M": 25.0,
            "RH2M": 150.0  # Invalid > 100
        })
        msg.payload.decode.return_value = payload
        
        with patch("diswet.io.edge.logger") as mock_logger:
            ingestor._on_message(mock_mqtt_client, None, msg)
            
            # Should log warning
            mock_logger.warning.assert_called()
            args, _ = mock_logger.warning.call_args
            assert "Suspicious RH2M value" in args[0]
            
            # Still writes to file (soft validation for edge)
            with open(output_file, "r") as f:
                lines = f.readlines()
                assert len(lines) == 2

    def test_on_message_negative_kwh(self, tmp_path, mock_mqtt_client):
        """Test handling of negative kWh values."""
        output_file = tmp_path / "edge_buffer.csv"
        ingestor = EdgeIngestor("localhost", 1883, "test/topic", output_file)
        
        msg = MagicMock()
        payload = json.dumps({
            "T2M": 25.0,
            "kWh": -5.0  # Invalid < 0
        })
        msg.payload.decode.return_value = payload
        
        with patch("diswet.io.edge.logger") as mock_logger:
            ingestor._on_message(mock_mqtt_client, None, msg)
            
            # Should log warning
            mock_logger.warning.assert_called()
            args, _ = mock_logger.warning.call_args
            assert "Negative kWh value" in args[0]
            
            # Still writes to file
            with open(output_file, "r") as f:
                lines = f.readlines()
                assert len(lines) == 2
