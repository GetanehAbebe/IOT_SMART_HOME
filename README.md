# Smart Greenhouse IoT Project

A complete MQTT-based IoT monitoring and control system for a smart greenhouse.

## Architecture
- **Broker:** `broker.hivemq.com:1883` (configurable in `config.py`)
- **Database:** Local SQLite (`database/greenhouse.db`)
- **Components:**
  1. `emulators/env_sensor_emu.py` - Temperature, air humidity, and soil moisture producer.
  2. `emulators/control_panel_emu.py` - Threshold sliders (`max_temp`, `min_soil`) and manual watering button.
  3. `emulators/irrigation_relay_emu.py` - Water pump and ventilation fan relay actuator.
  4. `core/data_manager.py` - Subscribes to MQTT, saves to SQLite, evaluates thresholds, sends alerts & relay commands.
  5. `gui/main_gui.py` - Real-time dashboard with live telemetry, relay status, and Info/Warning/Alarm log window.

## Installation
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## How to Run (in separate terminals)
1. `python core/data_manager.py`
2. `python gui/main_gui.py`
3. `python emulators/irrigation_relay_emu.py`
4. `python emulators/control_panel_emu.py`
5. `python emulators/env_sensor_emu.py`
