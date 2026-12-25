import json
import os
import sys
from datetime import datetime
import paho.mqtt.client as mqtt

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from config import (
    BROKER, PORT, KEEPALIVE,
    TOPIC_TELEMETRY, TOPIC_CONTROLS, TOPIC_RELAY_CMD, TOPIC_RELAY_STATUS, TOPIC_ALERTS,
    DEFAULT_MAX_TEMP, DEFAULT_MIN_SOIL, TEMP_WARNING_MARGIN, SOIL_WARNING_MARGIN
)
from database.db_manager import DatabaseManager


class GreenhouseDataManager:
    def __init__(self):
        self.db = DatabaseManager()
        self.max_temp = DEFAULT_MAX_TEMP
        self.min_soil = DEFAULT_MIN_SOIL
        self.manual_water = False
        self.pump_on = False
        self.fan_on = False

        try:
            self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gh_data_manager")
        except AttributeError:
            self.client = mqtt.Client(client_id="gh_data_manager")

        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    @staticmethod
    def _now_iso() -> str:
        return datetime.now().isoformat(timespec="seconds")

    def on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            print(f"[DataManager] Connected to {BROKER}:{PORT}")
            client.subscribe([(TOPIC_TELEMETRY, 0), (TOPIC_CONTROLS, 0), (TOPIC_RELAY_STATUS, 0)])
        else:
            print(f"[DataManager] Connection failed with code {rc}")

    def on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
        except json.JSONDecodeError:
            print(f"[DataManager] Invalid JSON on {msg.topic}")
            return

        if msg.topic == TOPIC_TELEMETRY:
            self._handle_telemetry(payload)
        elif msg.topic == TOPIC_CONTROLS:
            self._handle_controls(payload)
        elif msg.topic == TOPIC_RELAY_STATUS:
            self._handle_relay_status(payload)

    def _publish_alert(self, level: str, source: str, message: str):
        ts = self._now_iso()
        alert = {"level": level, "source": source, "message": message, "ts": ts}
        self.db.save_alert(level, source, message, ts)
        self.client.publish(TOPIC_ALERTS, json.dumps(alert))
        print(f"[ALERT - {level}] ({source}) {message}")

    def _send_relay_command(self, pump_on: bool, fan_on: bool, reason: str):
        if pump_on == self.pump_on and fan_on == self.fan_on and reason != "manual_water_button":
            return
        ts = self._now_iso()
        cmd = {"pump_on": pump_on, "fan_on": fan_on, "reason": reason, "ts": ts}
        self.client.publish(TOPIC_RELAY_CMD, json.dumps(cmd))
        print(f"[RELAY CMD] pump={pump_on}, fan={fan_on} ({reason})")

        if pump_on != self.pump_on:
            self.db.save_relay_event("PUMP", "ON" if pump_on else "OFF", reason, ts)
            self.pump_on = pump_on
        if fan_on != self.fan_on:
            self.db.save_relay_event("FAN", "ON" if fan_on else "OFF", reason, ts)
            self.fan_on = fan_on

    def _handle_controls(self, payload: dict):
        if "max_temp" in payload:
            self.max_temp = float(payload["max_temp"])
        if "min_soil" in payload:
            self.min_soil = float(payload["min_soil"])

        new_manual = bool(payload.get("manual_water", self.manual_water))
        if new_manual and not self.manual_water:
            self.manual_water = True
            self._publish_alert("INFO", "control", "Manual watering activated by operator")
            self._send_relay_command(True, self.fan_on, "manual_water_button")
        elif not new_manual and self.manual_water:
            self.manual_water = False
            self._publish_alert("INFO", "control", "Manual watering deactivated")

        print(f"[DataManager] Thresholds updated -> max_temp={self.max_temp:.1f}C, min_soil={self.min_soil:.1f}%")

    def _handle_relay_status(self, payload: dict):
        self.pump_on = bool(payload.get("pump_on", self.pump_on))
        self.fan_on = bool(payload.get("fan_on", self.fan_on))
        print(f"[DataManager] Relay ACK -> PUMP={'ON' if self.pump_on else 'OFF'}, FAN={'ON' if self.fan_on else 'OFF'}")

    def _handle_telemetry(self, payload: dict):
        temp = float(payload.get("temp", 0.0))
        air_humidity = float(payload.get("air_humidity", 0.0))
        soil_moisture = float(payload.get("soil_moisture", 0.0))
        ts = payload.get("ts", self._now_iso())

        self.db.save_telemetry("zone1", temp, air_humidity, soil_moisture, ts)
        print(f"[TELEMETRY] Temp={temp:.1f}C | AirHum={air_humidity:.1f}% | Soil={soil_moisture:.1f}%")

        desired_fan = False
        if temp >= self.max_temp:
            self._publish_alert("ALARM", "temperature", f"Critical heat: {temp:.1f}C >= max {self.max_temp:.1f}C")
            desired_fan = True
        elif temp >= (self.max_temp - TEMP_WARNING_MARGIN):
            self._publish_alert("WARNING", "temperature", f"High temperature approaching limit: {temp:.1f}C")

        desired_pump = self.manual_water
        if soil_moisture <= self.min_soil:
            self._publish_alert("ALARM", "soil", f"Dry soil: {soil_moisture:.1f}% <= min {self.min_soil:.1f}%")
            desired_pump = True
        elif soil_moisture <= (self.min_soil + SOIL_WARNING_MARGIN):
            self._publish_alert("WARNING", "soil", f"Low soil moisture: {soil_moisture:.1f}%")

        if temp < (self.max_temp - TEMP_WARNING_MARGIN) and soil_moisture > (self.min_soil + SOIL_WARNING_MARGIN) and not self.manual_water:
            self._publish_alert("INFO", "system", f"Optimal conditions (Temp {temp:.1f}C, Soil {soil_moisture:.1f}%)")

        reason = "auto_control"
        if desired_fan and not self.fan_on:
            reason = "auto_overheat"
        elif desired_pump and not self.pump_on:
            reason = "auto_dry_soil"
        self._send_relay_command(desired_pump, desired_fan, reason)

    def run(self):
        print("[DataManager] Starting...")
        self.client.connect(BROKER, PORT, KEEPALIVE)
        try:
            self.client.loop_forever()
        except KeyboardInterrupt:
            print("\n[DataManager] Stopped.")
            self.client.disconnect()


if __name__ == "__main__":
    GreenhouseDataManager().run()
