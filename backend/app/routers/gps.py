"""Endpoints used by the driver's phone."""
import time

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth import authorised_bus
from ..config import settings
from ..database import get_db
from ..geo import RouteGeometry, haversine
from ..models import GpsReading, Route, Trip
from ..schemas import GpsIn, TripStart, TripStop
from ..validation import is_impossible_jump, quality_problem

router = APIRouter(prefix="/api", tags=["driver"])


def close_trips(db: Session, bus_id: int):
    db.execute(update(Trip).where(Trip.bus_id == bus_id, Trip.ended_at.is_(None))
               .values(ended_at=time.time()))


@router.post("/trips/start")
def start_trip(body: TripStart, x_driver_pin: str | None = Header(default=None),
               db: Session = Depends(get_db)):
    bus = authorised_bus(db, body.bus_id, x_driver_pin)
    route = db.get(Route, body.route_id)
    if route is None:
        raise HTTPException(404, "Route not found")
    # Starting again on the same route (page reloaded) continues the same trip.
    if not (bus.trip_active and bus.route_id == body.route_id):
        close_trips(db, bus.id)
        bus.route_id, bus.trip_active, bus.trip_started_at = body.route_id, True, time.time()
        db.add(Trip(bus_id=bus.id, route_id=route.id, bus_number=bus.number,
                    route_name=route.name, started_at=bus.trip_started_at))
        db.commit()
    return {"ok": True}


@router.post("/trips/stop")
def stop_trip(body: TripStop, x_driver_pin: str | None = Header(default=None),
              db: Session = Depends(get_db)):
    bus = authorised_bus(db, body.bus_id, x_driver_pin)
    bus.trip_active = False
    close_trips(db, bus.id)
    db.commit()
    return {"ok": True}


@router.post("/gps")
def receive_gps(body: GpsIn, x_driver_pin: str | None = Header(default=None),
                db: Session = Depends(get_db)):
    """Validate and store one reading.

    A reading that fails a quality check gets 200 with stored=false, so the
    phone removes it from its retry queue instead of resending it forever.
    """
    bus = authorised_bus(db, body.bus_id, x_driver_pin)
    ts, now = body.timestamp.timestamp(), time.time()

    def rejected(reason):
        return {"stored": False, "reason": reason}

    if ts > now + 60:
        return rejected("timestamp is in the future, check the phone clock")
    if ts < now - 24 * 3600:
        return rejected("reading is older than 24 hours")
    problem = quality_problem(body.lat, body.lng, body.speed, body.accuracy,
                              settings.max_speed_mps, settings.max_accuracy_m)
    if problem:
        return rejected(problem)

    # The reading taken just before this one (by phone time).
    prev = db.scalar(select(GpsReading)
                     .where(GpsReading.bus_id == bus.id, GpsReading.timestamp < ts)
                     .order_by(GpsReading.timestamp.desc()).limit(1))
    if prev and is_impossible_jump(prev.lat, prev.lng, prev.timestamp, body.lat,
                                   body.lng, ts, settings.max_speed_mps, body.accuracy):
        return rejected("impossible jump from the previous position")

    speed = body.speed
    if speed is None:  # some phones give no speed: work it out from two positions
        speed = 0.0
        if prev and 0 < ts - prev.timestamp <= 30:
            moved = haversine(prev.lat, prev.lng, body.lat, body.lng)
            speed = min(moved / (ts - prev.timestamp), settings.max_speed_mps)

    newest = db.scalar(select(func.max(GpsReading.timestamp))
                       .where(GpsReading.bus_id == bus.id))
    reading = GpsReading(bus_id=bus.id, lat=body.lat, lng=body.lng, speed=speed,
                         accuracy=body.accuracy, timestamp=ts,
                         is_late=newest is not None and ts < newest)

    # Snap to the route, unless this is an old queued reading from an earlier trip.
    route = db.get(Route, bus.route_id) if bus.route_id else None
    if route and (bus.trip_started_at is None or ts >= bus.trip_started_at - 30):
        same_trip = prev is not None and prev.route_id == route.id
        hint = prev.distance_along if same_trip else None
        reading.route_id = route.id
        reading.distance_along, reading.off_route_m = RouteGeometry(route.path).snap(
            body.lat, body.lng, hint)

    db.add(reading)
    try:
        db.commit()
    except IntegrityError:  # same bus and timestamp already saved
        db.rollback()
        return rejected("duplicate")
    return {"stored": True, "late": reading.is_late}
