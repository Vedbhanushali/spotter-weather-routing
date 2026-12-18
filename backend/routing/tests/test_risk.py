import pytest

from routing.risk import (
    RiskLevel,
    WeatherReading,
    aggregate_route_risk,
    checkpoint_risk,
    classify_rain_in_hr,
    classify_snow_in_hr,
    classify_wind_mph,
)


def test_wind_boundaries():
    assert classify_wind_mph(24.9) == RiskLevel.LOW
    assert classify_wind_mph(25) == RiskLevel.MODERATE
    assert classify_wind_mph(54.9) == RiskLevel.SEVERE
    assert classify_wind_mph(55) == RiskLevel.NO_TRAVEL


def test_rain_boundaries():
    assert classify_rain_in_hr(0.09) == RiskLevel.LOW
    assert classify_rain_in_hr(0.10) == RiskLevel.MODERATE
    assert classify_rain_in_hr(1.01) == RiskLevel.NO_TRAVEL


def test_snow_boundaries():
    assert classify_snow_in_hr(0.49) == RiskLevel.LOW
    assert classify_snow_in_hr(0.5) == RiskLevel.MODERATE
    assert classify_snow_in_hr(3.01) == RiskLevel.NO_TRAVEL


def test_load_rules_no_travel_heavy_load():
    reading = WeatherReading(wind_mph=46, rain_in_hr=0, snow_in_hr=0)
    assert checkpoint_risk(reading, 31_000) == RiskLevel.NO_TRAVEL


def test_load_rules_severe_override():
    reading = WeatherReading(wind_mph=36, rain_in_hr=0, snow_in_hr=0)
    assert checkpoint_risk(reading, 41_000) == RiskLevel.SEVERE


def test_composite_max_rain_wins():
    reading = WeatherReading(wind_mph=10, rain_in_hr=0.6, snow_in_hr=0)
    assert checkpoint_risk(reading, 20_000) == RiskLevel.SEVERE


def test_aggregate_miles():
    metrics = aggregate_route_risk([10, 20], [RiskLevel.HIGH, RiskLevel.LOW])
    assert metrics.high_miles == 10
    assert metrics.low_miles == 20
    assert metrics.avg_risk == pytest.approx((10 * 2 + 20 * 0) / 30)