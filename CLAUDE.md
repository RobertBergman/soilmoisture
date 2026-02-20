# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Automated soil moisture monitoring and irrigation system. Arduino MKR WiFi 1010 stations read capacitive soil moisture sensors and publish readings via MQTT to a Raspberry Pi hub, which controls solenoid valves through an I2C relay board.

## Architecture

```
Arduino Stations (WiFi) → MQTT Broker (Mosquitto) → Hub Controller (Pi) → I2C Relay → Valves
```

- **Stations** publish to `soilmoisture/station{1-4}` with JSON: `{station, moisture_levels[], moisture_percent[]}`
- **Hub** subscribes to `soilmoisture/#`, triggers relay when any sensor drops below 30% moisture
- **Relay board**: PCF8574 at I2C address 0x27, active-low, reversed bit mapping (relay 1→bit 3, relay 2→bit 2, relay 3→bit 1, relay 4→bit 0)
- **Web dashboard**: Flask on port 5000 with `/api/status` JSON endpoint

## Hardware

- **Station MCU**: Arduino MKR WiFi 1010 (SAMD21, WiFiNINA)
- **Sensors**: Capacitive soil moisture on analog pins (currently only A2 connected)
- **Calibration**: dry=763 (0%), wet=460 (100%) raw ADC values
- **Hub**: Raspberry Pi 5, static IP 192.168.1.50
- **Relay**: 4-channel PCF8574 I2C relay module at 0x27 on bus 1
- **WiFi**: SSID "calla"

## Commands

### Arduino (from Windows host)
```bash
# Compile
arduino-cli.exe compile --fqbn arduino:samd:mkrwifi1010 src/station

# Upload to COM3
arduino-cli.exe upload -p COM3 --fqbn arduino:samd:mkrwifi1010 src/station

# Monitor serial output
python -c "import serial, time; ser=serial.Serial('COM3',115200,timeout=2); [print(ser.readline().decode().strip()) for _ in range(100)]"
```

### Raspberry Pi Hub (via SSH)
```bash
# SSH access
ssh -i ~/.ssh/johnny_id_ed25519 johnny@192.168.1.50

# Hub runs as systemd service (auto-starts on boot)
sudo systemctl status soilmoisture-hub    # check status
sudo systemctl restart soilmoisture-hub   # restart
sudo journalctl -u soilmoisture-hub -f    # live logs

# Test MQTT messages arriving
mosquitto_sub -h localhost -t 'soilmoisture/#' -v

# Deploy updated hub controller from Windows, then restart service
scp -i ~/.ssh/johnny_id_ed25519 src/hub/hub_controller.py johnny@192.168.1.50:~/soilmoisture/hub/
ssh -i ~/.ssh/johnny_id_ed25519 johnny@192.168.1.50 "sudo systemctl restart soilmoisture-hub"
```

### Docker (local simulation)
```bash
docker-compose up -d     # Start MQTT broker + 8 simulated stations + hub
docker-compose logs -f   # View logs
docker-compose down      # Stop all
```

## Key Configuration

| Setting | Value | Location |
|---------|-------|----------|
| MQTT broker | 192.168.1.50:1883 | station.ino, hub env var |
| Moisture threshold | 30% | hub env `DEFAULT_MOISTURE_THRESHOLD` |
| Watering duration | 10s | hub env `WATERING_TIME_SECONDS` |
| Cooldown period | 1 hour | hub env `COOLDOWN_PERIOD_SECONDS` |
| Publish interval | 30s | station.ino `publishInterval` |
| I2C relay address | 0x27 on bus 1 | hub env `I2C_RELAY_ADDR`, `I2C_BUS` |

## Raspberry Pi Boot Services

All of these persist across reboots:

| Component | Method |
| --------- | ------ |
| Mosquitto MQTT broker | systemd service `mosquitto` (enabled) |
| Hub controller | systemd service `soilmoisture-hub` (enabled) |
| I2C permissions | udev rule `/etc/udev/rules.d/99-i2c.rules` |
| I2C bus | `dtparam=i2c_arm=on` in `/boot/firmware/config.txt` |
| Static IP 192.168.1.50 | NetworkManager connection `calla` (manual ipv4) |

## Important Notes

- Mosquitto config: `/etc/mosquitto/conf.d/remote.conf` has `allow_anonymous true`
- Arduino sketch has hardcoded WiFi credentials and MQTT server IP — change `STATION_ID` per board
- Hub controller runs Flask in a daemon thread; MQTT in background via `loop_start()`
- Station simulator (`station_simulator.py`) generates random values for Docker-based testing without hardware
