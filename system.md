# Soil Moisture Monitoring System with 8 Wireless Stations

To build a soil moisture monitoring system with 8 stations, each with a wireless connection (WiFi) to a Raspberry Pi managing irrigation valves, and powered by a small solar panel and battery, we’ll create a distributed system. Each station will have a soil moisture sensor, a WiFi-enabled microcontroller (e.g., ESP8266 or ESP32), a solar panel, and a battery. The Raspberry Pi will act as the central hub, collecting data and controlling 8 solenoid valves.

---

## System Overview

```mermaid
graph LR
  subgraph "Remote Stations (x8)"
    Station[Soil Moisture Station]
  end
  Station -->|MQTT over WiFi| Hub[Raspberry Pi Hub]
  Hub -->|Control| Relay[8-Channel Relay Module]
  Relay -->|Activate| Valves["Solenoid Valves (x8)"]
```

### 8 Remote Stations

Each station has:

- Capacitive soil moisture sensor
- Microcontroller with built-in WiFi (e.g., ESP8266 or ESP32)
- Small solar panel (5W) and LiPo battery (2000mAh) with a charging module
- Monitors soil moisture and sends data wirelessly to the Raspberry Pi

### Central Hub (Raspberry Pi)

- Equipped with WiFi connectivity to receive data from stations
- Controls 8 solenoid valves via a relay module
- Runs software to process moisture data and schedule irrigation

### Communication

- MQTT publish/subscribe over WiFi (2.4GHz 802.11n) using a local MQTT broker on the Raspberry Pi

### Power

- Stations are solar-powered with battery backup for nighttime/cloudy days
- Raspberry Pi and valves use mains power or a larger solar setup, depending on your setup

---

## Step 1: Gather Components

**Per Station (x8):**

- Microcontroller: Arduino MKR WiFi 1010 (~$38.60 each)
- Soil Moisture Sensors: 6 x Gravity Analog Capacitive Soil Moisture Sensor - Corrosion Resistant (~$5.90 each, $35.40 total per station)
- Solar Panels: 3 x Mini solar cell 2V 200mA (~$4.50 each, $13.50 total per station)
- Power Management: Solar Power Manager 5V (~$7.90 each)
- Battery: 3.7V LiPo battery (e.g., 2000mAh, ~$8 each - **Note:** Ensure compatibility with Solar Power Manager)
- Jumper Wires: Male-to-female and male-to-male (~$5 per station pack)
- Waterproof Enclosure: Small IP65 box (~$5 each)
- PCB or Perfboard: For soldering components (~$2 each)
- Misc: Resistors (optional pull-downs if needed), heat-shrink tubing, mounting hardware (~$5 total)

**Central Hub:**

- Raspberry Pi: Pi 4 or 3B+ (~$35-60)
- Built-in WiFi (802.11n)
- Relay Module: 8-channel 5V relay module (~$10)
- Solenoid Valves: 8x 12V DC solenoid valves (1/2" or 3/4", ~$10 each)
- Power Supply:
  - 5V 3A USB-C for Raspberry Pi (~$10)
  - 12V 5A DC adapter for valves (~$15)
- SD Card: 32GB for Raspberry Pi (~$8)
- Waterproof Enclosure: Larger IP65 box for Pi and relays (~$15)
- Wiring and Connectors: For relays and valves (~$10)

**Tools:**

- Soldering iron, wire stripper, screwdriver, multimeter
- 3D printer (optional, for custom mounts)

**Estimated cost per station:** ~$115 (based on provided prices)
**Total estimated cost (8 stations):** ~$920 + Central Hub costs (~$100) = ~$1020

---

## Step 2: Design the Station Hardware

Each station is a self-contained unit. Here’s how to assemble one (repeat x8):

### Connect the Soil Moisture Sensors (x6)

- **Sensor Pins:** VCC, GND, Analog Output (SIG/AOUT)
- **Wiring to MKR WiFi 1010:**
  - Connect VCC pin of all 6 sensors to the 3.3V output (or regulated output from Solar Power Manager if suitable).
  - Connect GND pin of all 6 sensors to GND.
  - Connect the Analog Output pin of each sensor to a separate analog input pin on the MKR board:
    - Sensor 1 SIG → A0
    - Sensor 2 SIG → A1
    - Sensor 3 SIG → A2
    - Sensor 4 SIG → A3
    - Sensor 5 SIG → A4
    - Sensor 6 SIG → A5
- Ensure the sensor probes are placed in the desired locations and the electronics part stays dry.

### Configure WiFi Module

- **Power Wiring:** VCC → 3.3V (from boost converter), GND → GND.
- **Programming Interface:** Use the micro USB port on the Arduino MKR WiFi 1010 for flashing and power.
- **Software:** The WiFi microcontroller will join the existing WiFi network and publish moisture data via MQTT.

### Set Up Solar Power

- **Solar Panels (3x 2V 200mA):** Connect the three solar panels to the Solar Power Manager 5V input. **Important:** Check the Solar Power Manager documentation for the required input voltage range and how to connect multiple panels (series for 6V or parallel for 2V/600mA). Series connection (yielding 6V) is likely required for a 5V output manager.
- **Battery:** Connect the 3.7V LiPo battery to the designated battery terminals on the Solar Power Manager.
- **Power Output:** Connect the 5V output from the Solar Power Manager to the VIN pin of the Arduino MKR WiFi 1010. Connect the GND from the manager to the MKR's GND. The MKR board has an onboard regulator to provide 3.3V for its own logic and the sensors.

### Assemble on PCB

- Solder components to a perfboard or custom PCB for durability
- Route wires to the sensor (outside enclosure) via a sealed hole

### Enclose

- Place Arduino MKR WiFi 1010, Solar Power Manager 5V, and LiPo battery in the IP65 box
- Mount the solar panel on top or nearby (angled for max sunlight)
- Secure the battery safely (avoid shorting)
- Run sensor wires out and seal with silicone

---

## Step 3: Design the Central Hub Hardware

### MQTT Broker Setup on Raspberry Pi

- Install Mosquitto broker and clients:

  ```bash
  sudo apt-get install mosquitto mosquitto-clients
  ```

- Enable and start the broker:

  ```bash
  sudo systemctl enable mosquitto && sudo systemctl start mosquitto
  ```

- Ensure the Pi is connected to the WiFi network and the broker is reachable.
- The Pi will subscribe to `soilmoisture/#` topics to receive data from stations.

### Connect the 8-Channel Relay

- **Pins:** VCC, GND, IN1-IN8
- **Wiring to Raspberry Pi:**
  - VCC → 5V (Pin 2)
  - GND → GND (Pin 6)
  - IN1-IN8 → GPIO17, 18, 27, 22, 23, 24, 25, 26 (adjust as needed)
- **Relay outputs:**
  - Connect each valve to a relay channel (NO/COM)
  - Wire one valve wire to 12V power supply (+), the other to relay NO
  - Relay COM to power supply (-)

### Connect Solenoid Valves

- Integrate each valve into the irrigation line for its station
- Wire as above, ensuring the 12V supply can handle all valves (check current draw, ~500mA per valve)

### Enclose

- Place Raspberry Pi and 8-channel relay module in a large IP65 box
- Run valve wires out via sealed holes
- Keep the Pi powered via USB-C or a dedicated 5V supply

---

## Step 4: Program the Stations

Each station runs an Arduino sketch on an Arduino MKR WiFi 1010 to read moisture and publish data via MQTT using the WiFiNINA and PubSubClient libraries.

### Install Libraries

- Ensure Arduino SAMD Boards support is installed in Arduino IDE (Tools > Board > Boards Manager > search "Arduino SAMD")
- Install WiFiNINA library: Sketch > Include Library > Manage Libraries > search "WiFiNINA"
- Install PubSubClient library: Sketch > Include Library > Manage Libraries > search "PubSubClient"

### Station Code

```cpp
#include <WiFiNINA.h>
#include <PubSubClient.h>
#include <ArduinoJson.h> // For creating JSON payload

// --- Configuration ---
// WiFi Credentials
const char* ssid = "YOUR_SSID";
const char* password = "YOUR_PASSWORD";

// MQTT Broker Configuration
const char* mqtt_server = "192.168.1.100"; // IP Address of your Raspberry Pi MQTT Broker
const int mqtt_port = 1883;
const char* mqtt_client_id_base = "MKR_Station_"; // Base for unique client ID
const char* mqtt_topic_base = "soilmoisture/station"; // Base topic

// Station Configuration
const int STATION_ID = 1; // *** CHANGE THIS FOR EACH STATION (1 to 8) ***

// Sensor Pins (Connect sensors 1-6 to A0-A5)
const int sensorPins[] = {A0, A1, A2, A3, A4, A5};
const int numSensors = sizeof(sensorPins) / sizeof(sensorPins[0]);

// Timing
const unsigned long publishInterval = 300000; // Interval between readings (milliseconds, 300000 = 5 minutes)
unsigned long lastPublishTime = 0;
// --- End Configuration ---

WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);
char mqttClientId[30];

void setup() {
  Serial.begin(115200);
  // while (!Serial); // Optional: wait for serial monitor to open

  Serial.println("Soil Moisture Station Booting Up...");
  Serial.print("Station ID: ");
  Serial.println(STATION_ID);

  // Generate unique MQTT client ID
  snprintf(mqttClientId, sizeof(mqttClientId), "%s%d", mqtt_client_id_base, STATION_ID);
  Serial.print("MQTT Client ID: ");
  Serial.println(mqttClientId);

  connectWiFi();
  mqttClient.setServer(mqtt_server, mqtt_port);
}

void connectWiFi() {
  Serial.print("Connecting to WiFi SSID: ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi connected!");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());
}

void reconnectMQTT() {
  // Loop until we're reconnected
  while (!mqttClient.connected()) {
    Serial.print("Attempting MQTT connection...");
    // Attempt to connect
    if (mqttClient.connect(mqttClientId)) {
      Serial.println(" connected");
      // You could potentially subscribe here if needed, but this station only publishes
    } else {
      Serial.print(" failed, rc=");
      Serial.print(mqttClient.state());
      Serial.println(" try again in 5 seconds");
      // Wait 5 seconds before retrying
      delay(5000);
    }
  }
}

void loop() {
  // Ensure WiFi is connected
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi disconnected. Reconnecting...");
    connectWiFi();
  }

  // Ensure MQTT is connected
  if (!mqttClient.connected()) {
    reconnectMQTT();
  }
  mqttClient.loop(); // Allow the MQTT client to process incoming messages and maintain connection

  unsigned long currentTime = millis();
  if (currentTime - lastPublishTime >= publishInterval) {
    lastPublishTime = currentTime;

    Serial.println("\nReading sensors and publishing data...");

    // Create JSON document
    StaticJsonDocument<200> jsonDoc; // Adjust size if needed

    jsonDoc["station"] = STATION_ID;

    // Create a JSON array for moisture readings
    JsonArray moistureReadings = jsonDoc.createNestedArray("moisture_levels");

    // Read sensor values and add to JSON array
    for (int i = 0; i < numSensors; i++) {
      int sensorValue = analogRead(sensorPins[i]);
      moistureReadings.add(sensorValue);
      Serial.print("  Sensor ");
      Serial.print(i + 1); // Print sensor number (1-6)
      Serial.print(" (Pin A");
      Serial.print(i);
      Serial.print("): ");
      Serial.println(sensorValue);
    }

    // Serialize JSON to a buffer
    char jsonBuffer[200]; // Ensure buffer is large enough
    serializeJson(jsonDoc, jsonBuffer);

    // Construct the full topic path
    char fullTopic[50];
    snprintf(fullTopic, sizeof(fullTopic), "%s%d", mqtt_topic_base, STATION_ID);

    // Publish the JSON data
    Serial.print("Publishing to topic: ");
    Serial.println(fullTopic);
    Serial.print("Payload: ");
    Serial.println(jsonBuffer);

    if (mqttClient.publish(fullTopic, jsonBuffer)) {
      Serial.println("Publish successful.");
    } else {
      Serial.println("Publish failed.");
    }
  }
}
```

**Customize:**

- **IMPORTANT:** Change `STATION_ID` at the top of the sketch for each station (1 through 8).
- Update WiFi credentials (`ssid`, `password`) and `mqtt_server` IP address.
- Adjust `publishInterval` if you need more or less frequent readings.

**Upload:**
Upload to each Arduino MKR WiFi 1010 via USB before final assembly.

---

## Step 5: Program the Raspberry Pi

The Pi receives data via MQTT, decides when to water, and controls relays. Use Python with RPi.GPIO and the Paho-MQTT client library.

### Set Up the Pi

- Install Raspberry Pi OS (latest, via Raspberry Pi Imager)
- Enable SPI:  
  `sudo raspi-config` → Interface Options → SPI → Enable

- Install dependencies:

```bash
sudo pip3 install paho-mqtt RPi.GPIO
```

### Python Script

Below is a basic MQTT subscriber script to receive data and control valves.

```python
import paho.mqtt.client as mqtt
import RPi.GPIO as GPIO
import time
import json

# MQTT settings
broker_address = "0.0.0.0"  # Listen on all interfaces for the broker connection
topic_base = "soilmoisture/#" # Subscribe to all topics under soilmoisture/

# Relay pins (BCM numbering)
# Verify these pins match your Raspberry Pi to 8-channel relay module wiring
relays = [17, 18, 27, 22, 23, 24, 25, 26] # GPIO pins corresponding to IN1-IN8

# Moisture thresholds and watering timings
# Adjust thresholds based on sensor calibration and specific plant needs
THRESHOLDS = {i: 600 for i in range(1, 9)} # Example: Trigger watering if reading > 600
WATERING_TIME = 10  # Duration in seconds to keep the valve open
COOLDOWN_PERIOD = 3600 # Minimum time in seconds (1 hour) between watering cycles for the same station

# Global dictionary to track the last time each station was watered
last_watered = {i: 0 for i in range(1, 9)}

def setup_gpio():
    """Sets up GPIO pins for controlling the relays."""
    GPIO.setmode(GPIO.BCM)       # Use Broadcom pin numbering
    GPIO.setwarnings(False)      # Disable GPIO warnings
    for pin in relays:
        GPIO.setup(pin, GPIO.OUT)
        GPIO.output(pin, GPIO.HIGH) # Initialize relays to OFF state (assuming active-low relays)
    print("GPIO pins configured for relay control.")

def on_connect(client, userdata, flags, rc):
    """Callback function executed when the client connects to the MQTT broker."""
    if rc == 0:
        print("Successfully connected to MQTT Broker.")
        client.subscribe(topic_base) # Subscribe to the topic hierarchy
        print(f"Subscribed to topics under: {topic_base}")
    else:
        print(f"Failed to connect to MQTT Broker. Return code: {rc}")

def on_message(client, userdata, msg):
    """Callback function executed when a message is received."""
    global last_watered # Access the global dictionary to update last watered times
    try:
        topic = msg.topic
        payload_str = msg.payload.decode("utf-8") # Decode payload from bytes to string
        print(f"\nReceived message - Topic: '{topic}', Payload: '{payload_str}'")

        # Attempt to parse the JSON payload
        # Expected format: {"station": <id>, "moisture_levels": [<val1>, <val2>, ..., <val6>]}
        payload = json.loads(payload_str)
        station_id = payload.get("station")
        moisture_levels = payload.get("moisture_levels") # This is now an array

        # Validate payload contents
        if station_id is None or moisture_levels is None:
            print("  Error: Payload missing 'station' or 'moisture_levels' key. Skipping.")
            return
        if not isinstance(station_id, int) or not (1 <= station_id <= 8):
            print(f"  Error: Invalid station ID '{station_id}'. Must be an integer between 1 and 8. Skipping.")
            return
        if not isinstance(moisture_levels, list) or len(moisture_levels) != 6:
             print(f"  Error: Invalid 'moisture_levels'. Must be a list of 6 integers. Skipping.")
             return
        if not all(isinstance(level, int) for level in moisture_levels):
             print(f"  Error: Not all items in 'moisture_levels' are integers. Skipping.")
             return

        print(f"  Parsed Data: Station ID={station_id}, Moisture Levels={moisture_levels}")
        current_time = time.time()
        station_threshold = THRESHOLDS.get(station_id, 600) # Use default if station ID not in dict
        last_water_time = last_watered.get(station_id, 0) # Get last water time, default to 0

        # Decision logic: Water if *any* sensor exceeds threshold AND cooldown period has passed
        should_water = False
        for i, level in enumerate(moisture_levels):
            if level > station_threshold:
                print(f"  Condition Met: Sensor {i+1} moisture ({level}) > Threshold ({station_threshold}) for Station {station_id}.")
                should_water = True
                break # Only need one sensor to trigger watering for the station

        if should_water:
            if current_time - last_water_time > COOLDOWN_PERIOD:
                print(f"  Condition Met: Cooldown period ({COOLDOWN_PERIOD}s) passed for Station {station_id}.")
                print(f"  ==> Initiating watering for Station {station_id}...")
                try:
                    relay_pin_index = station_id - 1 # Convert station ID (1-8) to list index (0-7)
                    relay_pin = relays[relay_pin_index]

                    GPIO.output(relay_pin, GPIO.LOW)  # Turn ON relay (active-low)
                    print(f"      Relay {station_id} (GPIO {relay_pin}) turned ON.")
                    time.sleep(WATERING_TIME)         # Keep valve open for specified time
                    GPIO.output(relay_pin, GPIO.HIGH) # Turn OFF relay
                    print(f"      Relay {station_id} (GPIO {relay_pin}) turned OFF after {WATERING_TIME} seconds.")

                    last_watered[station_id] = current_time # Update the last watered time for this station
                    print(f"  Watering complete for Station {station_id}. Updated last watered time.")
                except IndexError:
                    print(f"  Error: Station ID {station_id} is out of range for configured relays (Pins: {relays}).")
                except Exception as gpio_e:
                    print(f"  Error during GPIO operation for Station {station_id}: {gpio_e}")
            else:
                time_since_last = int(current_time - last_water_time)
                print(f"  Condition Not Met: Station {station_id} watered recently ({time_since_last}s ago). Cooldown active.")
        else:
            print(f"  Condition Not Met: All sensor moisture levels <= Threshold ({station_threshold}) for Station {station_id}. No watering needed.")

    except json.JSONDecodeError:
        print(f"  Error: Could not decode JSON payload from topic '{topic}': {payload_str}")
    except Exception as e:
        print(f"  Error processing message from topic '{topic}': {e}")

def main():
    """Main execution function: Sets up GPIO, connects to MQTT, and enters loop."""
    setup_gpio()
    client = mqtt.Client("PiSoilMoistureController") # Unique Client ID for the broker
    client.on_connect = on_connect
    client.on_message = on_message

    try:
        print(f"Attempting connection to MQTT broker at {broker_address}:1883...")
        client.connect(broker_address, 1883, 60) # Connect with 60s keepalive
        client.loop_forever() # Start network loop (blocking), handles reconnects automatically
    except ConnectionRefusedError:
        print(f"Fatal Error: Connection refused. Is the MQTT broker running at {broker_address} and accessible?")
    except Exception as e:
        print(f"Fatal Error: Could not connect or maintain connection to MQTT broker: {e}")
    finally:
        # This cleanup runs if loop_forever() exits or an exception occurs
        print("\nCleaning up GPIO resources...")
        GPIO.cleanup()
        print("GPIO cleanup complete. Exiting script.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        # Gracefully handle Ctrl+C
        print("\nKeyboardInterrupt detected. Exiting.")
        # GPIO cleanup is handled in main's finally block
```

**Notes:**

- The MQTT subscriber handles messages published by stations over MQTT.
- Customize `topic_base` and `broker_address` as needed.
- Ensure `WATERING_TIME` and `THRESHOLDS` prevent overwatering.
- Log activity for monitoring via MQTT or file-based logging.

### Run on Boot

- Save as `irrigation.py`
- Add to crontab:

```bash
crontab -e
@reboot python3 /home/pi/irrigation.py
```

---

## Step 6: Test the System

### Station Test

- Power one station (solar or USB for testing)
- Monitor Serial output (Arduino IDE) to confirm moisture readings and MQTT publish to broker
- Test in dry (air) and wet (water) conditions

### Communication Test

- Run the MQTT subscriber script on the Pi to verify data from each station
- Ensure all stations publish to their MQTT topic (soilmoisture/station1...station8)

### Relay/Valve Test

- Disconnect valves from irrigation lines
- Manually trigger each relay via a test script to confirm clicks and valve operation
- Check 12V supply current (all valves on = ~4A max)

### Full Test

- Deploy one station and the Pi hub
- Verify the Pi receives data and triggers the correct relay when moisture is high
- Connect valves to irrigation lines and test watering cycles
- Scale up to all 8 stations, checking for WiFi coverage and network congestion; consider mesh network or extenders

---

## Step 7: Deploy and Calibrate

### Station Placement

- Bury sensors 4-6 inches deep in each zone’s root area
- Mount solar panels for max sunlight (south-facing in Northern Hemisphere)
- Secure enclosures to stakes or posts

### Hub Placement

- Install the Pi and relays in a central, dry location near power
- Route valve wires to irrigation lines

### Calibration

- Collect moisture data for a week (dry vs. wet conditions)
- Adjust `THRESHOLDS` in the Pi script (e.g., 500-700 for capacitive sensors)
- Fine-tune `WATERING_TIME` based on soil type and plant needs

### Solar Check

- Monitor battery voltage (via Arduino ADC if coded) to ensure charging
- Test stations during cloudy days to confirm battery life (~2-3 days on 2000mAh)

---

## Step 8: Maintain and Enhance

### Maintenance

- Clean solar panels monthly
- Check sensor probes for debris or corrosion (capacitive sensors last ~1-2 years)
- Inspect valve fittings for leaks
- Update Pi software via SSH

### Enhancements

- **Web Interface:** Use Flask or Node-RED on the Pi for remote monitoring/control
- **Weather Integration:** Pull forecasts (via API) to skip watering before rain
- **Redundancy:** Add a backup battery for the Pi hub
- **Encryption:** Use TLS or MQTT authentication (username/password) for secure data transmission
- **Low Battery Alert:** Code stations to send battery voltage with moisture data

---

## Troubleshooting

- **No WiFi Connectivity:** Check WiFi credentials, module wiring (TX/RX), access point availability, and signal strength
- **Sensor Issues:** Verify connections, ensure capacitive sensor, recalibrate thresholds
- **Valve Failure:** Test relay output, confirm 12V supply, check valve solenoid with a multimeter
- **Solar Power Loss:** Measure battery voltage, ensure TP4056 charges (~4.2V max)
- **Pi Crashes:** Check SD card for corruption, reduce script load, ensure cooling

---

## Notes

- **WiFi Range:** Typical coverage ~30m indoors, ~100m outdoors line-of-sight. Consider mesh network or extenders for larger areas.
- **Cost Optimization:** Buy components in bulk (e.g., AliExpress, DigiKey).
- **Safety:** Insulate all connections, especially outdoors. Use fuses on power lines.

---

This system provides a robust, scalable solution for 8-zone irrigation with solar-powered wireless monitoring. If you need a wiring diagram, specific library setup, or help with a web interface, let me know!
