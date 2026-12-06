"""Admin dashboard endpoints. Every one needs the X-Admin-Token header."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..auth import hash_pin, require_admin
from ..database import get_db
from ..models import Bus, GpsReading, HistoricalTrip, PredictionLog, Trip
from ..schemas import BusIn, BusUpdate, RouteIn
from ..services import create_route, delete_route, update_route
from .routes import stop_json

router = APIRouter(prefix="/api/admin", tags=["admin"],
                   dependencies=[Depends(require_admin)])


def route_json(route):
    return {"id": route.id, "name": route.name,
            "stops": [stop_json(s) for s in route.stops]}


@router.get("/check")
def check_token():
    """Lets the dashboard test the token before showing anything."""
    return {"ok": True}


@router.post("/routes", status_code=201)
def add_route(body: RouteIn, db: Session = Depends(get_db)):
    return route_json(create_route(db, body))


@router.put("/routes/{route_id}")
def edit_route(route_id: int, body: RouteIn, db: Session = Depends(get_db)):
    return route_json(update_route(db, route_id, body))


@router.delete("/routes/{route_id}")
def remove_route(route_id: int, db: Session = Depends(get_db)):
    delete_route(db, route_id)
    return {"ok": True}


def check_number_free(db: Session, number: str, own_id: int | None = None):
    other = db.scalar(select(Bus).where(Bus.number == number))
    if other and other.id != own_id:
        raise HTTPException(409, "A bus with this number already exists")


def idle_bus(db: Session, bus_id: int) -> Bus:
    bus = db.get(Bus, bus_id)
    if bus is None:
        raise HTTPException(404, "Bus not found")
    if bus.trip_active:
        raise HTTPException(409, "This bus is running a trip. Stop the trip first.")
    return bus


@router.post("/buses", status_code=201)
def add_bus(body: BusIn, db: Session = Depends(get_db)):
    check_number_free(db, body.number)
    bus = Bus(number=body.number, pin_hash=hash_pin(body.pin))
    db.add(bus)
    db.commit()
    return {"id": bus.id, "number": bus.number}


@router.put("/buses/{bus_id}")
def edit_bus(bus_id: int, body: BusUpdate, db: Session = Depends(get_db)):
    bus = idle_bus(db, bus_id)
    check_number_free(db, body.number, bus.id)
    bus.number = body.number
    if body.pin:
        bus.pin_hash = hash_pin(body.pin)
    db.commit()
    return {"id": bus.id, "number": bus.number}


@router.delete("/buses/{bus_id}")
def remove_bus(bus_id: int, db: Session = Depends(get_db)):
    bus = idle_bus(db, bus_id)
    for table in (GpsReading, HistoricalTrip, PredictionLog, Trip):
        db.execute(delete(table).where(table.bus_id == bus.id))
    db.delete(bus)
    db.commit()
    return {"ok": True}


@router.get("/trips")
def trip_history(limit: int = 50, db: Session = Depends(get_db)):
    trips = db.scalars(select(Trip).order_by(Trip.started_at.desc())
                       .limit(max(1, min(limit, 200))))
    result = []
    for t in trips:
        query = select(func.count(GpsReading.id), func.avg(GpsReading.speed)).where(
            GpsReading.bus_id == t.bus_id, GpsReading.timestamp >= t.started_at - 30)
        if t.ended_at:
            query = query.where(GpsReading.timestamp <= t.ended_at + 30)
        count, speed = db.execute(query).one()
        result.append({"id": t.id, "bus_number": t.bus_number, "route_name": t.route_name,
                       "started_at": t.started_at, "ended_at": t.ended_at,
                       "readings": count,
                       "avg_speed_kmph": None if speed is None else round(speed * 3.6, 1)})
    return result
