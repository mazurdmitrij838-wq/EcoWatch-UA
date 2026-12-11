from datetime import datetime, timedelta, timezone

from app.analysis import compute_trend, linear_regression, robust_zscore, window_mean
from app.parameters import PARAMETERS, classify_level
from app.sources import parse_hourly

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_robust_zscore_detects_spike():
    baseline = [10 + (i % 5) for i in range(48)]
    assert abs(robust_zscore(12, baseline)) < 1.5
    assert robust_zscore(60, baseline) > 10


def test_robust_zscore_needs_enough_data():
    assert robust_zscore(100, [1, 2, 3]) is None
    assert robust_zscore(100, [0.0] * 50) is None  # вироджена база (MAD = 0)


def test_linear_regression_exact_line():
    points = [(T0 + timedelta(days=i), 3 + 2 * i) for i in range(10)]
    slope, intercept, r2 = linear_regression(points)
    assert abs(slope - 2) < 1e-9
    assert abs(intercept - 3) < 1e-9
    assert abs(r2 - 1) < 1e-9


def test_trend_direction():
    rising = [(T0 + timedelta(hours=i), 10 + i * 0.5) for i in range(168)]
    previous = [(T0 - timedelta(hours=i), 10.0) for i in range(1, 168)]
    trend = compute_trend(rising, previous, days=7)
    assert trend.direction == "rising"
    assert trend.change_pct > 100

    flat = [(T0 + timedelta(hours=i), 20 + (0.1 if i % 2 else -0.1)) for i in range(168)]
    assert compute_trend(flat, [], days=7).direction == "stable"


def test_window_mean():
    series = [(T0 + timedelta(hours=i), float(i)) for i in range(48)]
    end = series[-1][0]
    assert window_mean(series, end, 24) == sum(range(24, 48)) / 24


def test_classify_level():
    assert classify_level(10, 15) == "good"
    assert classify_level(20, 15) == "warning"
    assert classify_level(30, 15) == "critical"
    assert classify_level(None, 15) == "unknown"
    assert classify_level(5, None) == "unknown"


def test_parse_hourly_skips_nulls_and_forecast():
    payload = {
        "hourly": {
            "time": ["2026-01-01T00:00", "2026-01-01T01:00", "2026-01-01T02:00"],
            "pm2_5": [5.0, None, 7.0],
        }
    }
    now = datetime(2026, 1, 1, 1, 30, tzinfo=timezone.utc)
    readings = list(parse_hourly(payload, [PARAMETERS["pm2_5"]], "test", now))
    assert [(r.measured_at.hour, r.value) for r in readings] == [(0, 5.0)]
