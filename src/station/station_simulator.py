import paho.mqtt.client as mqtt
from paho.mqtt.client import CallbackAPIVersion
import time
import json
import random
import os
import sys

# --- Configuration ---
# Get Station ID from environment variable, default to 0 if not set
try:
    STATION_ID = int(os.getenv("STATION_ID", 0))
    if not (1 <= STATION_ID <= 8):
        print(f"Error: STATION_ID environment variable ({STATION_ID}) must be between 1 and 8.")
        sys.exit(1)
except ValueError:
    print("Error: STATION_ID environment variable must be an integer.")
    sys.exit(1)

# MQTT Broker Configuration
broker_address = os.getenv("MQTT_BROKER_ADDRESS", "mqtt") # Use service name from docker-compose
broker_port = int(os.getenv("MQTT_BROKER_PORT", 1883))
mqtt_client_id = f"Simulated_Station_{STATION_ID}"
mqtt_topic = f"soilmoisture/station{STATION_ID}"

# Simulation Settings
NUM_SENSORS = int(os.getenv("NUM_SENSORS", 6)) # Number of sensors per station
PUBLISH_INTERVAL_SECONDS = int(os.getenv("PUBLISH_INTERVAL_SECONDS", 30)) # Interval between readings
MIN_MOISTURE = int(os.getenv("MIN_MOISTURE", 300))
MAX_MOISTURE = int(os.getenv("MAX_MOISTURE", 900))

# --- MQTT Callbacks ---

def on_connect(client, userdata, flags, rc):
    """Callback function executed when the client connects to the MQTT broker."""
    if rc == 0:
        print(f"Station {STATION_ID}: Successfully connected to MQTT Broker at {broker_address}:{broker_port}")
    else:
        print(f"Station {STATION_ID}: Failed to connect to MQTT Broker. Return code: {rc}")
        # Consider adding retry logic or exiting if connection fails critically

def on_disconnect(client, userdata, rc):
    """Callback function executed when the client disconnects."""
    print(f"Station {STATION_ID}: Disconnected from MQTT Broker with result code {rc}. Attempting reconnection...")
    # Paho MQTT handles reconnections automatically with loop_start/loop_forever

# --- Main Simulation Logic ---

def simulate_station():
    """Connects to MQTT and periodically publishes simulated sensor data."""
    print(f"Starting simulation for Station ID: {STATION_ID}")
    print(f"  MQTT Broker: {broker_address}:{broker_port}")
    print(f"  Publish Topic: {mqtt_topic}")
    print(f"  Publish Interval: {PUBLISH_INTERVAL_SECONDS} seconds")
    print(f"  Simulated Sensors: {NUM_SENSORS}")

    # Specify callback API version for paho-mqtt v2.x
    client = mqtt.Client(client_id=mqtt_client_id, callback_api_version=CallbackAPIVersion.VERSION1)
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect

    connected = False
    while not connected:
        try:
            print(f"Station {STATION_ID}: Attempting connection to MQTT broker...")
            client.connect(broker_address, broker_port, 60) # Connect with 60s keepalive
            connected = True
        except ConnectionRefusedError:
            print(f"Station {STATION_ID}: Connection refused. Retrying in 5 seconds...")
            time.sleep(5)
        except Exception as e:
            print(f"Station {STATION_ID}: Error connecting: {e}. Retrying in 5 seconds...")
            time.sleep(5)

    client.loop_start() # Start network loop in background thread

    try:
        while True:
            # Simulate reading sensor values
            moisture_levels = [random.randint(MIN_MOISTURE, MAX_MOISTURE) for _ in range(NUM_SENSORS)]

            # Create JSON payload
            payload = {
                "station": STATION_ID,
                "moisture_levels": moisture_levels
            }
            payload_str = json.dumps(payload)

            # Publish the JSON data
            result = client.publish(mqtt_topic, payload_str)
            status = result.rc
            if status == mqtt.MQTT_ERR_SUCCESS:
                print(f"Station {STATION_ID}: Published to '{mqtt_topic}': {payload_str}")
            else:
                print(f"Station {STATION_ID}: Failed to publish message to topic '{mqtt_topic}'. RC: {status}")
                # Consider adding logic to handle publish failures (e.g., queueing, retrying)

            # Wait for the next interval
            time.sleep(PUBLISH_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        print(f"\nStation {STATION_ID}: KeyboardInterrupt detected. Shutting down.")
    finally:
        print(f"Station {STATION_ID}: Stopping MQTT client loop...")
        client.loop_stop()
        print(f"Station {STATION_ID}: Disconnecting from MQTT broker...")
        client.disconnect()
        print(f"Station {STATION_ID}: Simulation finished.")

if __name__ == "__main__":
    if STATION_ID == 0:
        print("Error: STATION_ID environment variable not set or invalid.")
        sys.exit(1)
    simulate_station()