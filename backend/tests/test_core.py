"""Tests for the core logic.  Run:  python -m unittest discover -s tests -v"""
import json
import math
import sys
import time
import unittest

import pandas as pd

from app.config import BASE_DIR, settings
sys.path.insert(0, str(BASE_DIR / "ml"))
from app.geo import RouteGeometry
from app.predictor import Predictor
from app.preprocessing import prepare_readings, split_by_trip
from app.resilient import estimate
from app.tracking import History, LastReading, StopInfo, compute_status

ROUTE = json.loads((BASE_DIR / "data" / "sample_route.json").read_text(encoding="utf-8"))
GEO = RouteGeometry([(s["lat"], s["lng"]) for s in ROUTE["stops"]])
STOPS = [StopInfo(i + 1, s["name"], i + 1, s["lat"], s["lng"],
                  GEO.snap(s["lat"], s["lng"])[0]) for i, s in enumerate(ROUTE["stops"])]


def status_after(gap):
    now = time.time()
    lat, lng = GEO.point_at(1000)
    last = LastReading(lat, lng, 8.0, 10.0, now - gap, 1000.0, 0.0)
    return compute_status(GEO, STOPS, last, History({}, 7.0), Predictor(None), settings, now)


class GeoTests(unittest.TestCase):
    def test_snap_inverts_point_at(self):
        for d in (0, 500, 2500, GEO.length):
            along, off = GEO.snap(*GEO.point_at(d))
            self.assertAlmostEqual(along, d, delta=2)
            self.assertLess(off, 1)

    def test_stops_in_order(self):
        distances = [s.distance for s in STOPS]
        self.assertEqual(distances, sorted(distances))


class ResilientTests(unittest.TestCase):
    def test_formulae(self):
        e = estimate(1000, 10, 5, 60, 10_000, 0.6, 120, 15, 600)
        self.assertEqual(e.data_type, "ESTIMATED")
        self.assertAlmostEqual(e.speed, 8.0)
        self.assertAlmostEqual(e.distance, 1480.0)
        self.assertAlmostEqual(e.confidence, math.exp(-0.5))

    def test_never_passes_route_end(self):
        self.assertEqual(estimate(900, 10, 10, 300, 1000, 0.6, 120, 15, 600).distance, 1000)

    def test_live_then_estimated_then_offline(self):
        live, lost, gone = status_after(3), status_after(60), status_after(900)
        self.assertEqual((live["data_type"], live["confidence"]), ("LIVE", 1.0))
        self.assertEqual(lost["data_type"], "ESTIMATED")
        self.assertGreater(lost["distance_along_m"], live["distance_along_m"])
        self.assertTrue(gone["is_offline"])
        self.assertEqual(gone["upcoming_stops"], [])

    def test_etas_increase(self):
        etas = [s["eta_seconds"] for s in status_after(3)["upcoming_stops"]]
        self.assertTrue(etas)
        self.assertEqual(etas, sorted(etas))


class PreprocessingTests(unittest.TestCase):
    def test_cleaning(self):
        def row(ts, d=100.0, speed=5.0, acc=10.0, trip="t1"):
            lat, lng = GEO.point_at(d)
            return dict(trip_id=trip, bus_id=1, lat=lat, lng=lng, speed=speed,
                        accuracy=acc, timestamp=ts)
        raw = pd.DataFrame([
            row(10), row(20, 150), row(20, 150),      # duplicate
            row(15, 120),                             # late
            row(30, 200, speed=90),                   # impossible speed
            row(40, 250, acc=500),                    # poor accuracy
            row(50, 300),
        ])
        self.assertEqual(list(prepare_readings(raw, GEO)["timestamp"]), [10, 20, 50])

    def test_split_keeps_trips_whole(self):
        df = pd.DataFrame({"trip_id": [f"t{i // 5}" for i in range(100)]})
        train, test = split_by_trip(df)
        self.assertFalse(set(train.trip_id) & set(test.trip_id))
        self.assertEqual(test.trip_id.nunique(), 4)


class SummaryTests(unittest.TestCase):
    def test_gap_summary(self):
        from ml.evaluate import summarise
        rows = pd.DataFrame([dict(gap=30, confidence=0.8, actual=a, resilient=a + 2,
                                  frozen=a + 10, pos_resilient=5.0, pos_frozen=50.0)
                             for a in (20.0, 60.0)])
        (s,) = summarise(rows)
        self.assertEqual((s["gap_s"], s["eta_mae_resilient"], s["eta_mae_frozen"]), (30, 2.0, 10.0))


if __name__ == "__main__":
    unittest.main()
