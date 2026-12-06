"""Database helpers shared by the routers."""
from fastapi import HTTPException
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from .geo import RouteGeometry
from .models import (Bus, GpsReading, HistoricalTrip, PredictionLog, Route, Stop,
                     Trip)
from .schemas import RouteIn
from .tracking import StopInfo


def build_route(data: RouteIn):
    """Check the input; return (path, stops) with each stop's distance from the start."""
    path = data.path or [(s.lat, s.lng) for s in data.stops]
    if any(not (-90 <= a <= 90 and -180 <= o <= 180) for a, o in path):
        raise HTTPException(422, "The path contains impossible coordinates")
    try:
        geometry = RouteGeometry(path)
    except ValueError as err:
        raise HTTPException(422, str(err))

    stops, previous = [], None
    for seq, s in enumerate(data.stops, start=1):
        along, off = geometry.snap(s.lat, s.lng, previous)
        if off > 200:
            raise HTTPException(422, f"Stop '{s.name}' is more than 200 m from the path")
        if previous is not None and along <= previous:
            raise HTTPException(422, f"Stop '{s.name}' is out of order or repeated")
        previous = along
        stops.append(Stop(name=s.name, seq=seq, lat=s.lat, lng=s.lng,
                          distance_from_start=along))
    return [list(p) for p in geometry.path], stops


def check_name_free(db: Session, name: str, own_id: int | None = None):
    other = db.scalar(select(Route).where(Route.name == name))
    if other and other.id != own_id:
        raise HTTPException(409, "A route with this name already exists")


def create_route(db: Session, data: RouteIn) -> Route:
    check_name_free(db, data.name)
    path, stops = build_route(data)
    route = Route(name=data.name, path=path, stops=stops)
    db.add(route)
    db.commit()
    return route


def get_idle_route(db: Session, route_id: int) -> Route:
    """A route may only be changed when no bus is travelling on it."""
    route = db.get(Route, route_id)
    if route is None:
        raise HTTPException(404, "Route not found")
    if db.scalar(select(Bus).where(Bus.route_id == route_id, Bus.trip_active)):
        raise HTTPException(409, "A bus is running on this route. Stop the trip first.")
    return route


def forget_stop_data(db: Session, route: Route):
    """Travel history belongs to particular stops, so it goes when they do."""
    ids = [s.id for s in route.stops]
    db.execute(delete(HistoricalTrip).where(HistoricalTrip.stop_id.in_(ids)))
    db.execute(delete(PredictionLog).where(PredictionLog.stop_id.in_(ids)))
    db.execute(update(GpsReading).where(GpsReading.route_id == route.id)
               .values(route_id=None, distance_along=None, off_route_m=None))


def update_route(db: Session, route_id: int, data: RouteIn) -> Route:
    route = get_idle_route(db, route_id)
    check_name_free(db, data.name, route.id)
    path, stops = build_route(data)
    old = [(s.name, s.lat, s.lng) for s in route.stops]
    if old == [(s.name, s.lat, s.lng) for s in stops] and path == route.path:
        route.name = data.name  # only renamed: keep the learned travel times
    else:
        forget_stop_data(db, route)
        route.name, route.path, route.stops = data.name, path, stops
    db.commit()
    return route


def delete_route(db: Session, route_id: int):
    route = get_idle_route(db, route_id)
    forget_stop_data(db, route)
    db.execute(update(Bus).where(Bus.route_id == route_id).values(route_id=None))
    db.execute(update(Trip).where(Trip.route_id == route_id).values(route_id=None))
    db.delete(route)
    db.commit()


def stop_infos(route: Route) -> list[StopInfo]:
    return [StopInfo(s.id, s.name, s.seq, s.lat, s.lng, s.distance_from_start)
            for s in route.stops]


def history_table(db: Session, stop_ids: list[int]) -> dict:
    """{stop_id: {hour: average travel time}} from historical_trips."""
    rows = db.execute(
        select(HistoricalTrip.stop_id, HistoricalTrip.hour,
               func.avg(HistoricalTrip.travel_time))
        .where(HistoricalTrip.stop_id.in_(stop_ids))
        .group_by(HistoricalTrip.stop_id, HistoricalTrip.hour))
    table: dict = {}
    for stop_id, hour, avg in rows:
        table.setdefault(stop_id, {})[hour] = float(avg)
    return table
