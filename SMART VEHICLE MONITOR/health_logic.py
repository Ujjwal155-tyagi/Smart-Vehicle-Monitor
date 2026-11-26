"""
health_logic.py
------------------
Turns the raw sensor history into:
  * a component-wise status (Battery / Engine / Brake)
  * an overall weighted Vehicle Health Score (0-100%)
  * plain-language alerts with a risk description and recommendation
  * a service-due estimate

This is the "AI / Predictive Analytics Module" described in the synopsis.
It starts as simple threshold rules (as recommended for the prototype
stage) plus a basic trend check for battery degradation. You can later
swap the rule functions below for a trained ML classifier without
changing how the dashboard calls `evaluate_health()`.
"""

SERVICE_INTERVAL_KM = 5000

# Thresholds
ENGINE_TEMP_WARN = 100
ENGINE_TEMP_CRIT = 115

BATTERY_V_WARN = 11.8
BATTERY_V_CRIT = 11.4
BATTERY_CURRENT_WARN = 12

VIBRATION_WARN = 2.5
VIBRATION_CRIT = 3.5

BRAKE_WARN = 70
BRAKE_CRIT = 90


def _score_from_value(value, warn, crit, higher_is_worse=True):
    """Map a raw sensor value to a 0-100 component score."""
    if higher_is_worse:
        if value <= warn:
            return 100
        if value >= crit:
            return 0
        return round(100 * (crit - value) / (crit - warn))
    else:
        if value >= warn:
            return 100
        if value <= crit:
            return 0
        return round(100 * (value - crit) / (warn - crit))


def evaluate_health(history) -> dict:
    # Support both pandas DataFrame and raw list of dicts
    if hasattr(history, "iloc"):
        latest = history.iloc[-1].to_dict()
        history_list = history.to_dict(orient="records")
    elif isinstance(history, list) and len(history) > 0:
        latest = history[-1]
        history_list = history
    else:
        raise ValueError("history must be a non-empty DataFrame or list of dicts")

    alerts = []

    # ---------------- Engine ----------------
    temp = latest["engine_temp"]
    engine_score = _score_from_value(temp, ENGINE_TEMP_WARN, ENGINE_TEMP_CRIT)
    if temp >= ENGINE_TEMP_CRIT:
        engine_status, engine_detail = "CRITICAL", f"{temp:.1f}°C"
        alerts.append({
            "title": "⚠️ Abnormal engine temperature detected",
            "risk": "Cooling-system issue",
            "recommendation": "Inspect coolant level and cooling system immediately.",
        })
    elif temp >= ENGINE_TEMP_WARN:
        engine_status, engine_detail = "WARNING", f"{temp:.1f}°C"
        alerts.append({
            "title": "Engine temperature trending high",
            "risk": "Early sign of cooling-system stress",
            "recommendation": "Monitor closely; check coolant level at next stop.",
        })
    else:
        engine_status, engine_detail = "OK", f"{temp:.1f}°C — Normal"

    # ---------------- Battery ----------------
    voltage = latest["battery_voltage"]
    current = latest["battery_current"]
    battery_score = _score_from_value(
        voltage, BATTERY_V_WARN, BATTERY_V_CRIT, higher_is_worse=False
    )
    if voltage <= BATTERY_V_CRIT or current >= BATTERY_CURRENT_WARN + 5:
        battery_status, battery_detail = "CRITICAL", f"{voltage:.2f} V"
        alerts.append({
            "title": "🔋 Battery health critical",
            "risk": "Imminent battery failure or charging-system fault",
            "recommendation": "Get the battery and alternator/charging circuit tested now.",
        })
    elif voltage <= BATTERY_V_WARN:
        battery_status, battery_detail = "WARNING", f"{voltage:.2f} V"
        # Simple trend check across recent history for a "degradation" style prediction
        if len(history_list) >= 10:
            recent_v = [h["battery_voltage"] for h in history_list[-10:]]
            slope = (recent_v[-1] - recent_v[0]) / len(recent_v)
            if slope < -0.005:
                weeks = max(2, min(12, int(abs((voltage - BATTERY_V_CRIT) / slope) // 7))) if slope != 0 else 4
                alerts.append({
                    "title": "🔋 Battery health declining",
                    "risk": "Gradual battery degradation",
                    "recommendation": f"Estimated replacement window: {weeks//2}-{weeks} weeks. Plan a battery check-up.",
                })
        else:
            alerts.append({
                "title": "🔋 Battery voltage below normal",
                "risk": "Possible battery degradation",
                "recommendation": "Schedule a battery health check soon.",
            })
    else:
        battery_status, battery_detail = "OK", f"{voltage:.2f} V — Healthy"

    # ---------------- Vibration (feeds into overall score + brake context) ----------------
    vib = latest["vibration"]
    vib_score = _score_from_value(vib, VIBRATION_WARN, VIBRATION_CRIT)
    if vib >= VIBRATION_CRIT:
        alerts.append({
            "title": "📳 Abnormal vibration detected",
            "risk": "Possible engine mounting, wheel-balance, or suspension issue",
            "recommendation": "Inspect engine mounts, wheel balancing, and suspension components.",
        })

    # ---------------- Brakes ----------------
    wear = latest["brake_wear"]
    brake_score = _score_from_value(wear, BRAKE_WARN, BRAKE_CRIT)
    if wear >= BRAKE_CRIT:
        brake_status, brake_detail = "CRITICAL", f"{wear:.0f}% worn"
        alerts.append({
            "title": "🛑 Brake pads critically worn",
            "risk": "Reduced braking performance / safety risk",
            "recommendation": "Replace brake pads immediately before further use.",
        })
    elif wear >= BRAKE_WARN:
        brake_status, brake_detail = "WARNING", f"{wear:.0f}% worn"
        alerts.append({
            "title": "🛑 Brake pads wearing down",
            "risk": "Reduced braking margin over time",
            "recommendation": "Plan a brake pad replacement in the next service visit.",
        })
    else:
        brake_status, brake_detail = "OK", f"{wear:.0f}% worn — Healthy"

    # ---------------- Overall weighted score ----------------
    overall = round(
        0.30 * battery_score + 0.30 * engine_score +
        0.20 * vib_score + 0.20 * brake_score
    )

    # ---------------- Service due ----------------
    odometer = latest["odometer_since_service"]
    km_to_service = max(SERVICE_INTERVAL_KM - odometer, 0)
    service_progress = odometer / SERVICE_INTERVAL_KM

    return {
        "score": overall,
        "engine": {"status": engine_status, "detail": engine_detail},
        "battery": {"status": battery_status, "detail": battery_detail},
        "brake": {"status": brake_status, "detail": brake_detail},
        "alerts": alerts,
        "km_to_service": km_to_service,
        "odometer_since_service": odometer,
        "service_progress": service_progress,
    }
