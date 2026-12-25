import json
import os
import sys
import customtkinter as ctk
import paho.mqtt.client as mqtt

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from config import BROKER, PORT, KEEPALIVE, TOPIC_CONTROLS, DEFAULT_MAX_TEMP, DEFAULT_MIN_SOIL


class ControlPanelEmulator(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Emulator: Control Panel (Knob & Button)")
        self.geometry("360x280")
        ctk.set_appearance_mode("dark")

        self.manual_water = False

        try:
            self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gh_control_emu")
        except AttributeError:
            self.client = mqtt.Client(client_id="gh_control_emu")
        self.client.connect(BROKER, PORT, KEEPALIVE)
        self.client.loop_start()

        self.temp_label = ctk.CTkLabel(self, text=f"Max Temp Threshold: {DEFAULT_MAX_TEMP:.1f} °C", font=("Arial", 14, "bold"))
        self.temp_label.pack(pady=(20, 5))
        self.temp_slider = ctk.CTkSlider(self, from_=20, to=40, command=self._on_temp_change)
        self.temp_slider.set(DEFAULT_MAX_TEMP)
        self.temp_slider.pack(fill="x", padx=30)

        self.soil_label = ctk.CTkLabel(self, text=f"Min Soil Moisture: {DEFAULT_MIN_SOIL:.1f} %", font=("Arial", 14, "bold"))
        self.soil_label.pack(pady=(20, 5))
        self.soil_slider = ctk.CTkSlider(self, from_=15, to=70, command=self._on_soil_change)
        self.soil_slider.set(DEFAULT_MIN_SOIL)
        self.soil_slider.pack(fill="x", padx=30)

        self.water_btn = ctk.CTkButton(
            self, text="Manual Watering: OFF", fg_color="#2B6CB0",
            command=self._toggle_manual_water, height=40
        )
        self.water_btn.pack(pady=30, padx=30, fill="x")

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _publish_controls(self):
        payload = {
            "max_temp": round(self.temp_slider.get(), 1),
            "min_soil": round(self.soil_slider.get(), 1),
            "manual_water": self.manual_water,
        }
        self.client.publish(TOPIC_CONTROLS, json.dumps(payload))
        print(f"[ControlEmu] Sent -> {payload}")

    def _on_temp_change(self, val):
        self.temp_label.configure(text=f"Max Temp Threshold: {val:.1f} °C")
        self._publish_controls()

    def _on_soil_change(self, val):
        self.soil_label.configure(text=f"Min Soil Moisture: {val:.1f} %")
        self._publish_controls()

    def _toggle_manual_water(self):
        self.manual_water = not self.manual_water
        if self.manual_water:
            self.water_btn.configure(text="Manual Watering: ON", fg_color="#2F855A")
        else:
            self.water_btn.configure(text="Manual Watering: OFF", fg_color="#2B6CB0")
        self._publish_controls()

    def _on_close(self):
        self.client.loop_stop()
        self.client.disconnect()
        self.destroy()


if __name__ == "__main__":
    ControlPanelEmulator().mainloop()
