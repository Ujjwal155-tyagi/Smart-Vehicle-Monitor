"""
main.py
------------
VehicleGuard backend — Salman's original module (Cloud Backend & Data
Pipeline), rebuilt as a self-contained FastAPI + SQLite service.

Run locally:
    pip install -r requirements.txt
    uvicorn main:app --reload

Interactive API docs (auto-generated): http://127.0.0.1:8000/docs

Endpoints:
    POST /api/readings          <- ESP32 posts a new sensor reading (needs API key)
    GET  /api/readings/latest   <- most recent raw reading for a vehicle
    GET  /api/readings/history  <- recent readings for a vehicle (for charts)
    GET  /api/health-summary    <- computed health score + alerts (what the dashboard shows)
    GET  /api/vehicles          <- list of known vehicles (for future fleet support)
    POST /api/vehicles          <- register a new vehicle
"""

from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import desc

from database import init_db, get_db, Reading, Vehicle
from schemas import ReadingIn, ReadingOut, HealthSummary, VehicleOut
from health_logic import evaluate_health

# ----------------------------------------------------------------------
# Security & reliability: a simple shared API key for device uploads.
# For a real deployment, put this in an environment variable instead of
# hardcoding it, and consider per-vehicle keys for stronger security.
# ----------------------------------------------------------------------
API_KEY = "vehicleguard-esp32-key-change-me"

app = FastAPI(
    title="VehicleGuard API",
    description="Cloud backend & data pipeline for the Smart Vehicle Health project.",
    version="1.0.0",
)

# Allow the dashboard (running on a different port/origin) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this to your dashboard's actual origin in production
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


def verify_api_key(x_api_key: Optional[str] = Header(default=None)):
    """Dependency that protects device-write endpoints."""
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


# ----------------------------------------------------------------------
# Data ingestion (ESP32 -> backend)
# ----------------------------------------------------------------------
@app.post("/api/readings", response_model=ReadingOut, dependencies=[Depends(verify_api_key)])
def create_reading(reading: ReadingIn, db: Session = Depends(get_db)):
    """
    Called by the ESP32 unit on every upload cycle. Handles real-time
    ingestion, timestamping, and secure storage (behind the API key).
    """
    # Ensure the vehicle exists (auto-register on first contact)
    vehicle = db.query(Vehicle).filter(Vehicle.vehicle_id == reading.vehicle_id).first()
    if not vehicle:
        vehicle = Vehicle(vehicle_id=reading.vehicle_id)
        db.add(vehicle)
        db.commit()

    db_reading = Reading(
        vehicle_id=reading.vehicle_id,
        engine_temp=reading.engine_temp,
        battery_voltage=reading.battery_voltage,
        battery_current=reading.battery_current,
        vibration=reading.vibration,
        brake_wear=reading.brake_wear,
        odometer_since_service=reading.odometer_since_service,
        timestamp=datetime.utcnow(),
    )
    db.add(db_reading)
    db.commit()
    db.refresh(db_reading)
    return db_reading


# ----------------------------------------------------------------------
# Data retrieval (backend -> dashboard)
# ----------------------------------------------------------------------
@app.get("/api/readings/latest", response_model=ReadingOut)
def get_latest_reading(vehicle_id: str, db: Session = Depends(get_db)):
    reading = (
        db.query(Reading)
        .filter(Reading.vehicle_id == vehicle_id)
        .order_by(desc(Reading.timestamp))
        .first()
    )
    if not reading:
        raise HTTPException(status_code=404, detail="No readings found for this vehicle")
    return reading


@app.get("/api/readings/history", response_model=List[ReadingOut])
def get_reading_history(
    vehicle_id: str,
    limit: int = Query(default=100, le=1000),
    db: Session = Depends(get_db),
):
    readings = (
        db.query(Reading)
        .filter(Reading.vehicle_id == vehicle_id)
        .order_by(desc(Reading.timestamp))
        .limit(limit)
        .all()
    )
    return list(reversed(readings))  # oldest -> newest, easier for charts


@app.get("/api/health-summary", response_model=HealthSummary)
def get_health_summary(vehicle_id: str, db: Session = Depends(get_db)):
    """
    The main endpoint the dashboard calls. Pulls recent history, runs it
    through the health-scoring logic, and returns a ready-to-display
    summary — score, component statuses, and plain-language alerts.
    """
    readings = (
        db.query(Reading)
        .filter(Reading.vehicle_id == vehicle_id)
        .order_by(desc(Reading.timestamp))
        .limit(50)
        .all()
    )
    if not readings:
        raise HTTPException(status_code=404, detail="No readings found for this vehicle")

    readings = list(reversed(readings))  # oldest -> newest
    history = [
        {
            "engine_temp": r.engine_temp,
            "battery_voltage": r.battery_voltage,
            "battery_current": r.battery_current,
            "vibration": r.vibration,
            "brake_wear": r.brake_wear,
            "odometer_since_service": r.odometer_since_service,
        }
        for r in readings
    ]
    result = evaluate_health(history)
    result["vehicle_id"] = vehicle_id
    result["latest_reading_time"] = readings[-1].timestamp
    return result


# ----------------------------------------------------------------------
# Vehicle management (foundation for the "multiple vehicles / fleet"
# future-scope item)
# ----------------------------------------------------------------------
@app.get("/api/vehicles", response_model=List[VehicleOut])
def list_vehicles(db: Session = Depends(get_db)):
    return db.query(Vehicle).all()


@app.post("/api/vehicles", response_model=VehicleOut)
def register_vehicle(vehicle_id: str, name: str = "", db: Session = Depends(get_db)):
    existing = db.query(Vehicle).filter(Vehicle.vehicle_id == vehicle_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Vehicle already registered")
    vehicle = Vehicle(vehicle_id=vehicle_id, name=name)
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle


@app.get("/")
def root():
    return {"status": "VehicleGuard backend running", "docs": "/docs"}
