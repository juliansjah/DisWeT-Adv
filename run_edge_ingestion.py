"""
Script to run the Edge Ingestion Service.
Listens for MQTT messages and saves them to 'data/edge_buffer.csv'.
"""
import logging
import argparse
from pathlib import Path
import sys

# Add project root to path
project_root = Path(__file__).parent.absolute()
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from diswet.io.edge import EdgeIngestor
except ImportError:
    print("Error: Could not import DisWeT modules. Make sure you are in the project root.")
    sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="DisWeT Edge Ingestion Service")
    parser.add_argument("--broker", default="test.mosquitto.org", help="MQTT Broker Address")
    parser.add_argument("--port", type=int, default=1883, help="MQTT Broker Port")
    parser.add_argument("--topic", default="diswet/sensors", help="MQTT Topic to subscribe to")
    parser.add_argument("--out", default="data/edge_buffer.csv", help="Output buffer file")
    
    args = parser.parse_args()
    
    # Setup Logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    output_path = Path(args.out)
    
    print(f"--- DisWeT Edge Ingestor ---")
    print(f"Broker: {args.broker}:{args.port}")
    print(f"Topic:  {args.topic}")
    print(f"Output: {output_path}")
    print("----------------------------")
    print("Press Ctrl+C to stop.")
    
    ingestor = EdgeIngestor(
        broker=args.broker,
        port=args.port,
        topic=args.topic,
        output_file=output_path
    )
    
    ingestor.start()

if __name__ == "__main__":
    main()
