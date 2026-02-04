"""
Edge Device Integration Module for DisWeT.
Handles real-time data ingestion via MQTT.
"""
import json
import logging
from pathlib import Path
from datetime import datetime
import csv

try:
    import paho.mqtt.client as mqtt
except ImportError:
    mqtt = None

logger = logging.getLogger("DisWeT-Edge")

class EdgeIngestor:
    """
    Listens for real-time sensor data from edge devices via MQTT
    and buffers it to a CSV file for analysis.
    """
    
    def __init__(self, broker: str, port: int, topic: str, output_file: Path):
        if mqtt is None:
            raise ImportError("paho-mqtt library is required for Edge features. Install it via pip install paho-mqtt")
            
        self.broker = broker
        self.port = port
        self.topic = topic
        self.output_file = output_file
        self.client = mqtt.Client()
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        
        # Ensure output file has header if it doesn't exist
        self._init_output_file()

    def _init_output_file(self):
        """Initialize the CSV file with headers if needed."""
        if not self.output_file.exists():
            self.output_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.output_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "T2M", "RH2M", "kWh", "device_id"])
            logger.info(f"Initialized edge buffer file at {self.output_file}")

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        """
        Handle connection callback.
        Note: properties argument added for paho-mqtt v2 compatibility.
        """
        if rc == 0:
            logger.info(f"Connected to MQTT Broker {self.broker}:{self.port}")
            client.subscribe(self.topic)
            logger.info(f"Subscribed to topic: {self.topic}")
        else:
            logger.error(f"Failed to connect, return code {rc}")

    def _on_message(self, client, userdata, msg):
        try:
            payload = msg.payload.decode()
            data = json.loads(payload)
            self._process_data(data)
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON received: {msg.payload}")
        except Exception as e:
            logger.error(f"Error processing message: {e}")

    def _process_data(self, data: dict):
        """Validate and write data to buffer."""
        # 1. Structural Validation
        if not isinstance(data, dict):
            logger.error(f"Invalid data format received (expected dict): {type(data)}")
            return

        # 2. Required Fields Validation
        # T2M is critical for DisWeT. RH2M and kWh are optional but recommended.
        if "T2M" not in data:
            logger.warning(f"Skipping data: Missing mandatory field 'T2M'. Payload: {data}")
            return

        # 3. Type/Value Validation
        try:
            t2m = float(data["T2M"])
            # Basic physical sanity check (matching DisWeT core limits)
            if not (-50 <= t2m <= 60):
                logger.warning(f"Suspicious T2M value detected: {t2m}C. Recording anyway for audit.")
                
            if "RH2M" in data:
                rh = float(data["RH2M"])
                if not (0 <= rh <= 100):
                    logger.warning(f"Suspicious RH2M value detected: {rh}%.")
                    
            if "kWh" in data:
                kwh = float(data["kWh"])
                if kwh < 0:
                    logger.warning(f"Negative kWh value detected: {kwh}.")
                    
        except (ValueError, TypeError) as e:
            logger.error(f"Invalid numeric value received: {e}")
            return

        # Add timestamp if missing
        if "timestamp" not in data:
            data["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Write to CSV
        try:
            with open(self.output_file, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    data.get("timestamp"),
                    data.get("T2M"),
                    data.get("RH2M", ""),
                    data.get("kWh", ""),
                    data.get("device_id", "unknown")
                ])
            logger.info(f"Ingested data point: T2M={data.get('T2M')}, Device={data.get('device_id', 'unknown')}")
        except IOError as e:
            logger.error(f"Failed to write to buffer file: {e}")

    def start(self):
        """Start the ingestion loop (blocking)."""
        logger.info("Starting Edge Ingestor...")
        try:
            self.client.connect(self.broker, self.port, 60)
            self.client.loop_forever()
        except KeyboardInterrupt:
            logger.info("Stopping Edge Ingestor...")
            self.client.disconnect()
        except Exception as e:
            logger.error(f"Connection error: {e}")
