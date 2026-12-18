"""Polyline geometry helpers for checkpoints and corridor grid."""

from __future__ import annotations

import math
from dataclasses import dataclass

EARTH_RADIUS_MILES = 3958.8


def haversine_miles(lng1: float, lat1: float, lng2: float, lat2: float) -> float:
    rlat1, rlat2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat / 2) ** 2 + math.cos(rlat1) * math.cos(rlat2) * math.sin(dlng / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(a))


@dataclass
class PolylinePoint:
    lng: float
    lat: float
    distance_miles: float
    duration_seconds: float


def build_polyline_profile(
    coordinates: list[list[float]],
    total_duration_seconds: float,
) -> list[PolylinePoint]:
    """Cumulative distance and linearly interpolated duration along a LineString."""
    if not coordinates:
        return []
    profile: list[PolylinePoint] = []
    cum_dist = 0.0
    profile.append(PolylinePoint(coordinates[0][0], coordinates[0][1], 0.0, 0.0))
    for i in range(1, len(coordinates)):
        lng1, lat1 = coordinates[i - 1]
        lng2, lat2 = coordinates[i]
        seg = haversine_miles(lng1, lat1, lng2, lat2)
        cum_dist += seg
        profile.append(
            PolylinePoint(
                lng2,
                lat2,
                cum_dist,
                0.0,  # filled below
            )
        )
    total_dist = profile[-1].distance_miles if profile else 0.0
    if total_dist <= 0:
        if profile:
            profile[-1].duration_seconds = total_duration_seconds
        return profile
    for p in profile:
        p.duration_seconds = (p.distance_miles / total_dist) * total_duration_seconds
    return profile


def sample_interval_miles(total_miles: float) -> float:
    if total_miles < 150:
        return 10.0
    if total_miles > 800:
        return 50.0
    return 25.0


def interpolate_at_distance(profile: list[PolylinePoint], target_miles: float) -> PolylinePoint:
    if not profile:
        raise ValueError("empty profile")
    if target_miles <= 0:
        return profile[0]
    if target_miles >= profile[-1].distance_miles:
        return profile[-1]
    for i in range(1, len(profile)):
        if profile[i].distance_miles >= target_miles:
            p0, p1 = profile[i - 1], profile[i]
            span = p1.distance_miles - p0.distance_miles
            t = (target_miles - p0.distance_miles) / span if span > 0 else 0.0
            return PolylinePoint(
                lng=p0.lng + t * (p1.lng - p0.lng),
                lat=p0.lat + t * (p1.lat - p0.lat),
                distance_miles=target_miles,
                duration_seconds=p0.duration_seconds + t * (p1.duration_seconds - p0.duration_seconds),
            )
    return profile[-1]


def sample_checkpoints(
    coordinates: list[list[float]],
    total_duration_seconds: float,
) -> list[PolylinePoint]:
    profile = build_polyline_profile(coordinates, total_duration_seconds)
    if not profile:
        return []
    total = profile[-1].distance_miles
    interval = sample_interval_miles(total)
    points: list[PolylinePoint] = [profile[0]]
    d = interval
    while d < total:
        points.append(interpolate_at_distance(profile, d))
        d += interval
    end = profile[-1]
    if not points or (points[-1].distance_miles < end.distance_miles - 0.01):
        points.append(end)
    return points


def offset_point(lng: float, lat: float, bearing_deg: float, distance_miles: float) -> tuple[float, float]:
    """Offset a point by distance along bearing (for corridor swath)."""
    angular = distance_miles / EARTH_RADIUS_MILES
    bearing = math.radians(bearing_deg)
    lat1, lng1 = math.radians(lat), math.radians(lng)
    lat2 = math.asin(
        math.sin(lat1) * math.cos(angular) + math.cos(lat1) * math.sin(angular) * math.cos(bearing)
    )
    lng2 = lng1 + math.atan2(
        math.sin(bearing) * math.sin(angular) * math.cos(lat1),
        math.cos(angular) - math.sin(lat1) * math.sin(lat2),
    )
    return math.degrees(lng2), math.degrees(lat2)


def corridor_grid_points(
    coordinates: list[list[float]],
    along_miles: float = 40.0,
    lateral_miles: float = 25.0,
    lateral_steps: int = 3,
) -> list[tuple[float, float]]:
    """Coarse grid along route centerline with perpendicular offsets."""
    profile = build_polyline_profile(coordinates, 1.0)
    if len(profile) < 2:
        return [(coordinates[0][0], coordinates[0][1])] if coordinates else []
    total = profile[-1].distance_miles
    seeds: list[tuple[float, float, float]] = []  # lng, lat, bearing
    d = 0.0
    while d <= total:
        pt = interpolate_at_distance(profile, min(d, total))
        bearing = _bearing_at_distance(profile, min(d, total))
        seeds.append((pt.lng, pt.lat, bearing))
        d += along_miles
    grid: list[tuple[float, float]] = []
    seen: set[tuple[float, float]] = set()
    for lng, lat, bearing in seeds:
        perp = bearing + 90
        for step in range(-lateral_steps, lateral_steps + 1):
            off = step * (lateral_miles / max(lateral_steps, 1))
            olng, olat = offset_point(lng, lat, perp, off)
            key = (round(olng, 4), round(olat, 4))
            if key not in seen:
                seen.add(key)
                grid.append((olng, olat))
    return grid


def _bearing_at_distance(profile: list[PolylinePoint], dist: float) -> float:
    for i in range(1, len(profile)):
        if profile[i].distance_miles >= dist:
            p0, p1 = profile[i - 1], profile[i]
            return _bearing_deg(p0.lng, p0.lat, p1.lng, p1.lat)
    p0, p1 = profile[-2], profile[-1]
    return _bearing_deg(p0.lng, p0.lat, p1.lng, p1.lat)


def _bearing_deg(lng1: float, lat1: float, lng2: float, lat2: float) -> float:
    lat1r, lat2r = math.radians(lat1), math.radians(lat2)
    dlng = math.radians(lng2 - lng1)
    x = math.sin(dlng) * math.cos(lat2r)
    y = math.cos(lat1r) * math.sin(lat2r) - math.sin(lat1r) * math.cos(lat2r) * math.cos(dlng)
    return (math.degrees(math.atan2(x, y)) + 360) % 360