# VehicleGuard Dashboard (Python / Streamlit)

A working prototype of the "Mobile/Web Dashboard" module from the project
synopsis — built with **Streamlit** so it runs as a normal Python script,
no frontend framework needed.

## What it does
- Shows a live **Vehicle Health Score** gauge (0–100%)
- Shows **Battery / Engine / Brake** status cards
- Runs **rule-based fault detection** and prints plain-language alerts
  + recommendations (e.g. "Abnormal engine temperature — Risk: Cooling-
  system issue")
- Tracks a simple **battery-degradation trend** and predicts a rough
  replacement window
- Shows a **service-due progress bar**
- Plots **live trend charts** for temperature, voltage, and vibration

Right now it runs on **simulated** sensor data (`sensor_source.py`) so
you can demo it immediately without hardware.

## Setup
```bash
pip install -r requirements.txt
streamlit run app.py
```
It opens automatically in your browser at `http://localhost:8501`.

## File structure
| File | Purpose |
|---|---|
| `app.py` | The Streamlit UI — layout, gauge, cards, charts |
| `health_logic.py` | Health-score calculation + threshold-based fault rules (the "AI module") |
| `sensor_source.py` | Data source — currently simulated, swap for real hardware here |
| `requirements.txt` | Python dependencies |

## Connecting your real ESP32 hardware later
You only need to change **one function**: `get_reading()` in
`sensor_source.py`. It must keep returning a dict with these keys:

```python
{
    "engine_temp": float,          # °C
    "battery_voltage": float,      # V
    "battery_current": float,      # A
    "vibration": float,            # g (or your sensor's unit)
    "brake_wear": float,           # % worn (0-100)
    "odometer_since_service": float,  # km
}
```

Depending on how your ESP32 sends data to the cloud, replace the body with
something like:

**If your ESP32 posts to a small Flask/FastAPI server:**
```python
import requests
def get_reading():
    return requests.get("http://<your-server>/api/latest").json()
```

**If you're using Firebase Realtime Database:**
```python
import firebase_admin
from firebase_admin import db
def get_reading():
    return db.reference("/readings/latest").get()
```

**If you're using MQTT (e.g. via `paho-mqtt`):**
Keep a background subscriber updating a shared variable, and have
`get_reading()` return the latest received message.

Nothing else in `app.py` or `health_logic.py` needs to change — they just
consume whatever `get_reading()` returns.

## Tuning the fault-detection thresholds
All thresholds (engine temp, battery voltage, vibration, brake wear) are
defined as constants at the top of `health_logic.py` — adjust them to
match your real sensors' calibrated ranges once hardware is connected.

## Upgrading to a real ML model later
`health_logic.py` currently uses threshold rules plus a simple slope
check for battery trend — matching the synopsis's plan to "start with
sensor thresholds + a simple ML model." When you're ready, train a
classifier (e.g. `scikit-learn`) on logged historical readings and swap
it in for the rule-based checks, keeping the same `evaluate_health()`
return shape so `app.py` doesn't need changes.

## Deploying for your presentation
For your project demo/viva, the easiest options are:
- Run locally and share your screen (`streamlit run app.py`)
- Deploy free on **Streamlit Community Cloud** (push this folder to a
  GitHub repo, connect it at share.streamlit.io) so you have a live link
