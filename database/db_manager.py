import os
import sqlite3
from config import DB_PATH


class DatabaseManager:
    def __init__(self, db_path: str = DB_PATH):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self._init_db()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    zone_id TEXT NOT NULL,
                    temperature REAL NOT NULL,
                    air_humidity REAL NOT NULL,
                    soil_moisture REAL NOT NULL,
                    timestamp TEXT NOT NULL
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    level TEXT NOT NULL CHECK(level IN ('INFO', 'WARNING', 'ALARM')),
                    source TEXT NOT NULL,
                    message TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS relay_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device TEXT NOT NULL CHECK(device IN ('PUMP', 'FAN')),
                    state TEXT NOT NULL CHECK(state IN ('ON', 'OFF')),
                    reason TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                )
            ''')
            conn.commit()

    def save_telemetry(self, zone_id: str, temp: float, air_humidity: float, soil_moisture: float, ts: str):
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO telemetry (zone_id, temperature, air_humidity, soil_moisture, timestamp) VALUES (?, ?, ?, ?, ?)",
                (zone_id, temp, air_humidity, soil_moisture, ts),
            )
            conn.commit()

    def save_alert(self, level: str, source: str, message: str, ts: str):
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO alerts (level, source, message, timestamp) VALUES (?, ?, ?, ?)",
                (level, source, message, ts),
            )
            conn.commit()

    def save_relay_event(self, device: str, state: str, reason: str, ts: str):
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO relay_events (device, state, reason, timestamp) VALUES (?, ?, ?, ?)",
                (device, state, reason, ts),
            )
            conn.commit()
