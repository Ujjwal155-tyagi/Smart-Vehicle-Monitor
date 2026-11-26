"""
VehicleGuard — Smart Vehicle Health Dashboard
------------------------------------------------
Python/Streamlit dashboard for the Smart Vehicle Health Monitoring &
Predictive Maintenance System (college major project).

Run locally:
    pip install -r requirements.txt
    streamlit run app.py

This version uses a SIMULATED sensor feed (see sensor_source.py) so you can
demo the dashboard without hardware connected. Once your ESP32 unit is
sending real data (HTTP/MQTT/Firebase), replace `get_reading()` in
sensor_source.py with a function that pulls the latest real reading —
nothing else in this file needs to change.
"""

import time
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sensor_source import get_reading, reset_simulation
from health_logic import evaluate_health

# ----------------------------------------------------------------------
# Page setup
# ----------------------------------------------------------------------
st.set_page_config(
    page_title="VehicleGuard — Vehicle Health Dashboard",
    page_icon="🚗",
    layout="wide",
)

# ----------------------------------------------------------------------
# Session state (in-memory history — resets when the app restarts)
# ----------------------------------------------------------------------
if "history" not in st.session_state:
    st.session_state.history = pd.DataFrame(columns=[
        "time", "engine_temp", "battery_voltage", "battery_current",
        "vibration", "brake_wear", "odometer_since_service",
    ])
if "vehicle_id" not in st.session_state:
    st.session_state.vehicle_id = "MH-01-AB-1234"

# ----------------------------------------------------------------------
# Sidebar controls
# ----------------------------------------------------------------------
with st.sidebar:
    st.title("🚗 VehicleGuard")
    st.caption("Smart Vehicle Health & Predictive Maintenance")

    st.session_state.vehicle_id = st.text_input(
        "Vehicle ID", st.session_state.vehicle_id
    )

    auto_refresh = st.toggle("Auto-refresh (live mode)", value=True)
    refresh_secs = st.slider("Refresh interval (sec)", 1, 10, 3)

    st.divider()
    if st.button("🔄 Reset simulation", use_container_width=True):
        reset_simulation()
        st.session_state.history = st.session_state.history.iloc[0:0]
        st.rerun()

    st.divider()
    st.caption(
        "Currently running on **simulated** sensor data. "
        "Swap `sensor_source.get_reading()` for a real feed from your "
        "ESP32 unit (HTTP / MQTT / Firebase) when hardware is ready."
    )

# ----------------------------------------------------------------------
# Fetch a new reading and append to history
# ----------------------------------------------------------------------
reading = get_reading()
reading["time"] = datetime.now()
st.session_state.history = pd.concat(
    [st.session_state.history, pd.DataFrame([reading])], ignore_index=True
).tail(200)  # keep the last 200 points

history = st.session_state.history
result = evaluate_health(history)

# ----------------------------------------------------------------------
# Header
# ----------------------------------------------------------------------
st.markdown(f"### Vehicle: `{st.session_state.vehicle_id}`")
st.caption(f"Last updated: {reading['time'].strftime('%H:%M:%S')}")

# ----------------------------------------------------------------------
# Top row — health score gauge + status cards
# ----------------------------------------------------------------------
col_gauge, col_status = st.columns([1, 2])

with col_gauge:
    gauge_color = (
        "#2E8B2E" if result["score"] >= 75 else
        "#D4A800" if result["score"] >= 50 else
        "#C0392B"
    )
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=result["score"],
        number={"suffix": "%", "font": {"size": 40}},
        title={"text": "Vehicle Health Score"},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": gauge_color},
            "steps": [
                {"range": [0, 50], "color": "#FADBD8"},
                {"range": [50, 75], "color": "#FCF3CF"},
                {"range": [75, 100], "color": "#D5F5E3"},
            ],
        },
    ))
    fig.update_layout(height=280, margin=dict(l=20, r=20, t=50, b=10))
    st.plotly_chart(fig, use_container_width=True)

with col_status:
    st.markdown("#### Component Status")
    c1, c2, c3 = st.columns(3)

    def status_card(col, label, status, detail):
        icon = {"OK": "🟢", "WARNING": "⚠️", "CRITICAL": "🔴"}[status]
        col.metric(label, f"{icon} {status.title()}", detail)

    status_card(c1, "Battery", result["battery"]["status"], result["battery"]["detail"])
    status_card(c2, "Engine Temperature", result["engine"]["status"], result["engine"]["detail"])
    status_card(c3, "Brake Condition", result["brake"]["status"], result["brake"]["detail"])

    st.progress(
        min(result["service_progress"], 1.0),
        text=f"Service due in {result['km_to_service']:.0f} km "
             f"({result['odometer_since_service']:.0f} km since last service)",
    )

st.divider()

# ----------------------------------------------------------------------
# Alerts / predicted issues
# ----------------------------------------------------------------------
st.markdown("#### ⚠️ Alerts & Predicted Issues")
if result["alerts"]:
    for alert in result["alerts"]:
        st.warning(
            f"**{alert['title']}**  \n"
            f"Risk: {alert['risk']}  \n"
            f"Recommendation: {alert['recommendation']}"
        )
else:
    st.success("No abnormal patterns detected. All systems within normal range.")

st.divider()

# ----------------------------------------------------------------------
# Live parameter trends
# ----------------------------------------------------------------------
st.markdown("#### 📈 Live Sensor Trends")
t1, t2, t3 = st.columns(3)

def trend_chart(col, title, y, y_label, threshold=None, unit=""):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=history["time"], y=history[y], mode="lines", name=y_label,
        line=dict(width=2),
    ))
    if threshold is not None:
        fig.add_hline(y=threshold, line_dash="dash", line_color="red")
    fig.update_layout(
        title=title, height=260, margin=dict(l=10, r=10, t=40, b=10),
        yaxis_title=unit, showlegend=False,
    )
    col.plotly_chart(fig, use_container_width=True)

trend_chart(t1, "Engine Temperature", "engine_temp", "Temp", threshold=100, unit="°C")
trend_chart(t2, "Battery Voltage", "battery_voltage", "Voltage", threshold=11.8, unit="V")
trend_chart(t3, "Vibration Level", "vibration", "Vibration", threshold=3.5, unit="g")

# ----------------------------------------------------------------------
# Auto refresh
# ----------------------------------------------------------------------
if auto_refresh:
    time.sleep(refresh_secs)
    st.rerun()
