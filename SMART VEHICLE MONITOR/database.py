"""
database.py
------------
SQLAlchemy models and session setup. Uses SQLite by default (a single
file, vehicle_health.db, created automatically) — no external database
server needed, which makes this easy to run and demo on any laptop.

To move to a real cloud Postgres/MySQL later (e.g. on Render/Railway),
you only need to change DATABASE_URL below.
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base
from datetime import datetime

DATABASE_URL = "sqlite:///./vehicle_health.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Vehicle(Base):
    __tablename__ = "vehicles"

    vehicle_id = Column(String, primary_key=True, index=True)
    name = Column(String, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    last_service_odometer = Column(Float, default=0.0)


class Reading(Base):
    __tablename__ = "readings"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(String, index=True)
    engine_temp = Column(Float)
    battery_voltage = Column(Float)
    battery_current = Column(Float)
    vibration = Column(Float)
    brake_wear = Column(Float)
    odometer_since_service = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
