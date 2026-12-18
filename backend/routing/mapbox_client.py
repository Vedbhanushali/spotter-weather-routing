"""Mapbox geocoding and directions API client."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote

import httpx
from django.conf import settings

METERS_TO_MILES = 0.000621371


@dataclass
class LatLng:
    lng: float
    lat: float


@dataclass
class RouteOption:
    id: str
    distance_miles: float
    duration_seconds: int
    coordinates: list[list[float]]


class MapboxError(Exception):
    pass


def _token() -> str:
    token = settings.MAPBOX_ACCESS_TOKEN
    if not token:
        raise MapboxError("MAPBOX_ACCESS_TOKEN is not configured")
    return token


def geocode(place: str) -> LatLng:
    url = (
        f"https://api.mapbox.com/geocoding/v5/mapbox.places/{quote(place)}.json"
        f"?limit=1&access_token={_token()}"
    )
    resp = httpx.get(url, timeout=30.0)
    resp.raise_for_status()
    data = resp.json()
    features = data.get("features") or []
    if not features:
        raise MapboxError(f"Could not geocode: {place}")
    lng, lat = features[0]["center"]
    return LatLng(lng=lng, lat=lat)


def get_routes(origin: LatLng, destination: LatLng, departure_time_iso: str | None = None) -> list[RouteOption]:
    coords = f"{origin.lng},{origin.lat};{destination.lng},{destination.lat}"
    profiles = ["driving-traffic", "driving"]
    last_error: Exception | None = None
    for profile in profiles:
        url = (
            f"https://api.mapbox.com/directions/v5/mapbox/{profile}/{coords}"
            f"?alternatives=true&geometries=geojson&overview=full&steps=false"
            f"&access_token={_token()}"
        )
        if departure_time_iso and profile == "driving-traffic":
            # Mapbox expects Unix timestamp for depart_at on some plans
            pass
        try:
            resp = httpx.get(url, timeout=60.0)
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != "Ok":
                raise MapboxError(data.get("message", "Directions failed"))
            routes = []
            for idx, route in enumerate(data.get("routes") or []):
                geom = route.get("geometry") or {}
                coordinates = geom.get("coordinates") or []
                routes.append(
                    RouteOption(
                        id=f"route_{idx}",
                        distance_miles=route.get("distance", 0) * METERS_TO_MILES,
                        duration_seconds=int(route.get("duration", 0)),
                        coordinates=coordinates,
                    )
                )
            if routes:
                return routes[:3]
        except Exception as exc:  # noqa: BLE001 — try fallback profile
            last_error = exc
            continue
    raise MapboxError(str(last_error) if last_error else "No routes returned")