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
