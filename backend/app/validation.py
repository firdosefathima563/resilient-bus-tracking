"""Checks applied to every reading, both live (API) and in data preparation."""
from .geo import haversine


def quality_problem(lat, lng, speed, accuracy, max_speed, max_accuracy) -> str | None:
    """Return the reason a reading is unusable, or None if it is fine."""
    if not (-90 <= lat <= 90 and -180 <= lng <= 180) or (lat == 0 and lng == 0):
        return "impossible coordinates"
    if speed is not None and not (0 <= speed <= max_speed):
        return "impossible speed"
    if not (0 < accuracy <= max_accuracy):
        return "poor GPS accuracy"
    return None


def is_impossible_jump(prev_lat, prev_lng, prev_ts, lat, lng, ts,
                       max_speed, accuracy) -> bool:
    """True if the bus would have had to move unrealistically fast.
    Only checked for gaps under 60 s, so one bad point cannot block forever."""
    dt = ts - prev_ts
    if not 0 < dt < 60:
        return False
    moved = haversine(prev_lat, prev_lng, lat, lng) - accuracy
    return moved / dt > max_speed * 1.5
