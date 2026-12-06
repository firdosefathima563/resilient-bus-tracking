"""The model's input features. Training and the live server both use this file,
so the order and meaning of the columns can never get out of step."""

FEATURE_NAMES = [
    "distance_to_next_stop",   # metres
    "current_speed",           # metres per second
    "hour",                    # 0-23, local time
    "weekday",                 # 0 = Monday ... 6 = Sunday
    "hist_avg_travel_time",    # seconds usually taken for this whole segment
]
TARGET_NAME = "time_to_arrival"  # seconds


def build_features(distance_m, speed_mps, hour, weekday, hist_time_s) -> dict:
    values = [distance_m, speed_mps, hour, weekday, hist_time_s]
    return dict(zip(FEATURE_NAMES, (float(v) for v in values)))
