"""Route recommendation tie-breakers per assessment spec."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RouteScoreInput:
    route_id: str
    severe_miles: float
    high_miles: float
    avg_risk: float
    duration_seconds: int
    has_no_travel: bool


def recommend_route(routes: list[RouteScoreInput]) -> str | None:
    if not routes:
        return None
    eligible = [r for r in routes if not r.has_no_travel]
    pool = eligible if eligible else routes
    return min(
        pool,
        key=lambda r: (
            r.severe_miles,
            r.high_miles,
            r.avg_risk,
            r.duration_seconds,
        ),
    ).route_id