from routing.recommend import RouteScoreInput, recommend_route


def test_fewest_severe_wins():
    routes = [
        RouteScoreInput("a", severe_miles=5, high_miles=0, avg_risk=1, duration_seconds=3600, has_no_travel=False),
        RouteScoreInput("b", severe_miles=1, high_miles=10, avg_risk=2, duration_seconds=7200, has_no_travel=False),
    ]
    assert recommend_route(routes) == "b"


def test_fewer_high_when_severe_tied():
    routes = [
        RouteScoreInput("a", severe_miles=0, high_miles=5, avg_risk=1, duration_seconds=1000, has_no_travel=False),
        RouteScoreInput("b", severe_miles=0, high_miles=1, avg_risk=9, duration_seconds=9000, has_no_travel=False),
    ]
    assert recommend_route(routes) == "b"


def test_shorter_duration_last_tiebreak():
    routes = [
        RouteScoreInput("a", severe_miles=0, high_miles=0, avg_risk=1, duration_seconds=5000, has_no_travel=False),
        RouteScoreInput("b", severe_miles=0, high_miles=0, avg_risk=1, duration_seconds=3000, has_no_travel=False),
    ]
    assert recommend_route(routes) == "b"


def test_excludes_no_travel_unless_all_bad():
    routes = [
        RouteScoreInput("bad", severe_miles=0, high_miles=0, avg_risk=0, duration_seconds=100, has_no_travel=True),
        RouteScoreInput("ok", severe_miles=50, high_miles=50, avg_risk=3, duration_seconds=9999, has_no_travel=False),
    ]
    assert recommend_route(routes) == "ok"