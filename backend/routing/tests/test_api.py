from unittest.mock import patch

import pytest
from django.urls import reverse

from routing.risk import RiskLevel


@pytest.mark.django_db
@patch("routing.services.build_heatmap_grid")
@patch("routing.services.readings_batch")
@patch("routing.services.get_routes")
@patch("routing.services.geocode")
def test_plan_routes_mocked(mock_geo, mock_routes, mock_weather, mock_heatmap, client):
    from routing.mapbox_client import LatLng, RouteOption

    mock_geo.side_effect = [LatLng(-104.99, 39.74), LatLng(-104.82, 41.14)]
    mock_routes.return_value = [
        RouteOption("route_0", 100.0, 3600, [[-105, 39], [-105, 41]]),
        RouteOption("route_1", 110.0, 3400, [[-104.9, 39], [-104.8, 41]]),
    ]
    from routing.risk import WeatherReading

    mock_weather.side_effect = lambda points: [
        WeatherReading(10, 0, 0) for _ in points
    ]
    mock_heatmap.return_value = {"hours": [0], "grid": []}

    url = reverse("plan-routes")
    resp = client.post(
        url,
        data={
            "origin": "Denver, CO",
            "destination": "Cheyenne, WY",
            "departure_time": "2026-06-15T08:00:00Z",
            "load_weight_lb": 25000,
        },
        content_type="application/json",
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "recommended_route_id" in body
    assert len(body["routes"]) == 2