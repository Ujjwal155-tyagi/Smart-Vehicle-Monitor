"""
predict.py
------------
The "Interpretation Layer" and "Predictive Maintenance" pieces of
Sachin's module: loads the trained model and turns a raw sensor
reading into a plain-language insight, exactly in the style the
synopsis describes — e.g. instead of "Temperature = 95°C", this
returns "Abnormal engine temperature detected — Risk: Cooling-system
issue — Recommendation: ...".

Usage:
    from predict import predict_fault

    result = predict_fault({
        "engine_temp": 118, "battery_voltage": 11.3,
        "battery_current": 12, "vibration": 1.1, "brake_wear": 40,
    })
    print(result["message"])
"""

# pyrefly: ignore [missing-import]
import joblib
import pandas as pd
from pathlib import Path

MODEL_PATH = Path(__file__).parent / "model.pkl"

# Plain-language templates per predicted fault class. Kept separate from
# the model itself so wording can be tuned without retraining.
INSIGHTS = {
    "normal": {
        "title": "No abnormal pattern detected",
        "risk": "None",
        "recommendation": "All monitored systems are within normal range.",
    },
    "engine_overheat": {
        "title": "Abnormal engine temperature detected",
        "risk": "Cooling-system issue",
        "recommendation": "Inspect coolant level and cooling system.",
    },
    "battery_degradation": {
        "title": "Battery health declining",
        "risk": "Possible battery degradation",
        "recommendation": "Estimated replacement window: 2-4 months. Schedule a battery check-up.",
    },
    "vibration_anomaly": {
        "title": "Abnormal vibration detected",
        "risk": "Possible engine mounting, wheel-balance, or suspension issue",
        "recommendation": "Inspect engine mounts, wheel balancing, and suspension.",
    },
    "brake_wear_critical": {
        "title": "Brake pads critically worn",
        "risk": "Reduced braking performance / safety risk",
        "recommendation": "Replace brake pads as soon as possible.",
    },
}

_bundle = None


def _load():
    global _bundle
    if _bundle is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                "model.pkl not found. Run generate_dataset.py then train_model.py first."
            )
        _bundle = joblib.load(MODEL_PATH)
    return _bundle


def predict_fault(reading: dict) -> dict:
    """
    reading: dict with keys engine_temp, battery_voltage,
    battery_current, vibration, brake_wear.

    Returns: {
        "fault_type": str,          # raw predicted class
        "confidence": float,        # 0-1
        "title": str, "risk": str, "recommendation": str,  # plain language
        "message": str,             # all three combined, ready to display/log
    }
    """
    bundle = _load()
    model, encoder, features = bundle["model"], bundle["encoder"], bundle["features"]

    X = pd.DataFrame([{f: reading[f] for f in features}])
    proba = model.predict_proba(X)[0]
    pred_idx = proba.argmax()
    fault_type = encoder.inverse_transform([pred_idx])[0]
    confidence = float(proba[pred_idx])

    insight = INSIGHTS.get(fault_type, INSIGHTS["normal"])
    message = f"{insight['title']} — Risk: {insight['risk']} — Recommendation: {insight['recommendation']}"

    return {
        "fault_type": fault_type,
        "confidence": round(confidence, 3),
        "title": insight["title"],
        "risk": insight["risk"],
        "recommendation": insight["recommendation"],
        "message": message,
    }


if __name__ == "__main__":
    # Quick manual test
    samples = [
        {"engine_temp": 82, "battery_voltage": 12.4, "battery_current": 5, "vibration": 1.0, "brake_wear": 30},
        {"engine_temp": 122, "battery_voltage": 12.1, "battery_current": 6, "vibration": 1.2, "brake_wear": 35},
        {"engine_temp": 84, "battery_voltage": 11.2, "battery_current": 13, "vibration": 1.1, "brake_wear": 40},
    ]
    for s in samples:
        r = predict_fault(s)
        print(s, "->", r["message"], f"(confidence {r['confidence']})")
