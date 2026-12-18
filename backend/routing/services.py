"""Orchestrate routing, weather, risk, and recommendation."""

from __future__ import annotations

from datetime import timedelta

from routing.geometry import sample_checkpoints
from routing.heatmap import build_heatmap_grid
from routing.mapbox_client import geocode, get_routes
from routing.recommend import RouteScoreInput, recommend_route
from routing.risk import RiskLevel, aggregate_route_risk, checkpoint_risk
from routing import weather as weather_module
from routing.weather import _parse_time, readings_batch


def plan_trip(
    origin: str,
    destination: str,
    departure_time: str,
    load_weight_lb: float,
) -> dict:
    weather_module._cache.clear()
    origin_ll = geocode(origin)
    dest_ll = geocode(destination)
    routes_raw = get_routes(origin_ll, dest_ll, departure_time)
    departure = _parse_time(departure_time)

    routes_out = []
    score_inputs: list[RouteScoreInput] = []

    for route in routes_raw:
        checkpoints_pts = sample_checkpoints(route.coordinates, route.duration_seconds)
        weather_points = [
            (pt.lat, pt.lng, (departure + timedelta(seconds=pt.duration_seconds)).isoformat())
            for pt in checkpoints_pts
        ]
        readings = readings_batch(weather_points)

        ck_out = []
        risks: list[RiskLevel] = []
        segment_miles: list[float] = []

        for i, (pt, reading) in enumerate(zip(checkpoints_pts, readings, strict=True)):
            risk = checkpoint_risk(reading, load_weight_lb)
            risks.append(risk)
            if i < len(checkpoints_pts) - 1:
                seg = checkpoints_pts[i + 1].distance_miles - pt.distance_miles
            else:
                seg = 0.0
            segment_miles.append(max(seg, 0.0))
            eta = (departure + timedelta(seconds=pt.duration_seconds)).isoformat()
            ck_out.append(
                {
                    "lng": pt.lng,
                    "lat": pt.lat,
                    "distance_miles": round(pt.distance_miles, 2),
                    "eta": eta,
                    "wind_mph": round(reading.wind_mph, 1),
                    "rain_in_hr": round(reading.rain_in_hr, 3),
                    "snow_in_hr": round(reading.snow_in_hr, 3),
                    "risk": risk.label,
                }
            )

        if segment_miles:
            segment_miles[-1] = max(route.distance_miles - sum(segment_miles[:-1]), 0.0)

        metrics = aggregate_route_risk(segment_miles, risks)
        routes_out.append(
            {
                "id": route.id,
                "summary": {
                    "distance_miles": round(route.distance_miles, 1),
                    "duration_seconds": route.duration_seconds,
                    "severe_miles": round(metrics.severe_miles, 1),
                    "high_miles": round(metrics.high_miles, 1),
                    "avg_risk": round(metrics.avg_risk, 3),
                    "has_no_travel": metrics.has_no_travel,
                },
                "geometry": {"type": "LineString", "coordinates": route.coordinates},
                "checkpoints": ck_out,
            }
        )
        score_inputs.append(
            RouteScoreInput(
                route_id=route.id,
                severe_miles=metrics.severe_miles,
                high_miles=metrics.high_miles,
                avg_risk=metrics.avg_risk,
                duration_seconds=route.duration_seconds,
                has_no_travel=metrics.has_no_travel,
            )
        )

    recommended = recommend_route(score_inputs)
    heatmap_route = next((r for r in routes_out if r["id"] == recommended), routes_out[0])
    heatmap = build_heatmap_grid(
        heatmap_route["geometry"]["coordinates"],
        departure_time,
        load_weight_lb,
    )

    return {
        "recommended_route_id": recommended,
        "routes": routes_out,
        "heatmap": heatmap,
    }