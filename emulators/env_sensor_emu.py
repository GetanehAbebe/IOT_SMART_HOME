import json
import os
import random
import sys
import time
from datetime import datetime
import paho.mqtt.client as mqtt

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from config import BROKER, PORT, KEEPALIVE, TOPIC_TELEMETRY, TOPIC_RELAY_STATUS


class EnvSensorEmulator:
    def __init__(self):
        self.temp = 25.0
        self.air_humidity = 55.0
        self.soil_moisture = 45.0
        self.pump_on = False
        self.fan_on = False

        try:
            self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gh_env_sensor_emu")
        except AttributeError:
            self.client = mqtt.Client(client_id="gh_env_sensor_emu")

        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def on_connect(self, client, userdata, flags, rc, properties=None):
        print(f"[SensorEmu] Connected to {BROKER}:{PORT}")
        client.subscribe(TOPIC_RELAY_STATUS)

    def on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode("utf-8"))
            self.pump_on = bool(data.get("pump_on", self.pump_on))
            self.fan_on = bool(data.get("fan_on", self.fan_on))
        except Exception:
            pass

    def step(self):
        if self.fan_on:
            self.temp -= random.uniform(0.5, 1.2)
        else:
            self.temp += random.uniform(-0.3, 0.9)

        if self.pump_on:
            self.soil_moisture += random.uniform(2.0, 4.0)
        else:
            self.soil_moisture -= random.uniform(0.5, 1.5)

        self.air_humidity += random.uniform(-1.0, 1.0)

        self.temp = max(15.0, min(42.0, self.temp))
        self.air_humidity = max(25.0, min(90.0, self.air_humidity))
        self.soil_moisture = max(10.0, min(85.0, self.soil_moisture))

    def run(self):
        self.client.connect(BROKER, PORT, KEEPALIVE)
        self.client.loop_start()
        print("[SensorEmu] Publishing telemetry every 2.5 seconds...")
        try:
            while True:
                self.step()
                payload = {
                    "temp": round(self.temp, 1),
                    "air_humidity": round(self.air_humidity, 1),
                    "soil_moisture": round(self.soil_moisture, 1),
                    "ts": datetime.now().isoformat(timespec="seconds"),
                }
                self.client.publish(TOPIC_TELEMETRY, json.dumps(payload))
                print(f"[SensorEmu] Sent -> {payload}")
                time.sleep(2.5)
        except KeyboardInterrupt:
            print("\n[SensorEmu] Stopped.")
        finally:
            self.client.loop_stop()
            self.client.disconnect()


if __name__ == "__main__":
    EnvSensorEmulator().run()
