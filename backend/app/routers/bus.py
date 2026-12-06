"""Endpoints used by passengers."""
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..geo import RouteGeometry
from ..models import Bus, GpsReading, PredictionLog, Route
from ..services import history_table, stop_infos
from ..tracking import History, LastReading, compute_status

router = APIRouter(prefix="/api", tags=["passenger"])
LOG_EVERY_SECONDS = 15  # many passengers poll; do not log every single request


@router.get("/buses")
def list_buses(db: Session = Depends(get_db)):
    return [{"id": b.id, "number": b.number, "route_id": b.route_id,
             "trip_active": b.trip_active}
            for b in db.scalars(select(Bus).order_by(Bus.id))]


@router.get("/bus/{bus_id}/status")
def bus_status(bus_id: int, request: Request, db: Session = Depends(get_db)):
    bus = db.get(Bus, bus_id)
    if bus is None:
        raise HTTPException(404, "Bus not found")
    base = {"bus_id": bus.id, "bus_number": bus.number, "route_id": bus.route_id,
            "trip_active": bus.trip_active}

    route = db.get(Route, bus.route_id) if bus.route_id else None
    last = None
    if route and bus.trip_active:
        last = db.scalar(
            select(GpsReading)
            .where(GpsReading.bus_id == bus.id, GpsReading.route_id == route.id,
                   GpsReading.timestamp >= bus.trip_started_at - 30)
            .order_by(GpsReading.timestamp.desc()).limit(1))

    if last is None:  # no trip, or trip started but nothing received yet
        return {**base, "data_type": "ESTIMATED", "is_offline": True, "off_route": False,
                "message": ("Waiting for the first GPS signal." if bus.trip_active
                            else "This bus is not running a trip right now."),
                "position": None, "distance_along_m": None, "speed_mps": None,
                "speed_kmph": None, "accuracy_m": None,
                "seconds_since_last_reading": None, "confidence": 0.0,
                "eta_source": None, "upcoming_stops": []}

    stops = stop_infos(route)
    history = History(history_table(db, [s.id for s in stops]), settings.default_speed_mps)
    predictor = request.app.state.predictor
    now = time.time()
    status = compute_status(
        RouteGeometry(route.path), stops,
        LastReading(last.lat, last.lng, last.speed, last.accuracy, last.timestamp,
                    last.distance_along, last.off_route_m),
        history, predictor, settings, now)

    # Keep a log of predictions so accuracy can be studied later.
    latest_log = db.scalar(select(func.max(PredictionLog.created_at))
                           .where(PredictionLog.bus_id == bus.id))
    if latest_log is None or now - latest_log >= LOG_EVERY_SECONDS:
        db.add_all(PredictionLog(
            bus_id=bus.id, stop_id=e["stop_id"], created_at=now,
            data_type=status["data_type"], confidence=status["confidence"],
            eta_seconds=e["eta_seconds"], model_name=predictor.model_name)
            for e in status["upcoming_stops"])
        db.commit()
    return {**base, **status}
