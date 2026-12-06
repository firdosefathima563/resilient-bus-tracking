"""Public route and stop endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Route

router = APIRouter(prefix="/api", tags=["routes"])


def stop_json(s):
    return {"id": s.id, "name": s.name, "seq": s.seq, "lat": s.lat, "lng": s.lng,
            "distance_from_start_m": round(s.distance_from_start, 1)}


@router.get("/routes")
def list_routes(db: Session = Depends(get_db)):
    return [{"id": r.id, "name": r.name, "path": r.path, "stop_count": len(r.stops)}
            for r in db.scalars(select(Route).order_by(Route.id))]


@router.get("/routes/{route_id}/stops")
def list_stops(route_id: int, db: Session = Depends(get_db)):
    route = db.get(Route, route_id)
    if route is None:
        raise HTTPException(404, "Route not found")
    return [stop_json(s) for s in route.stops]
