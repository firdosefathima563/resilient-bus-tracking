"""Database tables. All times are stored as unix seconds (UTC)."""
import time

from sqlalchemy import (JSON, Boolean, Column, Float, ForeignKey, Integer,
                        String, UniqueConstraint)
from sqlalchemy.orm import relationship

from .database import Base


class Route(Base):
    __tablename__ = "routes"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), unique=True, nullable=False)
    path = Column(JSON, nullable=False)  # [[lat, lng], ...] polyline
    stops = relationship("Stop", back_populates="route", order_by="Stop.seq",
                         cascade="all, delete-orphan")


class Stop(Base):
    __tablename__ = "stops"
    id = Column(Integer, primary_key=True)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    seq = Column(Integer, nullable=False)  # order on the route, starting at 1
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    distance_from_start = Column(Float, nullable=False)  # metres
    route = relationship("Route", back_populates="stops")


class Bus(Base):
    __tablename__ = "buses"
    id = Column(Integer, primary_key=True)
    number = Column(String(40), unique=True, nullable=False)
    pin_hash = Column(String(200), nullable=False)
    route_id = Column(Integer, ForeignKey("routes.id"))
    trip_active = Column(Boolean, default=False, nullable=False)
    trip_started_at = Column(Float)


class Trip(Base):
    """Trip history: one row each time a driver starts a trip."""
    __tablename__ = "trips"
    id = Column(Integer, primary_key=True)
    bus_id = Column(Integer, ForeignKey("buses.id"), nullable=False, index=True)
    route_id = Column(Integer, ForeignKey("routes.id"))
    bus_number = Column(String(40), nullable=False)   # copied, so history survives
    route_name = Column(String(120), nullable=False)  # later edits and deletes
    started_at = Column(Float, nullable=False, index=True)
    ended_at = Column(Float)


class GpsReading(Base):
    __tablename__ = "gps_readings"
    __table_args__ = (UniqueConstraint("bus_id", "timestamp", name="uq_bus_time"),)
    id = Column(Integer, primary_key=True)
    bus_id = Column(Integer, ForeignKey("buses.id"), nullable=False, index=True)
    route_id = Column(Integer, ForeignKey("routes.id"))
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    speed = Column(Float, nullable=False)
    accuracy = Column(Float, nullable=False)
    timestamp = Column(Float, nullable=False, index=True)  # time measured on phone
    received_at = Column(Float, default=time.time, nullable=False)
    distance_along = Column(Float)
    off_route_m = Column(Float)
    is_late = Column(Boolean, default=False, nullable=False)


class HistoricalTrip(Base):
    """One row = one bus travelling the segment that ends at stop_id."""
    __tablename__ = "historical_trips"
    id = Column(Integer, primary_key=True)
    trip_id = Column(String(60), index=True)
    bus_id = Column(Integer, ForeignKey("buses.id"), nullable=False)
    stop_id = Column(Integer, ForeignKey("stops.id"), nullable=False, index=True)
    travel_time = Column(Float, nullable=False)  # seconds
    hour = Column(Integer, nullable=False)
    weekday = Column(Integer, nullable=False)
    speed = Column(Float, nullable=False)        # average m/s on the segment


class PredictionLog(Base):
    __tablename__ = "predictions"
    id = Column(Integer, primary_key=True)
    bus_id = Column(Integer, ForeignKey("buses.id"), nullable=False, index=True)
    stop_id = Column(Integer, ForeignKey("stops.id"), nullable=False)
    created_at = Column(Float, nullable=False, index=True)
    data_type = Column(String(10), nullable=False)
    confidence = Column(Float, nullable=False)
    eta_seconds = Column(Float, nullable=False)
    model_name = Column(String(60), nullable=False)
