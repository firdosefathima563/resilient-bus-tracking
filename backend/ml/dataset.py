"""Shared data steps for training and evaluation.

raw GPS rows -> cleaned rows -> arrival time at every stop -> training samples
The same steps work on synthetic data now and on real data later.
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))  # lets "app..." imports work from this folder

from app.config import settings  # noqa: E402
from app.features import FEATURE_NAMES, TARGET_NAME, build_features  # noqa: E402
from app.geo import RouteGeometry  # noqa: E402
from app.preprocessing import prepare_readings, split_by_trip  # noqa: E402
from app.tracking import History, StopInfo  # noqa: E402

DATA_FILE = BACKEND_DIR / "data" / "synthetic_gps.csv"
ROUTE_FILE = BACKEND_DIR / "data" / "sample_route.json"


def load_route():
    """Sample route as geometry + stops. Here a stop's id is its order number."""
    data = json.loads(ROUTE_FILE.read_text(encoding="utf-8"))
    geometry = RouteGeometry(data.get("path") or [(s["lat"], s["lng"]) for s in data["stops"]])
    stops, previous = [], None
    for seq, s in enumerate(data["stops"], start=1):
        previous = geometry.snap(s["lat"], s["lng"], previous)[0]
        stops.append(StopInfo(seq, s["name"], seq, s["lat"], s["lng"], previous))
    return geometry, stops


def first_time_at(times, distances, target):
    """Time at which the bus first reached `target` metres (interpolated)."""
    furthest = np.maximum.accumulate(distances)  # ignores backward GPS jitter
    i = int(np.searchsorted(furthest, target))
    if i >= len(times):
        return np.nan                      # never got there
    if i == 0:
        return times[0] if distances[0] - target < 50 else np.nan
    f = (target - furthest[i - 1]) / (furthest[i] - furthest[i - 1])
    return times[i - 1] + f * (times[i] - times[i - 1])


def arrival_times(trip: pd.DataFrame, stops) -> list:
    """arrivals[0] = departure from the first stop, arrivals[i] = arrival at stop i."""
    t, d = trip["timestamp"].to_numpy(float), trip["distance_along"].to_numpy(float)
    radius = settings.arrival_radius_m
    targets = [stops[0].distance + radius] + [s.distance - radius for s in stops[1:]]
    return [first_time_at(t, d, x) for x in targets]


def local_time(ts):
    return datetime.fromtimestamp(ts, ZoneInfo(settings.timezone))


def segment_table(df: pd.DataFrame, stops) -> pd.DataFrame:
    """One row per (trip, segment): how long the segment took."""
    rows = []
    for trip_id, trip in df.groupby("trip_id", sort=False):
        arrivals = arrival_times(trip, stops)
        for i in range(1, len(stops)):
            seconds = arrivals[i] - arrivals[i - 1]
            if not np.isfinite(seconds) or seconds <= 0:
                continue
            when = local_time(arrivals[i - 1])
            length = stops[i].distance - stops[i - 1].distance
            rows.append(dict(trip_id=trip_id, bus_id=int(trip["bus_id"].iloc[0]),
                             stop_seq=stops[i].seq, travel_time=seconds, hour=when.hour,
                             weekday=when.weekday(), speed=length / seconds))
    return pd.DataFrame(rows)


def history_from(segments: pd.DataFrame) -> History:
    table: dict = {}
    for (seq, hour), avg in segments.groupby(["stop_seq", "hour"])["travel_time"].mean().items():
        table.setdefault(int(seq), {})[int(hour)] = float(avg)
    return History(table, settings.default_speed_mps)


def build_samples(df: pd.DataFrame, stops, history: History) -> pd.DataFrame:
    """One training row per GPS reading: features -> seconds until the next stop."""
    rows = []
    for trip_id, trip in df.groupby("trip_id", sort=False):
        arrivals = arrival_times(trip, stops)
        for i in range(1, len(stops)):
            start, end = arrivals[i - 1], arrivals[i]
            if not (np.isfinite(start) and np.isfinite(end)):
                continue
            length = stops[i].distance - stops[i - 1].distance
            part = trip[(trip["timestamp"] >= start) & (trip["timestamp"] < end)]
            for r in part.itertuples():
                to_go = stops[i].distance - r.distance_along
                if to_go <= 0:
                    continue
                when = local_time(r.timestamp)
                row = build_features(to_go, r.speed, when.hour, when.weekday(),
                                     history.travel_time(stops[i].id, when.hour, length))
                row[TARGET_NAME] = end - r.timestamp
                row["trip_id"] = trip_id
                rows.append(row)
    return pd.DataFrame(rows, columns=FEATURE_NAMES + [TARGET_NAME, "trip_id"])


def load_split():
    """Read, clean and split the data 80:20 by whole trips.
    The history averages come from TRAINING trips only, so the test is fair."""
    if not DATA_FILE.exists():
        sys.exit("No data found. Run first:  python ml/generate_training_data.py")
    geometry, stops = load_route()
    clean = prepare_readings(pd.read_csv(DATA_FILE), geometry)
    train, test = split_by_trip(clean)
    history = history_from(segment_table(train, stops))
    return geometry, stops, train, test, history
