"""Geometry helpers: distance on Earth, snapping a GPS point to a route,
and finding the point at a given distance along the route."""
import math

EARTH_RADIUS_M = 6_371_000.0


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two lat/lng points, in metres."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


class RouteGeometry:
    """A route is a polyline: a list of (lat, lng) points in travel order."""

    def __init__(self, path):
        if len(path) < 2:
            raise ValueError("A route needs at least two points")
        self.path = [(float(a), float(b)) for a, b in path]
        # cumulative[i] = distance in metres from the start to point i
        self.cumulative = [0.0]
        for (a1, o1), (a2, o2) in zip(self.path, self.path[1:]):
            self.cumulative.append(self.cumulative[-1] + haversine(a1, o1, a2, o2))
        self.length = self.cumulative[-1]

    def snap(self, lat: float, lng: float, hint: float | None = None):
        """Project a point onto the nearest part of the route.

        Returns (distance_along_route_m, off_route_m).
        `hint` is the previous distance along the route. If the route passes the
        same place twice, we pick the candidate closest to where the bus was.
        """
        candidates = []
        for i in range(len(self.path) - 1):
            (a1, o1), (a2, o2) = self.path[i], self.path[i + 1]
            # Over a short segment the Earth is nearly flat, so convert to x/y metres.
            kx = math.cos(math.radians(a1)) * math.pi / 180 * EARTH_RADIUS_M
            ky = math.pi / 180 * EARTH_RADIUS_M
            bx, by = (o2 - o1) * kx, (a2 - a1) * ky
            px, py = (lng - o1) * kx, (lat - a1) * ky
            seg_sq = bx * bx + by * by
            # t is how far along the segment the closest point is (0 = start, 1 = end)
            t = 0.0 if seg_sq == 0 else max(0.0, min(1.0, (px * bx + py * by) / seg_sq))
            off = math.hypot(px - t * bx, py - t * by)
            seg_len = self.cumulative[i + 1] - self.cumulative[i]
            candidates.append((self.cumulative[i] + t * seg_len, off))
        best_off = min(off for _, off in candidates)
        if hint is None:
            return min(candidates, key=lambda c: c[1])
        near = [c for c in candidates if c[1] <= best_off + 30]
        return min(near, key=lambda c: abs(c[0] - hint))

    def point_at(self, distance: float):
        """Return the (lat, lng) that is `distance` metres from the start."""
        distance = max(0.0, min(distance, self.length))
        for i in range(len(self.path) - 1):
            start, end = self.cumulative[i], self.cumulative[i + 1]
            if distance <= end and end > start:
                f = (distance - start) / (end - start)
                (a1, o1), (a2, o2) = self.path[i], self.path[i + 1]
                return a1 + f * (a2 - a1), o1 + f * (o2 - o1)
        return self.path[-1]
