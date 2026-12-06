"""Puts a sample route and two buses into an empty database."""
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import hash_pin
from .config import BASE_DIR, settings
from .models import Bus, Route
from .schemas import RouteIn
from .services import create_route


def seed_if_empty(db: Session) -> None:
    if db.scalar(select(Route)):
        return
    data = json.loads((BASE_DIR / "data" / "sample_route.json").read_text(encoding="utf-8"))
    route = create_route(db, RouteIn(**data))
    for number in ("KA-40-F-1001", "KA-40-F-1002"):
        db.add(Bus(number=number, pin_hash=hash_pin(settings.seed_driver_pin),
                   route_id=route.id))
    db.commit()
