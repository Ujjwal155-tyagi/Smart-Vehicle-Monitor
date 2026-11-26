"""
generate_dataset.py
----------------------
Creates a labeled synthetic dataset of vehicle sensor readings for
training the fault-prediction classifier.

Why synthetic data: at the prototype stage you don't have months of
real breakdown history to learn from (neither did the synopsis assume
you would — it explicitly says "start with sensor thresholds + a
simple ML model"). This generator creates readings that follow the
same physical logic as the threshold rules, but with realistic noise
and overlap between classes, so the classifier has to actually learn
patterns rather than just re-deriving the thresholds.

Once real historical data starts accumulating from the deployed
hardware (via the backend's database), you should retrain on that
instead — see the "Model Refinement" section in the README.

Run:
    python generate_dataset.py
Produces: vehicle_data.csv
"""

import numpy as np
import pandas as pd

np.random.seed(42)
N_PER_CLASS = 600


def make_normal(n):
    return pd.DataFrame({
        "engine_temp": np.random.normal(82, 5, n).clip(65, 98),
        "battery_voltage": np.random.normal(12.4, 0.25, n).clip(11.9, 13.0),
        "battery_current": np.random.normal(5, 1.5, n).clip(1, 10),
        "vibration": np.random.normal(1.1, 0.4, n).clip(0.2, 2.2),
        "brake_wear": np.random.uniform(5, 60, n),
        "fault_type": "normal",
    })


def make_engine_overheat(n):
    return pd.DataFrame({
        "engine_temp": np.random.normal(118, 8, n).clip(102, 145),
        "battery_voltage": np.random.normal(12.2, 0.3, n).clip(11.5, 13.0),
        "battery_current": np.random.normal(6, 2, n).clip(1, 14),
        "vibration": np.random.normal(1.3, 0.5, n).clip(0.2, 2.8),
        "brake_wear": np.random.uniform(5, 70, n),
        "fault_type": "engine_overheat",
    })


def make_battery_degradation(n):
    return pd.DataFrame({
        "engine_temp": np.random.normal(83, 6, n).clip(65, 100),
        "battery_voltage": np.random.normal(11.3, 0.35, n).clip(10.2, 11.9),
        "battery_current": np.random.normal(11, 3, n).clip(4, 22),
        "vibration": np.random.normal(1.1, 0.4, n).clip(0.2, 2.2),
        "brake_wear": np.random.uniform(5, 70, n),
        "fault_type": "battery_degradation",
    })


def make_vibration_anomaly(n):
    return pd.DataFrame({
        "engine_temp": np.random.normal(87, 7, n).clip(65, 105),
        "battery_voltage": np.random.normal(12.3, 0.3, n).clip(11.6, 13.0),
        "battery_current": np.random.normal(5.5, 1.8, n).clip(1, 12),
        "vibration": np.random.normal(4.0, 0.8, n).clip(2.6, 6.5),
        "brake_wear": np.random.uniform(5, 70, n),
        "fault_type": "vibration_anomaly",
    })


def make_brake_wear_critical(n):
    return pd.DataFrame({
        "engine_temp": np.random.normal(84, 6, n).clip(65, 100),
        "battery_voltage": np.random.normal(12.3, 0.3, n).clip(11.6, 13.0),
        "battery_current": np.random.normal(5.2, 1.6, n).clip(1, 11),
        "vibration": np.random.normal(1.2, 0.5, n).clip(0.2, 2.5),
        "brake_wear": np.random.uniform(88, 100, n),
        "fault_type": "brake_wear_critical",
    })


def main():
    df = pd.concat([
        make_normal(N_PER_CLASS),
        make_engine_overheat(N_PER_CLASS),
        make_battery_degradation(N_PER_CLASS),
        make_vibration_anomaly(N_PER_CLASS),
        make_brake_wear_critical(N_PER_CLASS),
    ], ignore_index=True)

    df = df.sample(frac=1, random_state=42).reset_index(drop=True)  # shuffle
    df.to_csv("vehicle_data.csv", index=False)
    print(f"Wrote {len(df)} rows to vehicle_data.csv")
    print(df["fault_type"].value_counts())


if __name__ == "__main__":
    main()
