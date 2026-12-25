import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# MQTT Broker Configuration
BROKER = "broker.hivemq.com"
PORT = 1883
KEEPALIVE = 60

# Prefix to avoid collisions on public broker
PREFIX = "greenhouse/zone1"

# Topics
TOPIC_TELEMETRY = f"{PREFIX}/telemetry"
TOPIC_CONTROLS = f"{PREFIX}/controls"
TOPIC_RELAY_CMD = f"{PREFIX}/relay/cmd"
TOPIC_RELAY_STATUS = f"{PREFIX}/relay/status"
TOPIC_ALERTS = f"{PREFIX}/alerts"

# SQLite Database Path
DB_PATH = os.path.join(BASE_DIR, "database", "greenhouse.db")

# Default Thresholds
DEFAULT_MAX_TEMP = 30.0
DEFAULT_MIN_SOIL = 35.0
TEMP_WARNING_MARGIN = 3.0
SOIL_WARNING_MARGIN = 5.0
