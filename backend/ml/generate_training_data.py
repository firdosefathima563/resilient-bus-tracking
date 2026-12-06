"""************************************************************************
*  SYNTHETIC DATA.  Everything made by this script is INVENTED by a       *
*  simple traffic simulation. It is NOT real bus data. It exists only so  *
*  that the models can be trained and the app tested before real trips    *
*  have been recorded. Say this clearly in your report and viva.          *
************************************************************************

Run:  python ml/generate_training_data.py
Writes data/synthetic_gps.csv and fills the historical_trips table.
"""
import argparse
import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

from dataset import (DATA_FILE, load_route, prepare_readings,
                     segment_table, settings)


def traffic_factor(hour, weekday):
    """Below 1 means slower than normal."""
    factor = 1.0
    if hour in (8, 9, 17, 18):
        factor = 0.62          # rush hour
    elif hour in (10, 16, 19):
        factor = 0.82
    elif hour in (6, 21):
        factor = 1.15          # empty roads
    if weekday >= 5:
        factor *= 1.10         # weekend
    return factor


def simulate_trip(trip_id, bus_id, start, geometry, stops, rng):
    """Move a bus second by second; record a noisy GPS reading every 5 s."""
    factor = traffic_factor(start.hour, start.weekday())
    driver = rng.uniform(0.9, 1.1)
    # Each road segment has its own typical speed (town = slower), in m/s.
    typical = [6.0, 7.0, 10.0, 11.0, 12.0]
    day = [rng.uniform(0.85, 1.15) for _ in stops]  # today's conditions
    t, s, v, next_stop, wait, rows = 0, 0.0, 0.0, 1, rng.randint(0, 20), []
    while next_stop < len(stops) and t < 3 * 3600:
        if t % 5 == 0:
            accuracy = rng.uniform(4, 20)
            noisy = max(0.0, min(geometry.length, s + rng.gauss(0, 4)))
            lat, lng = geometry.point_at(noisy)
            rows.append(dict(trip_id=trip_id, bus_id=bus_id,
                             lat=lat + rng.gauss(0, 0.00002), lng=lng + rng.gauss(0, 0.00002),
                             speed=max(0.0, v + rng.gauss(0, 0.4)) if v > 0 else 0.0,
                             accuracy=accuracy, timestamp=start.timestamp() + t))
        t += 1
        if wait > 0:                      # waiting at a stop or a signal
            wait, v = wait - 1, 0.0
            continue
        i = next_stop - 1
        target = typical[i % len(typical)] * factor * driver * day[i]
        v = max(0.5, min(20.0, v + 0.25 * (target - v) + rng.gauss(0, 0.5)))
        if rng.random() < 0.003 / factor:  # random signal / obstruction
            wait = rng.randint(10, 60)
        s += v
        if s >= stops[next_stop].distance:
            s = stops[next_stop].distance
            next_stop += 1
            wait = int(rng.uniform(10, 35) / max(factor, 0.7))  # passengers board
    # a few readings while standing at the final stop
    lat, lng = geometry.point_at(s)
    for k in range(1, 4):
        rows.append(dict(trip_id=trip_id, bus_id=bus_id, lat=lat, lng=lng, speed=0.0,
                         accuracy=8.0, timestamp=start.timestamp() + t + 5 * k))
    return rows


def add_faults(rows, rng):
    """Insert the faults that real phones produce, so cleaning has work to do."""
    out = []
    for r in rows:
        out.append(r)
        x = rng.random()
        if x < 0.005:
            out.append(dict(r))                                        # duplicate
        elif x < 0.008:
            out.append(dict(r, timestamp=r["timestamp"] + 1, speed=95.0))   # bad speed
        elif x < 0.011:
            out.append(dict(r, timestamp=r["timestamp"] + 2, accuracy=800.0))
        elif x < 0.014:
            out.append(dict(r, timestamp=r["timestamp"] - 22))         # arrives late
    return out


def save_history_to_db(segments, stops):
    """Fill historical_trips so the running server knows usual travel times."""
    try:
        from sqlalchemy import delete, select
        from app.database import Base, SessionLocal, engine
        from app.models import Bus, HistoricalTrip, Route
        from app.seed import seed_if_empty
    except ImportError as err:
        print(f"Database step skipped ({err}). Install requirements.txt and run again.")
        return
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_if_empty(db)
        route = db.scalar(select(Route).order_by(Route.id))
        ids = {s.seq: s.id for s in route.stops}
        bus_ids = [b.id for b in db.scalars(select(Bus).order_by(Bus.id))]
        if len(ids) != len(stops) or not bus_ids:
            print("Database route differs from sample_route.json; history not saved.")
            return
        # replace earlier synthetic rows, keep anything else
        db.execute(delete(HistoricalTrip).where(HistoricalTrip.trip_id.like("synthetic-%")))
        db.add_all(HistoricalTrip(
            trip_id=r.trip_id, bus_id=bus_ids[r.bus_id % len(bus_ids)],
            stop_id=ids[r.stop_seq], travel_time=r.travel_time, hour=r.hour,
            weekday=r.weekday, speed=r.speed) for r in segments.itertuples())
        db.commit()
    print(f"Saved {len(segments)} rows to the historical_trips table.")


def main():
    parser = argparse.ArgumentParser(description="Create SYNTHETIC bus trips.")
    parser.add_argument("--trips", type=int, default=300)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    geometry, stops = load_route()
    first_day = datetime(2026, 9, 1, tzinfo=ZoneInfo(settings.timezone))  # fixed = repeatable
    rows = []
    for n in range(args.trips):
        start = first_day + timedelta(days=rng.randrange(90), hours=rng.randint(6, 21),
                                      minutes=rng.randrange(60))
        trip = simulate_trip(f"synthetic-{n:04d}", n % 2, start, geometry, stops, rng)
        rows.extend(add_faults(trip, rng))
    df = pd.DataFrame(rows)
    DATA_FILE.parent.mkdir(exist_ok=True)
    df.to_csv(DATA_FILE, index=False)
    print(f"Wrote {len(df)} SYNTHETIC readings from {args.trips} trips to {DATA_FILE}")
    segments = segment_table(prepare_readings(df, geometry), stops)
    save_history_to_db(segments, stops)


if __name__ == "__main__":
    main()
