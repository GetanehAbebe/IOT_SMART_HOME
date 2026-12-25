import json
import os
import sys
import customtkinter as ctk
import paho.mqtt.client as mqtt

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from config import BROKER, PORT, KEEPALIVE, TOPIC_RELAY_CMD, TOPIC_RELAY_STATUS


class IrrigationRelayEmulator(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Emulator: Irrigation & Fan Relay")
        self.geometry("340x220")
        ctk.set_appearance_mode("dark")

        self.pump_on = False
        self.fan_on = False

        ctk.CTkLabel(self, text="Relay Actuator Status", font=("Arial", 16, "bold")).pack(pady=(15, 10))

        self.pump_box = ctk.CTkLabel(self, text="WATER PUMP: OFF", font=("Arial", 15, "bold"), fg_color="#4A5568", corner_radius=8, height=45)
        self.pump_box.pack(fill="x", padx=25, pady=8)

        self.fan_box = ctk.CTkLabel(self, text="VENTILATION FAN: OFF", font=("Arial", 15, "bold"), fg_color="#4A5568", corner_radius=8, height=45)
        self.fan_box.pack(fill="x", padx=25, pady=8)

        self.reason_label = ctk.CTkLabel(self, text="Last command: none", font=("Arial", 12))
        self.reason_label.pack(pady=10)

        try:
            self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gh_relay_emu")
        except AttributeError:
            self.client = mqtt.Client(client_id="gh_relay_emu")

        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.connect(BROKER, PORT, KEEPALIVE)
        self.client.loop_start()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def on_connect(self, client, userdata, flags, rc, properties=None):
        print(f"[RelayEmu] Connected to {BROKER}:{PORT}")
        client.subscribe(TOPIC_RELAY_CMD)

    def on_message(self, client, userdata, msg):
        try:
            cmd = json.loads(msg.payload.decode("utf-8"))
        except json.JSONDecodeError:
            return

        self.pump_on = bool(cmd.get("pump_on", self.pump_on))
        self.fan_on = bool(cmd.get("fan_on", self.fan_on))
        reason = cmd.get("reason", "unknown")

        self.after(0, lambda: self._update_ui(reason))

        status = {"pump_on": self.pump_on, "fan_on": self.fan_on}
        self.client.publish(TOPIC_RELAY_STATUS, json.dumps(status))
        print(f"[RelayEmu] Applied command -> {status} ({reason})")

    def _update_ui(self, reason: str):
        self.pump_box.configure(
            text=f"WATER PUMP: {'ON' if self.pump_on else 'OFF'}",
            fg_color="#2F855A" if self.pump_on else "#4A5568",
        )
        self.fan_box.configure(
            text=f"VENTILATION FAN: {'ON' if self.fan_on else 'OFF'}",
            fg_color="#2B6CB0" if self.fan_on else "#4A5568",
        )
        self.reason_label.configure(text=f"Last command: {reason}")

    def _on_close(self):
        self.client.loop_stop()
        self.client.disconnect()
        self.destroy()


if __name__ == "__main__":
    IrrigationRelayEmulator().mainloop()
