"""Open-Meteo forecast provider."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx

from routing.risk import KMH_TO_MPH, MM_PER_INCH, WeatherReading

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def _parse_time(iso: str) -> datetime:
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo("UTC"))
    return dt


def _hour_index(times: list[str], target: datetime) -> int:
    target_utc = target.astimezone(ZoneInfo("UTC"))
    best_idx = 0
    best_delta = None
    for i, t in enumerate(times):
        ts = datetime.fromisoformat(t.replace("Z", "+00:00")).replace(tzinfo=ZoneInfo("UTC"))
        delta = abs((ts - target_utc).total_seconds())
        if best_delta is None or delta < best_delta:
            best_delta = delta
            best_idx = i
    return best_idx


def fetch_forecast_series(lat: float, lng: float) -> dict:
    params = {
        "latitude": lat,
        "longitude": lng,
        "hourly": [
            "windspeed_10m",
            "precipitation",
            "rain",
            "snowfall",
            "weathercode",
        ],
        "windspeed_unit": "kmh",
        "precipitation_unit": "mm",
        "timezone": "UTC",
        "forecast_days": 3,
    }
    resp = httpx.get(OPEN_METEO_URL, params=params, timeout=30.0)
    resp.raise_for_status()
    return resp.json()


_cache: dict[tuple[float, float], dict] = {}


def _get_series(lat: float, lng: float) -> dict:
    key = (round(lat, 2), round(lng, 2))
    if key not in _cache:
        _cache[key] = fetch_forecast_series(lat, lng)
    return _cache[key]


def reading_at_time(lat: float, lng: float, when_iso: str) -> WeatherReading:
    data = _get_series(lat, lng)
    hourly = data.get("hourly") or {}
    times = hourly.get("time") or []
    if not times:
        return WeatherReading(0.0, 0.0, 0.0)
    idx = _hour_index(times, _parse_time(when_iso))
    wind_kmh = (hourly.get("windspeed_10m") or [0])[idx]
    rain_mm = (hourly.get("rain") or hourly.get("precipitation") or [0])[idx]
    snow_mm = (hourly.get("snowfall") or [0])[idx]
    wind_mph = float(wind_kmh) * KMH_TO_MPH
    rain_in_hr = float(rain_mm) / MM_PER_INCH
    # Open-Meteo snowfall is cm; ~10:1 snow depth to liquid equivalent heuristic → inches/hr
    snow_in_hr = (float(snow_mm) / 10.0) / MM_PER_INCH
    return WeatherReading(wind_mph=wind_mph, rain_in_hr=rain_in_hr, snow_in_hr=snow_in_hr)


def readings_batch(points: list[tuple[float, float, str]]) -> list[WeatherReading]:
    """points: (lat, lng, iso_time)"""
    results: list[WeatherReading | None] = [None] * len(points)

    def work(i: int, lat: float, lng: float, t: str) -> tuple[int, WeatherReading]:
        return i, reading_at_time(lat, lng, t)

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(work, i, lat, lng, t) for i, (lat, lng, t) in enumerate(points)]
        for fut in as_completed(futures):
            i, reading = fut.result()
            results[i] = reading
    return [r or WeatherReading(0, 0, 0) for r in results]