from datetime import date, datetime, timedelta, timezone

from app.analysis import haversine_km
from app.sources import parse_firms_csv
from app.wildfire import (
    DailyWeather,
    assess,
    daily_from_hourly,
    fire_class,
    heatwave_flags,
    nesterov_series,
    summarize,
)

D0 = date(2024, 7, 1)


def day(i, t_noon=25.0, td=10.0, precip=0.0, t_max=None, t_min=15.0):
    return DailyWeather(
        day=D0 + timedelta(days=i), t_noon=t_noon, td_noon=td, precip=precip,
        t_max=t_max if t_max is not None else t_noon, t_min=t_min,
    )


def test_fire_class_bounds():
    assert [fire_class(v) for v in (0, 300, 301, 1000, 1001, 4000, 4001, 10000, 10001)] == [1, 1, 2, 2, 3, 3, 4, 4, 5]


def test_nesterov_accumulates_and_resets_on_rain():
    days = [day(0), day(1), day(2, precip=5.0), day(3)]
    # 25 * (25 - 10) = 375 за кожен сухий день
    assert nesterov_series(days) == [375, 750, 0, 375]


def test_nesterov_ignores_frost_days():
    assert nesterov_series([day(0, t_noon=-3, td=-8)]) == [0]


def test_heatwave_needs_three_consecutive_hot_days():
    temps = [31, 32, 29, 31, 33, 34, 35, 20]
    days = [day(i, t_max=t) for i, t in enumerate(temps)]
    assert heatwave_flags(days) == [False, False, False, True, True, True, True, False]


def test_assess_and_summary():
    temps = [25, 31, 32, 36, 20, 20]
    days = [day(i, t_noon=t, t_max=t, t_min=21 if i == 3 else 15) for i, t in enumerate(temps)]
    rows = assess(days, today=D0 + timedelta(days=4))
    s = summarize(rows)
    assert s.hot_days == 3 and s.extreme_days == 1
    assert s.heatwaves == 1 and s.longest_heatwave == 3
    assert s.tropical_nights == 1
    assert rows[-1].forecast is True
    assert s.forecast_max_fire_class is not None


def test_daily_from_hourly_picks_noon_and_sums_rain():
    t0 = datetime(2024, 7, 1, tzinfo=timezone.utc)
    hourly = {
        "temperature": [(t0 + timedelta(hours=h), float(h)) for h in range(24)],
        "dew_point": [(t0 + timedelta(hours=h), 1.0) for h in range(24)],
        "precipitation": [(t0 + timedelta(hours=h), 0.5) for h in range(24)],
    }
    (d,) = daily_from_hourly(hourly)
    assert d.t_noon == 12 and d.td_noon == 1 and d.t_max == 23 and d.t_min == 0
    assert abs(d.precip - 12) < 1e-9


def test_parse_firms_csv_filters_region():
    text = (
        "latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,satellite,confidence,version,bright_ti5,frp,daynight\n"
        "48.5,37.9,330.1,0.4,0.4,2026-08-01,0112,N20,n,2.0NRT,290.0,5.3,N\n"
        "57.0,9.9,302.5,0.8,0.8,2026-08-01,0342,N20,n,2.0NRT,280.0,1.1,N\n"
    )
    (h,) = parse_firms_csv(text)
    assert (h.latitude, h.longitude, h.frp) == (48.5, 37.9, 5.3)
    assert h.detected_at == datetime(2026, 8, 1, 1, 12, tzinfo=timezone.utc)


def test_haversine_kyiv_lviv():
    assert 460 < haversine_km(50.4501, 30.5234, 49.8397, 24.0297) < 475
