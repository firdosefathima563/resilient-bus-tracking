"""Builds the passenger status: position, LIVE/ESTIMATED label and ETAs.
This file has no database code, which makes it easy to test."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .config import Settings
from .features import build_features
from .geo import RouteGeometry
from .predictor import Predictor
from .resilient import estimate


@dataclass
class StopInfo:
    id: int
    name: str
    seq: int
    lat: float
    lng: float
    distance: float  # metres from the start of the route


@dataclass
class LastReading:
    lat: float
    lng: float
    speed: float
    accuracy: float
    timestamp: float       # unix seconds
    distance_along: float
    off_route_m: float


class History:
    """Usual travel time of the segment that ENDS at each stop.
    table = {stop_id: {hour: average_seconds}}"""

    def __init__(self, table: dict, default_speed: float):
        self.table = table
        self.default_speed = default_speed

    def travel_time(self, stop_id: int, hour: int, segment_length: float) -> float:
        hours = self.table.get(stop_id)
        if not hours:
            return segment_length / self.default_speed
        if hour in hours:
            return hours[hour]
        return sum(hours.values()) / len(hours)


def segment_for(stops: list[StopInfo], distance: float):
    """The segment (previous stop -> next stop) that contains `distance`."""
    for prev, nxt in zip(stops, stops[1:]):
        if distance < nxt.distance:
            return prev, nxt
    return stops[-2], stops[-1]


def predict_etas(stops, distance, speed, now, history: History,
                 predictor: Predictor, cfg: Settings) -> list[dict]:
    """ETA to every upcoming stop = time to the next stop + each later segment."""
    local_now = datetime.fromtimestamp(now, ZoneInfo(cfg.timezone))
    results, elapsed, is_next = [], 0.0, True
    for i in range(1, len(stops)):
        stop, prev = stops[i], stops[i - 1]
        if stop.distance <= distance + cfg.arrival_radius_m:
            continue  # already passed or reached
        seg_len = max(stop.distance - prev.distance, 1.0)
        when = local_now + timedelta(seconds=elapsed)  # when this segment starts
        hist_time = history.travel_time(stop.id, when.hour, seg_len)
        if is_next:
            todo, seg_speed = stop.distance - distance, speed
            is_next = False
        else:
            todo, seg_speed = seg_len, seg_len / max(hist_time, 1.0)
        features = build_features(todo, seg_speed, when.hour, when.weekday(), hist_time)
        elapsed += predictor.predict(features, seg_len)
        results.append({
            "stop_id": stop.id,
            "name": stop.name,
            "seq": stop.seq,
            "distance_remaining_m": round(stop.distance - distance, 1),
            "eta_seconds": round(elapsed),
            "eta_minutes": round(elapsed / 60, 1),
        })
    return results


def compute_status(geometry: RouteGeometry, stops: list[StopInfo],
                   last: LastReading, history: History, predictor: Predictor,
                   cfg: Settings, now: float) -> dict:
    gap = max(now - last.timestamp, 0.0)
    prev, nxt = segment_for(stops, last.distance_along)
    seg_len = max(nxt.distance - prev.distance, 1.0)
    hour = datetime.fromtimestamp(now, ZoneInfo(cfg.timezone)).hour
    v_hist = seg_len / max(history.travel_time(nxt.id, hour, seg_len), 1.0)

    est = estimate(last.distance_along, last.speed, v_hist, gap, geometry.length,
                   cfg.alpha, cfg.tau_seconds, cfg.data_lost_after_seconds,
                   cfg.offline_after_seconds)

    off_route = last.off_route_m > cfg.max_off_route_m
    if est.data_type == "LIVE":
        lat, lng = last.lat, last.lng
        # Draw on the road when the GPS is close to it; otherwise show the truth.
        if not off_route:
            lat, lng = geometry.point_at(est.distance)
    else:
        lat, lng = geometry.point_at(est.distance)

    etas = [] if est.offline else predict_etas(
        stops, est.distance, est.speed, now, history, predictor, cfg)

    if est.offline:
        message = "The bus is offline. Showing its last estimated position."
    elif est.data_type == "ESTIMATED":
        message = "Signal lost. Position and arrival times are estimates."
    elif off_route:
        message = "The bus appears to be off its usual route."
    else:
        message = "Live tracking."

    return {
        "data_type": est.data_type,
        "is_offline": est.offline,
        "off_route": off_route,
        "message": message,
        "position": {"lat": round(lat, 6), "lng": round(lng, 6)},
        "distance_along_m": round(est.distance, 1),
        "speed_mps": round(est.speed, 2),
        "speed_kmph": round(est.speed * 3.6, 1),
        "accuracy_m": last.accuracy,
        "seconds_since_last_reading": round(gap),
        "confidence": round(est.confidence, 3),
        "eta_source": predictor.model_name,
        "upcoming_stops": etas,
    }
