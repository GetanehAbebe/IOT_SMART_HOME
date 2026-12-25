import json
import os
import sys
import customtkinter as ctk
import paho.mqtt.client as mqtt

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from config import (
    BROKER, PORT, KEEPALIVE,
    TOPIC_TELEMETRY, TOPIC_RELAY_STATUS, TOPIC_ALERTS, TOPIC_RELAY_CMD
)


class SmartGreenhouseGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Smart Greenhouse - Main Dashboard")
        self.geometry("760x540")
        ctk.set_appearance_mode("dark")

        self.pump_on = False
        self.fan_on = False

        ctk.CTkLabel(self, text="🌱 Smart Greenhouse Live Monitor", font=("Arial", 22, "bold")).pack(pady=(15, 10))

        cards_frame = ctk.CTkFrame(self)
        cards_frame.pack(fill="x", padx=20, pady=10)
        cards_frame.columnconfigure((0, 1, 2), weight=1)

        self.temp_val = self._create_card(cards_frame, 0, "Temperature", "-- °C", "#DD6B20")
        self.hum_val = self._create_card(cards_frame, 1, "Air Humidity", "-- %", "#3182CE")
        self.soil_val = self._create_card(cards_frame, 2, "Soil Moisture", "-- %", "#38A169")

        relay_frame = ctk.CTkFrame(self)
        relay_frame.pack(fill="x", padx=20, pady=10)
        relay_frame.columnconfigure((0, 1), weight=1)

        self.pump_btn = ctk.CTkButton(relay_frame, text="Pump: OFF (Click to Toggle)", fg_color="#4A5568", command=self._toggle_pump, height=36)
        self.pump_btn.grid(row=0, column=0, padx=10, pady=10, sticky="ew")

        self.fan_btn = ctk.CTkButton(relay_frame, text="Fan: OFF (Click to Toggle)", fg_color="#4A5568", command=self._toggle_fan, height=36)
        self.fan_btn.grid(row=0, column=1, padx=10, pady=10, sticky="ew")

        ctk.CTkLabel(self, text="System Status & Alerts (Info / Warning / Alarm)", font=("Arial", 14, "bold")).pack(anchor="w", padx=25, pady=(10, 2))
        self.log_box = ctk.CTkTextbox(self, height=230, font=("Consolas", 12))
        self.log_box.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        self.log_box.configure(state="disabled")

        self.log_box._textbox.tag_config("INFO", foreground="#63B3ED")
        self.log_box._textbox.tag_config("WARNING", foreground="#F6AD55")
        self.log_box._textbox.tag_config("ALARM", foreground="#FC8181")

        try:
            self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gh_main_gui")
        except AttributeError:
            self.client = mqtt.Client(client_id="gh_main_gui")

        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.connect(BROKER, PORT, KEEPALIVE)
        self.client.loop_start()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _create_card(self, parent, col, title, initial, color):
        frame = ctk.CTkFrame(parent, fg_color="#2D3748", corner_radius=10)
        frame.grid(row=0, column=col, padx=10, pady=12, sticky="ew")
        ctk.CTkLabel(frame, text=title, font=("Arial", 13)).pack(pady=(10, 2))
        val_lbl = ctk.CTkLabel(frame, text=initial, font=("Arial", 24, "bold"), text_color=color)
        val_lbl.pack(pady=(2, 12))
        return val_lbl

    def on_connect(self, client, userdata, flags, rc, properties=None):
        client.subscribe([(TOPIC_TELEMETRY, 0), (TOPIC_RELAY_STATUS, 0), (TOPIC_ALERTS, 0)])
        self.after(0, lambda: self._append_log("INFO", "SYSTEM", f"Connected to MQTT Broker ({BROKER})"))

    def on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode("utf-8"))
        except json.JSONDecodeError:
            return

        if msg.topic == TOPIC_TELEMETRY:
            self.after(0, lambda: self._update_telemetry(data))
        elif msg.topic == TOPIC_RELAY_STATUS:
            self.after(0, lambda: self._update_relay_status(data))
        elif msg.topic == TOPIC_ALERTS:
            self.after(0, lambda: self._append_log(data.get("level", "INFO"), data.get("source", ""), data.get("message", "")))

    def _update_telemetry(self, data):
        self.temp_val.configure(text=f"{data.get('temp', '--')} °C")
        self.hum_val.configure(text=f"{data.get('air_humidity', '--')} %")
        self.soil_val.configure(text=f"{data.get('soil_moisture', '--')} %")

    def _update_relay_status(self, data):
        self.pump_on = bool(data.get("pump_on", self.pump_on))
        self.fan_on = bool(data.get("fan_on", self.fan_on))
        self.pump_btn.configure(
            text=f"Pump: {'ON' if self.pump_on else 'OFF'} (Click to Toggle)",
            fg_color="#2F855A" if self.pump_on else "#4A5568",
        )
        self.fan_btn.configure(
            text=f"Fan: {'ON' if self.fan_on else 'OFF'} (Click to Toggle)",
            fg_color="#2B6CB0" if self.fan_on else "#4A5568",
        )

    def _toggle_pump(self):
        cmd = {"pump_on": not self.pump_on, "fan_on": self.fan_on, "reason": "gui_manual_override"}
        self.client.publish(TOPIC_RELAY_CMD, json.dumps(cmd))

    def _toggle_fan(self):
        cmd = {"pump_on": self.pump_on, "fan_on": not self.fan_on, "reason": "gui_manual_override"}
        self.client.publish(TOPIC_RELAY_CMD, json.dumps(cmd))

    def _append_log(self, level: str, source: str, message: str):
        self.log_box.configure(state="normal")
        line = f"[{level}] ({source}) {message}\n"
        self.log_box._textbox.insert("end", line, level)
        self.log_box._textbox.see("end")
        self.log_box.configure(state="disabled")

    def _on_close(self):
        self.client.loop_stop()
        self.client.disconnect()
        self.destroy()


if __name__ == "__main__":
    SmartGreenhouseGUI().mainloop()
