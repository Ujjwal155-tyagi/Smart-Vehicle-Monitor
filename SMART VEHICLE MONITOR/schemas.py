"""
schemas.py
------------
Pydantic models defining the shape of API requests and responses.
FastAPI uses these to validate incoming data and auto-generate docs.
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional


class ReadingIn(BaseModel):
    """What the ESP32 unit sends on each upload."""
    vehicle_id: str
    engine_temp: float = Field(..., description="Degrees Celsius")
    battery_voltage: float = Field(..., description="Volts")
    battery_current: float = Field(..., description="Amps")
    vibration: float = Field(..., description="Vibration level (g)")
    brake_wear: float = Field(..., description="Percent worn, 0-100")
    odometer_since_service: float = Field(..., description="Km since last service")


class ReadingOut(ReadingIn):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True


class ComponentStatus(BaseModel):
    status: str
    detail: str


class Alert(BaseModel):
    title: str
    risk: str
    recommendation: str


class HealthSummary(BaseModel):
    vehicle_id: str
    score: int
    engine: ComponentStatus
    battery: ComponentStatus
    brake: ComponentStatus
    alerts: List[Alert]
    km_to_service: float
    odometer_since_service: float
    service_progress: float
    latest_reading_time: Optional[datetime] = None


class VehicleOut(BaseModel):
    vehicle_id: str
    name: str
    created_at: datetime

    class Config:
        from_attributes = True
