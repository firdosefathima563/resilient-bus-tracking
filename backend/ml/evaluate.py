"""Evaluate on the test trips.   Run:  python ml/evaluate.py

Part 1: MAE, RMSE and R2 of every trained model.
Part 2: hide part of each test trip (a data gap) and compare
          * RESILIENT: moves the bus along the route and predicts again
          * FROZEN   : keeps showing the last position and the last ETA
"""
import argparse
import json

import joblib
import numpy as np
import pandas as pd

from dataset import (FEATURE_NAMES, TARGET_NAME, arrival_times, build_samples,
                     load_split, local_time, settings)
from app.predictor import Predictor
from app.resilient import estimate
from app.tracking import predict_etas, segment_for
from train_models import scores


def eta_to(stop, distance, speed, now, stops, history, predictor):
    for e in predict_etas(stops, distance, speed, now, history, predictor, settings):
        if e["stop_id"] == stop.id:
            return float(e["eta_seconds"])
    return 0.0  # the tracker believes the bus is already there


def gap_experiment(test_df, stops, geometry, history, predictor, gaps, per_trip, seed=1):
    rng = np.random.default_rng(seed)
    records = []
    for _, trip in test_df.groupby("trip_id", sort=False):
        trip = trip.reset_index(drop=True)
        times = trip.timestamp.to_numpy(float)
        along = trip.distance_along.to_numpy(float)
        arrivals = arrival_times(trip, stops)
        for gap in gaps:
            usable = np.flatnonzero((times + gap <= times[-1]) & (times >= times[0] + 10))
            if len(usable) == 0:
                continue
            for k in rng.choice(usable, min(per_trip, len(usable)), replace=False):
                # Readings after index k are hidden for `gap` seconds.
                last, now = trip.iloc[k], times[k] + gap
                true_pos = float(np.interp(now, times, along))
                target = next((i for i in range(1, len(stops))
                               if np.isfinite(arrivals[i]) and arrivals[i] > now
                               and stops[i].distance > true_pos + settings.arrival_radius_m), None)
                if target is None:
                    continue
                prev, nxt = segment_for(stops, last.distance_along)
                hour = local_time(now).hour
                length = nxt.distance - prev.distance
                v_hist = length / history.travel_time(nxt.id, hour, length)
                est = estimate(last.distance_along, last.speed, v_hist, gap, geometry.length,
                               settings.alpha, settings.tau_seconds,
                               settings.data_lost_after_seconds, settings.offline_after_seconds)
                records.append(dict(
                    gap=gap, confidence=est.confidence,
                    actual=arrivals[target] - now,
                    resilient=eta_to(stops[target], est.distance, est.speed, now,
                                     stops, history, predictor),
                    # frozen: the ETA calculated at the last reading, never updated
                    frozen=eta_to(stops[target], last.distance_along, last.speed, times[k],
                                  stops, history, predictor),
                    pos_resilient=abs(est.distance - true_pos),
                    pos_frozen=abs(last.distance_along - true_pos)))
    return pd.DataFrame(records)


def summarise(result: pd.DataFrame) -> list[dict]:
    """Average errors per gap length, shown on the Model insights page."""
    return [{"gap_s": int(gap), "cases": int(len(g)),
             "confidence": round(float(g.confidence.mean()), 2),
             "eta_mae_resilient": scores(g.actual, g.resilient)["mae"],
             "eta_mae_frozen": scores(g.actual, g.frozen)["mae"],
             "pos_mae_resilient": round(float(g.pos_resilient.mean()), 1),
             "pos_mae_frozen": round(float(g.pos_frozen.mean()), 1)}
            for gap, g in result.groupby("gap")]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gaps", type=int, nargs="+", default=[30, 60, 90, 120, 180])
    parser.add_argument("--per-trip", type=int, default=6)
    args = parser.parse_args()

    geometry, stops, _, test_df, history = load_split()
    all_path = settings.model_path.parent / "all_models.joblib"
    if not (settings.model_path.exists() and all_path.exists()):
        raise SystemExit("No trained models. Run first:  python ml/train_models.py")

    samples = build_samples(test_df, stops, history)
    print(f"\nPART 1: time to next stop on {samples.trip_id.nunique()} unseen trips "
          "(SYNTHETIC data)\n")
    print(f"{'Model':20s}{'MAE (s)':>10s}{'RMSE (s)':>10s}{'R2':>9s}")
    for name, pipe in joblib.load(all_path).items():
        m = scores(samples[TARGET_NAME], pipe.predict(samples[FEATURE_NAMES]))
        print(f"{name:20s}{m['mae']:10.2f}{m['rmse']:10.2f}{m['r2']:9.4f}")

    predictor = Predictor(settings.model_path)
    result = gap_experiment(test_df, stops, geometry, history, predictor,
                            args.gaps, args.per_trip)
    print(f"\nPART 2: data gaps, model = {predictor.model_name}, alpha = {settings.alpha}")
    print("ETA error is to the next stop at the moment the gap ends.\n")
    print(f"{'Gap':>5s} {'Cases':>6s} {'Conf':>6s} | {'Method':10s}{'Pos MAE m':>10s}"
          f"{'ETA MAE s':>11s}{'ETA RMSE s':>11s}{'ETA R2':>9s}")
    for gap, group in result.groupby("gap"):
        for method in ("resilient", "frozen"):
            m = scores(group.actual, group[method])
            print(f"{gap:4d}s {len(group):6d} {group.confidence.mean():6.2f} | {method:10s}"
                  f"{group['pos_' + method].mean():10.1f}{m['mae']:11.2f}{m['rmse']:11.2f}"
                  f"{m['r2']:9.4f}")
        print("-" * 70)
    summary = summarise(result)
    (settings.metrics_path.parent / "gap_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")
    out = settings.metrics_path.parent / "gap_results.csv"
    result.to_csv(out, index=False)
    print(f"Detailed results saved to {out}")


if __name__ == "__main__":
    main()
