"""
train_model.py
------------------
Trains a scikit-learn classifier that predicts the fault_type from raw
sensor readings, matching the synopsis's "lightweight ML models
(scikit-learn) for anomaly detection."

Uses a RandomForestClassifier: robust to noisy sensor data, gives
feature-importance for free (useful to show in your report/viva), and
needs no feature scaling.

Run:
    python generate_dataset.py   # if vehicle_data.csv doesn't exist yet
    python train_model.py
Produces: model.pkl (the trained classifier + label encoder)
"""

import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix

FEATURES = ["engine_temp", "battery_voltage", "battery_current", "vibration", "brake_wear"]


def main():
    df = pd.read_csv("vehicle_data.csv")

    X = df[FEATURES]
    encoder = LabelEncoder()
    y = encoder.fit_transform(df["fault_type"])

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=8,
        random_state=42,
        class_weight="balanced",
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    print("=== Classification report ===")
    print(classification_report(y_test, y_pred, target_names=encoder.classes_))
    print("=== Confusion matrix ===")
    print("Rows = actual, Columns = predicted, order:", list(encoder.classes_))
    print(confusion_matrix(y_test, y_pred))

    print("\n=== Feature importance ===")
    for feat, imp in sorted(zip(FEATURES, model.feature_importances_), key=lambda x: -x[1]):
        print(f"  {feat:22s} {imp:.3f}")

    joblib.dump({"model": model, "encoder": encoder, "features": FEATURES}, "model.pkl")
    print("\nSaved trained model to model.pkl")


if __name__ == "__main__":
    main()
