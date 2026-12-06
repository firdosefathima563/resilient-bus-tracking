"""DATA PREPARATION for machine learning (uses pandas).

Input columns: trip_id, bus_id, lat, lng, speed, accuracy, timestamp
(rows are in the order in which the server received them).
"""
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from sklearn.preprocessing import StandardScaler

from .geo import RouteGeometry
from .validation import quality_problem


def drop_invalid(df: pd.DataFrame, max_speed=33.0, max_accuracy=100.0) -> pd.DataFrame:
    """Remove impossible coordinates/speeds and very inaccurate readings."""
    df = df.dropna(subset=["lat", "lng", "speed", "accuracy", "timestamp"])
    good = [
        quality_problem(r.lat, r.lng, r.speed, r.accuracy, max_speed, max_accuracy) is None
        for r in df.itertuples()
    ]
    return df[pd.Series(good, index=df.index, dtype=bool)]


def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop_duplicates(subset=["trip_id", "bus_id", "timestamp"], keep="first")


def drop_late_and_sort(df: pd.DataFrame) -> pd.DataFrame:
    """A reading is 'late' if a newer one from the same trip arrived before it.
    Drop those, then sort by time."""
    newest_so_far = df.groupby(["trip_id", "bus_id"])["timestamp"].cummax()
    on_time = df[df["timestamp"] >= newest_so_far]
    return on_time.sort_values(["trip_id", "bus_id", "timestamp"]).reset_index(drop=True)


def snap_to_route(df: pd.DataFrame, geometry: RouteGeometry,
                  max_off_route=200.0) -> pd.DataFrame:
    """Add 'distance_along' (metres from route start) and drop far-away points."""
    df = df.copy()
    along, off, hints = [], [], {}
    for r in df.itertuples():
        key = (r.trip_id, r.bus_id)
        s, d = geometry.snap(r.lat, r.lng, hints.get(key))
        hints[key] = s
        along.append(s)
        off.append(d)
    df["distance_along"] = along
    df["off_route_m"] = off
    return df[df["off_route_m"] <= max_off_route].reset_index(drop=True)


def prepare_readings(df: pd.DataFrame, geometry: RouteGeometry) -> pd.DataFrame:
    """The full cleaning pipeline, in order."""
    df = drop_invalid(df)
    df = remove_duplicates(df)
    df = drop_late_and_sort(df)
    return snap_to_route(df, geometry)


def split_by_trip(df: pd.DataFrame, test_size=0.2, seed=42):
    """80:20 split of WHOLE trips, so no trip is in both train and test.
    Splitting single rows would leak information and give fake high scores."""
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
    train_idx, test_idx = next(splitter.split(df, groups=df["trip_id"]))
    return df.iloc[train_idx], df.iloc[test_idx]


def make_scaler() -> StandardScaler:
    """Scales numeric features to mean 0 and variance 1. It is placed inside the
    sklearn Pipeline, so it learns from training data only."""
    return StandardScaler()
