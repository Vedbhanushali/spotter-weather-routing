"""Build corridor heatmap payload for 0–48h forecast slider."""

from __future__ import annotations

from datetime import timedelta

from routing.geometry import corridor_grid_points
from routing.risk import RiskLevel, WeatherReading, checkpoint_risk
from routing.weather import _parse_time, reading_at_time


def build_heatmap_grid(
    coordinates: list[list[float]],
    departure_iso: str,
    load_weight_lb: float,
    max_hour: int = 48,
) -> dict:
    grid_pts = corridor_grid_points(coordinates)
    departure = _parse_time(departure_iso)
    hours = list(range(0, max_hour + 1))
    grid = []
    for lng, lat in grid_pts:
        values = []
        for h in hours:
            when = (departure + timedelta(hours=h)).isoformat()
            reading = reading_at_time(lat, lng, when)
            risk = checkpoint_risk(reading, load_weight_lb)
            values.append({"hour_offset": h, "risk_score": risk.value, "risk": risk.label})
        grid.append({"lng": lng, "lat": lat, "values": values})
    return {"hours": hours, "grid": grid}