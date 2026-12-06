"""Shapes of the JSON sent to the API. Pydantic rejects bad input automatically."""
from datetime import datetime

from pydantic import BaseModel, Field


class GpsIn(BaseModel):
    bus_id: int
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    speed: float | None = Field(default=None, ge=0)  # m/s; phones may send null
    accuracy: float = Field(gt=0)                    # metres
    timestamp: datetime                              # ISO text or unix s / ms


class TripStart(BaseModel):
    bus_id: int
    route_id: int


class TripStop(BaseModel):
    bus_id: int


class StopIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class BusIn(BaseModel):
    number: str = Field(min_length=1, max_length=40)
    pin: str = Field(min_length=4, max_length=32)


class BusUpdate(BaseModel):
    number: str = Field(min_length=1, max_length=40)
    pin: str | None = Field(default=None, min_length=4, max_length=32)  # empty = keep


class RouteIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    stops: list[StopIn] = Field(min_length=2, max_length=100)
    # Optional detailed road shape. If empty, straight lines join the stops.
    path: list[tuple[float, float]] | None = Field(default=None, max_length=5000)
