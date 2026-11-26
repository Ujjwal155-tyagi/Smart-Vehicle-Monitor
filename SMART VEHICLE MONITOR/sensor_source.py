"""
sensor_source.py
------------------
Provides `get_reading()`, which the dashboard calls once per refresh cycle
to obtain the latest sensor values for one vehicle.

Right now this SIMULATES a realistic reading, including a slow battery
degradation trend and an occasional random vibration/temperature spike,
so the dashboard has something interesting to display.

--- Connecting real hardware later ---
Replace the body of `get_reading()` with code that pulls the most recent
reading from wherever your ESP32 unit is sending data, for example:

  * HTTP:     requests.get("http://<server>/api/latest").json()
  * MQTT:     read the last message from your subscribed topic/broker
  * Firebase: db.reference("/readings/latest").get()

As long as the function still returns a dict with the same keys
(engine_temp, battery_voltage, battery_current, vibration, brake_wear,
odometer_since_service), the rest of the app needs no changes.
"""

import random

_state = {
    "battery_voltage": 12.6,
    "brake_wear": 20.0,          # % worn
    "odometer_since_service": 0.0,  # km since last service
    "tick": 0,
}


def reset_simulation():
    """Reset the simulated vehicle back to a healthy starting state."""
    _state["battery_voltage"] = 12.6
    _state["brake_wear"] = 20.0
    _state["odometer_since_service"] = 0.0
    _state["tick"] = 0


def get_reading() -> dict:
    """Return one simulated sensor reading as a dict."""
    _state["tick"] += 1

    # --- Engine temperature: normal ~75-90C, occasional spike ---
    engine_temp = random.uniform(75, 90)
    if random.random() < 0.06:  # ~6% chance of a temperature spike
        engine_temp += random.uniform(15, 35)

    # --- Battery: slow degradation over time + small noise ---
    _state["battery_voltage"] -= random.uniform(0.0, 0.01)  # slow drift down
    battery_voltage = _state["battery_voltage"] + random.uniform(-0.1, 0.1)
    battery_current = random.uniform(2, 8)
    if random.random() < 0.04:
        battery_current += random.uniform(5, 15)  # abnormal draw

    # --- Vibration: normal low level, occasional spike ---
    vibration = random.uniform(0.5, 1.8)
    if random.random() < 0.05:
        vibration += random.uniform(2, 4)

    # --- Brake wear: increases slowly with simulated distance ---
    _state["brake_wear"] += random.uniform(0.02, 0.08)
    _state["brake_wear"] = min(_state["brake_wear"], 100)

    # --- Odometer since last service ---
    _state["odometer_since_service"] += random.uniform(1, 4)

    return {
        "engine_temp": round(engine_temp, 1),
        "battery_voltage": round(battery_voltage, 2),
        "battery_current": round(battery_current, 2),
        "vibration": round(vibration, 2),
        "brake_wear": round(_state["brake_wear"], 1),
        "odometer_since_service": round(_state["odometer_since_service"], 1),
    }
