"""RESILIENT MODE: what the server does when GPS or internet is lost.

    v_hat    = alpha * v_last + (1 - alpha) * v_hist
    s_hat(t) = s_last + v_hat * dt
    c(dt)    = exp(-dt / tau)

s = distance along the route (metres), dt = seconds since the last reading.
"""
import math
from dataclasses import dataclass


@dataclass
class Estimate:
    data_type: str      # "LIVE" or "ESTIMATED"
    distance: float     # metres along the route
    speed: float        # metres per second
    confidence: float   # 0 to 1
    offline: bool       # gap is so long that the bus is considered offline


def blended_speed(v_last: float, v_hist: float, alpha: float) -> float:
    return alpha * v_last + (1 - alpha) * v_hist


def confidence(gap_seconds: float, tau: float) -> float:
    return math.exp(-max(gap_seconds, 0.0) / tau)


def estimate(s_last, v_last, v_hist, gap_seconds, route_length,
             alpha, tau, lost_after, offline_after) -> Estimate:
    gap = max(gap_seconds, 0.0)
    if gap <= lost_after:
        # Fresh data: trust the measurement completely.
        return Estimate("LIVE", s_last, v_last, 1.0, False)
    v_hat = blended_speed(v_last, v_hist, alpha)
    # After offline_after seconds we stop moving the marker: guessing is pointless.
    s_hat = s_last + v_hat * min(gap, offline_after)
    return Estimate("ESTIMATED", min(s_hat, route_length), v_hat,
                    confidence(gap, tau), gap > offline_after)
