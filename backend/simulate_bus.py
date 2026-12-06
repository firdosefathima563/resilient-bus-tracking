"""Pretends to be the driver's phone, so you can test without driving.

Run (with the server already running):
    python simulate_bus.py
    python simulate_bus.py --dropout-chance 0.1       # more signal losses
    python simulate_bus.py --no-dropout
    python simulate_bus.py --queue                    # upload missed readings later
Press Ctrl+C to end the trip.
"""
import argparse
import os
import random
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

from app.geo import RouteGeometry

load_dotenv(Path(__file__).resolve().parent / ".env")
INTERVAL = 5  # seconds between readings, like the real driver page


def main():
    p = argparse.ArgumentParser(description="Fake driver phone")
    p.add_argument("--server", default="http://127.0.0.1:8000")
    p.add_argument("--bus", type=int, default=1)
    p.add_argument("--route", type=int, default=1)
    p.add_argument("--pin", default=os.getenv("SEED_DRIVER_PIN", "1234"))
    p.add_argument("--speed", type=float, default=30, help="average speed in km/h")
    p.add_argument("--dropout-chance", type=float, default=0.04,
                   help="chance per reading that the signal is lost")
    p.add_argument("--first-dropout", type=int, default=60,
                   help="force one signal loss after this many seconds (0 = off)")
    p.add_argument("--no-dropout", action="store_true")
    p.add_argument("--queue", action="store_true",
                   help="keep readings made during a loss and upload them afterwards")
    args = p.parse_args()

    http = requests.Session()
    http.headers["X-Driver-Pin"] = args.pin
    base = args.server.rstrip("/") + "/api"
    try:
        routes = http.get(f"{base}/routes", timeout=10).json()
        route = next(r for r in routes if r["id"] == args.route)
        stops = http.get(f"{base}/routes/{args.route}/stops", timeout=10).json()
        reply = http.post(f"{base}/trips/start", timeout=10,
                          json={"bus_id": args.bus, "route_id": args.route})
    except requests.ConnectionError:
        sys.exit(f"Cannot reach {args.server}. Is the backend running?")
    except StopIteration:
        sys.exit(f"Route {args.route} does not exist.")
    if not reply.ok:
        sys.exit(f"Could not start the trip: {reply.status_code} {reply.text}")

    geometry = RouteGeometry(route["path"])
    stop_distances = [s["distance_from_start_m"] for s in stops]
    distance, next_stop, wait = 0.0, 1, 0
    lost_until, forced_done, queue = 0.0, args.first_dropout <= 0, []
    began = time.time()
    print(f"Trip started on '{route['name']}' ({geometry.length / 1000:.1f} km)")

    def send(reading):
        try:
            r = http.post(f"{base}/gps", json=reading, timeout=8)
            if r.status_code == 401:
                sys.exit("Wrong PIN.")
            return r.ok, r.json() if r.ok else r.text
        except requests.RequestException as err:
            return False, str(err)

    try:
        tick = time.time()
        while True:
            now = time.time()
            # 1. move the bus
            if wait > 0:
                wait, speed = wait - 1, 0.0
            else:
                speed = max(1.0, random.gauss(args.speed / 3.6, 1.5))
                distance += speed * INTERVAL
                if next_stop < len(stop_distances) and distance >= stop_distances[next_stop]:
                    distance, next_stop = stop_distances[next_stop], next_stop + 1
                    wait = random.randint(1, 4)  # 5 to 20 seconds at the stop
            distance = min(distance, geometry.length)
            lat, lng = geometry.point_at(distance)
            reading = {"bus_id": args.bus, "speed": round(speed, 2),
                       "lat": lat + random.gauss(0, 0.00003),
                       "lng": lng + random.gauss(0, 0.00003),
                       "accuracy": round(random.uniform(4, 18), 1),
                       "timestamp": int(now * 1000)}

            # 2. decide whether the network is down
            if not args.no_dropout and now >= lost_until:
                forced = not forced_done and now - began >= args.first_dropout
                if forced or random.random() < args.dropout_chance:
                    length = random.randint(30, 120)
                    lost_until, forced_done = now + length, True
                    print(f"*** SIGNAL LOST for {length} s (tunnel / no network) ***")

            # 3. send (or not)
            label = f"{distance:7.0f} m  {speed * 3.6:4.0f} km/h"
            if now < lost_until:
                if args.queue:
                    queue.append(reading)
                print(f"{label}  not sent ({lost_until - now:.0f} s of loss left)")
            else:
                while queue:  # oldest first
                    if not send(queue[0])[0]:
                        break
                    queue.pop(0)
                ok, info = send(reading)
                if not ok and args.queue:
                    queue.append(reading)
                print(f"{label}  {'sent' if ok else 'FAILED'} {info}")

            if distance >= geometry.length and now >= lost_until:
                print("Reached the last stop.")
                break
            tick += INTERVAL
            time.sleep(max(0.0, tick - time.time()))
    except KeyboardInterrupt:
        print("\nStopping.")
    finally:
        try:
            http.post(f"{base}/trips/stop", json={"bus_id": args.bus}, timeout=8)
            print("Trip ended.")
        except requests.RequestException:
            print("Could not tell the server that the trip ended.")


if __name__ == "__main__":
    main()
