"""Weather risk classification per Spotter assessment rules."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Iterable

MM_PER_INCH = 25.4
KMH_TO_MPH = 0.621371


class RiskLevel(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4

    @property
    def label(self) -> str:
        return {
            RiskLevel.LOW: "Low",
            RiskLevel.MODERATE: "Moderate",
            RiskLevel.HIGH: "High",
            RiskLevel.SEVERE: "Severe",
            RiskLevel.NO_TRAVEL: "No Travel",
        }[self]


def classify_wind_mph(wind_mph: float) -> RiskLevel:
    if wind_mph >= 55:
        return RiskLevel.NO_TRAVEL
    if wind_mph >= 45:
        return RiskLevel.SEVERE
    if wind_mph >= 35:
        return RiskLevel.HIGH
    if wind_mph >= 25:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def classify_rain_in_hr(rain_in_hr: float) -> RiskLevel:
    if rain_in_hr > 1.0:
        return RiskLevel.NO_TRAVEL
    if rain_in_hr >= 0.50:
        return RiskLevel.SEVERE
    if rain_in_hr >= 0.25:
        return RiskLevel.HIGH
    if rain_in_hr >= 0.10:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def classify_snow_in_hr(snow_in_hr: float) -> RiskLevel:
    if snow_in_hr > 3.0:
        return RiskLevel.NO_TRAVEL
    if snow_in_hr >= 2.0:
        return RiskLevel.SEVERE
    if snow_in_hr >= 1.0:
        return RiskLevel.HIGH
    if snow_in_hr >= 0.5:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def apply_load_rules(wind_mph: float, base_wind_level: RiskLevel, load_weight_lb: float) -> RiskLevel:
    if wind_mph >= 55:
        return RiskLevel.NO_TRAVEL
    if 45 <= wind_mph <= 54 and load_weight_lb > 30_000:
        return RiskLevel.NO_TRAVEL
    if 35 <= wind_mph <= 44 and load_weight_lb > 40_000:
        return RiskLevel.SEVERE
    return base_wind_level


@dataclass(frozen=True)
class WeatherReading:
    wind_mph: float
    rain_in_hr: float
    snow_in_hr: float


def checkpoint_risk(reading: WeatherReading, load_weight_lb: float) -> RiskLevel:
    wind_base = classify_wind_mph(reading.wind_mph)
    wind_level = apply_load_rules(reading.wind_mph, wind_base, load_weight_lb)
    rain_level = classify_rain_in_hr(reading.rain_in_hr)
    snow_level = classify_snow_in_hr(reading.snow_in_hr)
    return max(wind_level, rain_level, snow_level, key=lambda r: r.value)


@dataclass
class RouteRiskMetrics:
    severe_miles: float
    high_miles: float
    moderate_miles: float
    low_miles: float
    no_travel_miles: float
    avg_risk: float
    has_no_travel: bool


def aggregate_route_risk(
    segment_miles: Iterable[float],
    risks: Iterable[RiskLevel],
) -> RouteRiskMetrics:
    severe = high = moderate = low = no_travel = 0.0
    weighted = 0.0
    total = 0.0
    has_no_travel = False
    for miles, risk in zip(segment_miles, risks, strict=True):
        total += miles
        weighted += miles * risk.value
        if risk == RiskLevel.SEVERE:
            severe += miles
        elif risk == RiskLevel.HIGH:
            high += miles
        elif risk == RiskLevel.MODERATE:
            moderate += miles
        elif risk == RiskLevel.NO_TRAVEL:
            no_travel += miles
            has_no_travel = True
        else:
            low += miles
    avg = weighted / total if total > 0 else 0.0
    return RouteRiskMetrics(
        severe_miles=severe,
        high_miles=high,
        moderate_miles=moderate,
        low_miles=low,
        no_travel_miles=no_travel,
        avg_risk=avg,
        has_no_travel=has_no_travel,
    )