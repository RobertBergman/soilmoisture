import paho.mqtt.client as mqtt
from paho.mqtt.client import CallbackAPIVersion
import smbus2
import time
import json
import os
import sys
import threading
try:
    from flask import Flask, jsonify, send_from_directory
except ImportError:
    Flask = None

# --- MQTT Settings ---
broker_address = os.getenv("MQTT_BROKER_ADDRESS", "mqtt")
broker_port = int(os.getenv("MQTT_BROKER_PORT", 1883))
topic_base = "soilmoisture/#"

# --- I2C Relay Board (PCF8574 at 0x27, active-low) ---
I2C_BUS = int(os.getenv("I2C_BUS", 1))
I2C_RELAY_ADDR = int(os.getenv("I2C_RELAY_ADDR", "0x27"), 0)
NUM_RELAYS = 4

class I2CRelayBoard:
    """Controls a PCF8574-based 4-channel I2C relay board (active-low)."""

    def __init__(self, bus_num, addr, num_relays):
        self.bus = smbus2.SMBus(bus_num)
        self.addr = addr
        self.num_relays = num_relays
        self.state = 0xFF  # all relays OFF
        self.bus.write_byte(self.addr, self.state)
        print(f"[I2CRelay] Initialized: bus={bus_num}, addr={addr:#04x}, relays={num_relays}")

    # Bit-to-relay mapping (reversed: bit 0=relay 4, bit 3=relay 1)
    BIT_MAP = {1: 3, 2: 2, 3: 1, 4: 0}

    def relay_on(self, relay_num):
        if not 1 <= relay_num <= self.num_relays:
            print(f"[I2CRelay] Error: relay {relay_num} out of range (1-{self.num_relays})")
            return
        bit = self.BIT_MAP[relay_num]
        self.state &= ~(1 << bit)
        self.bus.write_byte(self.addr, self.state)
        print(f"[I2CRelay] Relay {relay_num} ON  (bit {bit}, state={self.state:#010b})")

    def relay_off(self, relay_num):
        if not 1 <= relay_num <= self.num_relays:
            print(f"[I2CRelay] Error: relay {relay_num} out of range (1-{self.num_relays})")
            return
        bit = self.BIT_MAP[relay_num]
        self.state |= (1 << bit)
        self.bus.write_byte(self.addr, self.state)
        print(f"[I2CRelay] Relay {relay_num} OFF (bit {bit}, state={self.state:#010b})")

    def all_off(self):
        self.state = 0xFF
        self.bus.write_byte(self.addr, self.state)
        print("[I2CRelay] All relays OFF")

    def cleanup(self):
        self.all_off()
        self.bus.close()
        print("[I2CRelay] Cleanup complete.")

relay_board = None  # initialized in main

# Station ID (1-4) maps to relay number (1-4)
relays = {1: 1, 2: 2, 3: 3, 4: 4}

# --- Watering Logic Settings ---
# Threshold is moisture percentage: water when ANY sensor drops below this value
DEFAULT_THRESHOLD = int(os.getenv("DEFAULT_MOISTURE_THRESHOLD", 30))  # 30% moisture
WATERING_TIME = int(os.getenv("WATERING_TIME_SECONDS", 10))
COOLDOWN_PERIOD = int(os.getenv("COOLDOWN_PERIOD_SECONDS", 3600)) # 1 hour

THRESHOLDS = {i: DEFAULT_THRESHOLD for i in range(1, NUM_RELAYS + 1)}
last_watered = {i: 0 for i in range(1, NUM_RELAYS + 1)}

# --- Functions ---

# --- Web Server (Flask) Setup ---

def setup_relays():
    """Initializes the I2C relay board."""
    global relay_board
    relay_board = I2CRelayBoard(I2C_BUS, I2C_RELAY_ADDR, NUM_RELAYS)
    print(f"I2C relay board ready ({NUM_RELAYS} channels).")

def on_connect(client, userdata, flags, rc):
    """Callback function executed when the client connects to the MQTT broker."""
    if rc == 0:
        print(f"Successfully connected to MQTT Broker at {broker_address}:{broker_port}")
        client.subscribe(topic_base)
        print(f"Subscribed to topics under: {topic_base}")
    else:
        print(f"Failed to connect to MQTT Broker. Return code: {rc}")
        # Consider adding retry logic or exiting if connection fails critically
        # sys.exit(f"MQTT Connection failed with code {rc}")

def on_disconnect(client, userdata, rc):
    """Callback function executed when the client disconnects."""
    print(f"Disconnected from MQTT Broker with result code {rc}. Attempting reconnection...")
    # Note: Paho MQTT client usually handles reconnections automatically if loop_start/loop_forever is used.
    # This callback is mostly for logging or custom reconnection logic if needed.

def on_message(client, userdata, msg):
    """Callback function executed when a message is received."""
    global last_watered
    try:
        topic = msg.topic
        payload_str = msg.payload.decode("utf-8")
        print(f"\nReceived message - Topic: '{topic}', Payload: '{payload_str}'")

        # Extract station ID from topic (e.g., "soilmoisture/station1")
        try:
            station_id_str = topic.split('/')[-1]
            # Check if the last part is numeric and represents a valid station ID
            if station_id_str.startswith("station"):
                 station_id = int(station_id_str[len("station"):])
            else:
                 # Fallback or alternative topic structure handling if needed
                 print(f"  Warning: Topic '{topic}' doesn't follow expected 'soilmoisture/station<ID>' format. Trying to parse payload.")
                 station_id = None # Rely on payload if topic format is unexpected
            # station_id = int(topic.split('/')[-1]) # Simpler if topic is guaranteed like "soilmoisture/1"
        except (IndexError, ValueError):
            print(f"  Error: Could not extract valid station ID from topic '{topic}'. Skipping.")
            return

        # Attempt to parse the JSON payload
        payload = json.loads(payload_str)
        payload_station_id = payload.get("station")
        moisture_levels = payload.get("moisture_levels")
        moisture_percent = payload.get("moisture_percent")

        # Store latest for web UI
        if isinstance(station_id, int) and 1 <= station_id <= 8:
            if isinstance(moisture_percent, list):
                latest_moisture_percent[station_id] = moisture_percent
            if isinstance(moisture_levels, list):
                latest_moisture_levels[station_id] = moisture_levels

        # Validate station ID consistency (if extracted from topic)
        if station_id is not None and payload_station_id is not None and station_id != payload_station_id:
            print(f"  Warning: Station ID mismatch! Topic ID={station_id}, Payload ID={payload_station_id}. Using payload ID.")
            station_id = payload_station_id
        elif station_id is None and payload_station_id is not None:
             station_id = payload_station_id
        elif station_id is None and payload_station_id is None:
             print("  Error: Station ID not found in topic or payload. Skipping.")
             return

        # Validate payload contents
        if moisture_percent is None:
            print("  Error: Payload missing 'moisture_percent' key. Skipping.")
            return
        if not isinstance(station_id, int) or not (1 <= station_id <= 8):
            print(f"  Error: Invalid station ID '{station_id}'. Must be 1-8. Skipping.")
            return
        if not isinstance(moisture_percent, list):
             print(f"  Error: Invalid 'moisture_percent'. Must be a list. Skipping.")
             return
        if not all(isinstance(p, int) for p in moisture_percent):
             print(f"  Error: Not all items in 'moisture_percent' are integers. Skipping.")
             return

        print(f"  Parsed Data: Station ID={station_id}, Moisture %={moisture_percent}, Raw={moisture_levels}")

        # Check if station ID has a configured relay pin
        if station_id not in relays:
            print(f"  Error: Station ID {station_id} does not have a configured relay pin. Skipping.")
            return

        relay_num = relays[station_id]
        current_time = time.time()
        station_threshold = THRESHOLDS.get(station_id, DEFAULT_THRESHOLD)
        last_water_time = last_watered.get(station_id, 0)

        # Decision logic: Water if ANY sensor moisture % drops BELOW threshold
        should_water = False
        for i, pct in enumerate(moisture_percent):
            if pct < station_threshold:
                print(f"  Condition Met: Sensor {i+1} moisture ({pct}%) < Threshold ({station_threshold}%) for Station {station_id}.")
                should_water = True
                break

        if should_water:
            if current_time - last_water_time > COOLDOWN_PERIOD:
                print(f"  Condition Met: Cooldown period ({COOLDOWN_PERIOD}s) passed for Station {station_id}.")
                print(f"  ==> Initiating watering for Station {station_id} (Relay {relay_num})...")
                try:
                    relay_board.relay_on(relay_num)
                    time.sleep(WATERING_TIME)
                    relay_board.relay_off(relay_num)

                    last_watered[station_id] = current_time
                    print(f"  Watering complete for Station {station_id}.")
                except Exception as e:
                    print(f"  Error during relay operation for Station {station_id}: {e}")
                    relay_board.relay_off(relay_num)
            else:
                time_since_last = int(current_time - last_water_time)
                print(f"  Condition Not Met: Station {station_id} watered recently ({time_since_last}s ago). Cooldown active.")
        else:
            print(f"  Condition Not Met: All sensors >= Threshold ({station_threshold}%) for Station {station_id}. No watering needed.")

    except json.JSONDecodeError:
        print(f"  Error: Could not decode JSON payload from topic '{topic}': {payload_str}")
    except Exception as e:
        print(f"  Error processing message from topic '{topic}': {e}")
        import traceback
        traceback.print_exc() # Print full traceback for debugging

def main():
    """Main execution function: Sets up GPIO, connects to MQTT, and enters loop."""
    print("Starting Hub Controller...")
    setup_relays()

    client_id = f"pi-hub-controller-{os.getpid()}" # Create a unique client ID
    # Specify callback API version for paho-mqtt v2.x
    client = mqtt.Client(client_id=client_id, callback_api_version=CallbackAPIVersion.VERSION1)
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect

    connected = False
    while not connected:
        try:
            print(f"Attempting connection to MQTT broker at {broker_address}:{broker_port}...")
            client.connect(broker_address, broker_port, 60) # Connect with 60s keepalive
            connected = True
        except ConnectionRefusedError:
            print(f"Connection refused. Is the MQTT broker running at {broker_address} and accessible? Retrying in 5 seconds...")
            time.sleep(5)
        except Exception as e:
            print(f"Error connecting to MQTT broker: {e}. Retrying in 5 seconds...")
            time.sleep(5)

    # Start the network loop in a separate thread.
    # This handles message processing and reconnections automatically.
    client.loop_start()
    print("MQTT client loop started in background thread.")

    try:
        # Keep the main thread alive
        while True:
            time.sleep(1)
            # Add any periodic tasks here if needed
            # print(".") # Optional heartbeat print

    except KeyboardInterrupt:
        print("\nKeyboardInterrupt detected. Shutting down.")
    finally:
        print("Stopping MQTT client loop...")
        client.loop_stop()
        print("Disconnecting from MQTT broker...")
        client.disconnect()
        print("Cleaning up relay board...")
        relay_board.cleanup()
        print("Cleanup complete. Exiting script.")

if __name__ == "__main__":
    if Flask is None:
        print("Flask is required for the web interface. Please install it with: pip install flask")
        sys.exit(1)

    # Store latest data for each station for the web UI
    latest_moisture_levels = {i: None for i in range(1, NUM_RELAYS + 1)}
    latest_moisture_percent = {i: None for i in range(1, NUM_RELAYS + 1)}

    # Flask app and routes
    app = Flask(__name__)

    @app.route("/")
    def index():
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Soil Moisture Hub</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 2em; background: #f8f8f8; }
                h1 { color: #2a5d84; }
                table { border-collapse: collapse; margin-top: 1em; }
                th, td { border: 1px solid #aaa; padding: 0.5em 1em; text-align: center; }
                th { background: #2a5d84; color: white; }
                tr:nth-child(even) { background: #f0f0f0; }
                .dry { color: #c0392b; font-weight: bold; }
                .ok { color: #27ae60; font-weight: bold; }
                .wet { color: #2980b9; font-weight: bold; }
                .na { color: #999; }
            </style>
        </head>
        <body>
            <h1>Soil Moisture Hub</h1>
            <div id="status"></div>
            <script>
            function moistureClass(pct, threshold) {
                if (pct === null) return 'na';
                if (pct < threshold) return 'dry';
                if (pct > 70) return 'wet';
                return 'ok';
            }
            async function fetchStatus() {
                const res = await fetch('/api/status');
                const data = await res.json();
                let html = '<table><tr><th>Station</th><th>Moisture %</th><th>Raw</th><th>Threshold</th><th>Last Watered</th></tr>';
                for (let i = 1; i <= 4; i++) {
                    let th = data.thresholds[i];
                    let mp = data.moisture_percent[i];
                    let ml = data.moisture_levels[i];
                    let pctStr, cls;
                    if (mp && mp.length) {
                        pctStr = mp.map(p => p + '%').join(', ');
                        cls = moistureClass(mp[0], th);
                    } else {
                        pctStr = 'N/A'; cls = 'na';
                    }
                    let rawStr = ml && ml.length ? ml.join(', ') : 'N/A';
                    let lw = data.last_watered[i] ? Math.round(Date.now()/1000 - data.last_watered[i]) + 's ago' : 'Never';
                    html += '<tr><td>' + i + '</td><td class="' + cls + '">' + pctStr + '</td><td>' + rawStr + '</td><td>' + th + '%</td><td>' + lw + '</td></tr>';
                }
                html += '</table>';
                document.getElementById('status').innerHTML = html;
            }
            setInterval(fetchStatus, 2000);
            fetchStatus();
            </script>
        </body>
        </html>
        """

    @app.route("/api/status")
    def api_status():
        global last_watered, THRESHOLDS
        try:
            ml = dict(latest_moisture_levels)
            mp = dict(latest_moisture_percent)
        except Exception:
            ml = {}
            mp = {}
        return jsonify({
            "last_watered": last_watered,
            "thresholds": THRESHOLDS,
            "moisture_levels": ml,
            "moisture_percent": mp
        })

    # Start Flask app in a background thread
    def run_flask():
        app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False, threaded=True)
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    print("Flask web server started on http://localhost:5000/")

    main()