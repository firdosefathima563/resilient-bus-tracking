"""Loads the best trained model and predicts the time to reach a stop."""
import logging
from pathlib import Path

import joblib
import pandas as pd

from .features import FEATURE_NAMES

log = logging.getLogger(__name__)


class Predictor:
    def __init__(self, model_path: Path | None = None):
        self.pipeline = None
        self.model_name = "fallback (no trained model yet)"
        if model_path and Path(model_path).exists():
            try:
                # Only load model files that you trained yourself.
                bundle = joblib.load(model_path)
                if bundle["feature_names"] != FEATURE_NAMES:
                    raise ValueError("model was trained with different features")
                self.pipeline = bundle["pipeline"]
                self.model_name = bundle["model_name"]
            except Exception:
                log.exception("Could not load model, using the fallback formula")

    @property
    def uses_model(self) -> bool:
        return self.pipeline is not None

    def predict(self, features: dict, segment_length_m: float) -> float:
        """Seconds needed to cover features['distance_to_next_stop']."""
        distance = features["distance_to_next_stop"]
        if distance <= 0:
            return 0.0
        if self.pipeline is not None:
            frame = pd.DataFrame([features], columns=FEATURE_NAMES)
            seconds = float(self.pipeline.predict(frame)[0])
        else:
            # Simple formula: average of "distance / speed" and "usual time".
            by_speed = distance / max(features["current_speed"], 2.0)
            fraction = distance / max(segment_length_m, distance)
            by_history = features["hist_avg_travel_time"] * fraction
            seconds = 0.5 * by_speed + 0.5 * by_history
        # Safety net: a bus cannot arrive faster than about 120 km/h.
        return max(seconds, distance / 33.0)
