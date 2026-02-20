#include <WiFiNINA.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include "config.h"

// --- Configuration (credentials in config.h) ---
const char* ssid = WIFI_SSID;
const char* password = WIFI_PASSWORD;
const char* mqtt_server = MQTT_SERVER;
const int mqtt_port = MQTT_PORT;
const char* mqtt_client_id_base = "MKR_Station_";
const char* mqtt_topic_base = "soilmoisture/station";

// Sensor Pins (only A2 connected for now)
const int sensorPins[] = {A2};
const int numSensors = sizeof(sensorPins) / sizeof(sensorPins[0]);

// Calibration values (raw ADC)
const int DRY_VALUE = 763;  // sensor in air
const int WET_VALUE = 460;  // sensor in water

// Timing
const unsigned long publishInterval = 30000; // 30 seconds
unsigned long lastPublishTime = 0;
// --- End Configuration ---

WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);
char mqttClientId[30];

int toMoisturePercent(int raw) {
  int percent = map(raw, DRY_VALUE, WET_VALUE, 0, 100);
  return constrain(percent, 0, 100);
}

void setup() {
  Serial.begin(115200);
  delay(2000);

  Serial.println("Soil Moisture Station Booting Up...");
  Serial.print("Station ID: ");
  Serial.println(STATION_ID);

  snprintf(mqttClientId, sizeof(mqttClientId), "%s%d", mqtt_client_id_base, STATION_ID);
  Serial.print("MQTT Client ID: ");
  Serial.println(mqttClientId);

  connectWiFi();
  mqttClient.setServer(mqtt_server, mqtt_port);
}

void connectWiFi() {
  Serial.print("Connecting to WiFi SSID: ");
  Serial.println(ssid);

  int status = WL_IDLE_STATUS;
  int attempts = 0;
  while (status != WL_CONNECTED && attempts < 10) {
    status = WiFi.begin(ssid, password);
    attempts++;
    Serial.print("  Attempt ");
    Serial.print(attempts);
    Serial.print(": status=");
    Serial.println(status);
    if (status != WL_CONNECTED) {
      delay(3000);
    }
  }

  if (status == WL_CONNECTED) {
    Serial.println("WiFi connected!");
    Serial.print("IP Address: ");
    Serial.println(WiFi.localIP());
    Serial.print("Signal strength (RSSI): ");
    Serial.print(WiFi.RSSI());
    Serial.println(" dBm");
  } else {
    Serial.println("WiFi connection FAILED after 10 attempts.");
  }
}

void reconnectMQTT() {
  int attempts = 0;
  while (!mqttClient.connected() && attempts < 5) {
    Serial.print("Attempting MQTT connection to ");
    Serial.print(mqtt_server);
    Serial.print("...");
    if (mqttClient.connect(mqttClientId)) {
      Serial.println(" connected!");
    } else {
      attempts++;
      Serial.print(" failed, rc=");
      Serial.print(mqttClient.state());
      Serial.println(" retrying in 3s...");
      delay(3000);
    }
  }
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi disconnected. Reconnecting...");
    connectWiFi();
  }

  if (!mqttClient.connected()) {
    reconnectMQTT();
  }
  mqttClient.loop();

  unsigned long currentTime = millis();
  if (currentTime - lastPublishTime >= publishInterval) {
    lastPublishTime = currentTime;

    Serial.println("\n--- Reading sensors ---");

    StaticJsonDocument<256> jsonDoc;
    jsonDoc["station"] = STATION_ID;
    JsonArray rawReadings = jsonDoc.createNestedArray("moisture_levels");
    JsonArray pctReadings = jsonDoc.createNestedArray("moisture_percent");

    for (int i = 0; i < numSensors; i++) {
      int raw = analogRead(sensorPins[i]);
      int pct = toMoisturePercent(raw);
      rawReadings.add(raw);
      pctReadings.add(pct);
      Serial.print("  Sensor ");
      Serial.print(i + 1);
      Serial.print(": raw=");
      Serial.print(raw);
      Serial.print("  moisture=");
      Serial.print(pct);
      Serial.println("%");
    }

    char jsonBuffer[256];
    serializeJson(jsonDoc, jsonBuffer);

    char fullTopic[50];
    snprintf(fullTopic, sizeof(fullTopic), "%s%d", mqtt_topic_base, STATION_ID);

    Serial.print("Publishing to: ");
    Serial.println(fullTopic);
    Serial.print("Payload: ");
    Serial.println(jsonBuffer);

    if (mqttClient.publish(fullTopic, jsonBuffer)) {
      Serial.println("Publish OK");
    } else {
      Serial.println("Publish FAILED");
    }
  }

  delay(100);
}
