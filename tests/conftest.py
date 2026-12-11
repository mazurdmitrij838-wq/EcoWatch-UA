import math
import os
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

# Налаштування мають бути задані до імпорту застосунку.
_DB_FILE = Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_DB_FILE.as_posix()}"
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["SEED_DEFAULT_STATIONS"] = "false"

from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.news import RawNews  # noqa: E402
from app.sources import Hotspot, Reading  # noqa: E402


class FakeSource:
    """Детерміновані дані без мережі.

    * PM2.5 коливається біля 10 і різко зростає до 90 в останню годину (аномалія + перевищення).
    * Температура поступово росте (тренд «зростає»).
    * Історія для аналізу ризику: суха спекотна серія 10 днів після дощу.
    * Один осередок пожежі за 5 км від станції «Тестова».
    """

    def __init__(self, end: datetime | None = None):
        self.end = end or datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)

    def fetch(self, latitude, longitude, past_days):
        readings = []
        hours = max(past_days, 1) * 24
        for i in range(hours, -1, -1):
            t = self.end - timedelta(hours=i)
            pm = 10 + 2 * math.sin(i / 3) if i > 0 else 90.0
            readings.append(Reading("pm2_5", pm, t, "fake"))
            readings.append(Reading("temperature", 5 + 0.05 * (hours - i), t, "fake"))
            readings.append(Reading("dew_point", 0.0, t, "fake"))
        return readings

    def fetch_hourly_range(self, latitude, longitude, start: date, end: date):
        """Дощ (5 мм) у перший день, далі суха спека: Tmax 33 °C, точка роси 10 °C."""
        out = {"temperature": [], "dew_point": [], "precipitation": [], "apparent_temperature": []}
        d = start
        while d <= end:
            rainy = d == start
            for h in range(24):
                t = datetime(d.year, d.month, d.day, h, tzinfo=timezone.utc)
                temp = 20 + 13 * math.sin(math.pi * h / 24)  # максимум ~33 °C удень, мінімум 20
                out["temperature"].append((t, temp))
                out["dew_point"].append((t, 10.0))
                out["precipitation"].append((t, 5.0 if rainy and h == 0 else 0.0))
                out["apparent_temperature"].append((t, temp + 2))
            d += timedelta(days=1)
        return out

    def fetch_grid_daily(self, points, past_days=45, forecast_days=8):
        """Південь (lat < 48) — спекотно й сухо (високий клас), північ — прохолодно."""
        today = self.end.date()
        days = [(today - timedelta(days=past_days) + timedelta(days=i)) for i in range(past_days + forecast_days)]
        out = []
        for lat, _ in points:
            hot = lat < 48
            out.append({
                "time": [d.isoformat() for d in days],
                "temperature_2m_max": [34.0 if hot else 5.0] * len(days),
                "temperature_2m_min": [21.0 if hot else -1.0] * len(days),
                "dew_point_2m_mean": [8.0 if hot else 3.0] * len(days),
                "precipitation_sum": [0.0] * len(days),
                "apparent_temperature_max": [36.0 if hot else 2.0] * len(days),
            })
        return out

    def fetch_current_weather(self, latitude, longitude):
        return {"temperature_2m": 30.0, "relative_humidity_2m": 25, "wind_speed_10m": 4.0,
                "wind_gusts_10m": 9.0, "wind_direction_10m": 45, "precipitation": 0.0}

    def fetch_hotspots(self):
        return [
            Hotspot(50.49, 30.52, self.end - timedelta(hours=3), "N20", "n", 12.5, "D"),  # ~4.5 км від станції
            Hotspot(48.0, 37.8, self.end - timedelta(hours=5), "N20", "h", 40.0, "N"),  # далеко
        ]


class FakeNews:
    """Три новини: природна пожежа (Кременчук), пожежа після обстрілу (Херсон), побутова (відкидається)."""

    def fetch(self, since, limit=300):
        now = datetime.now(timezone.utc) - timedelta(hours=1)
        return [
            RawNews(1, "Під Кременчуком горить ліс: рятувальники гасять пожежу", "Площа загоряння 3 га",
                    "https://www.example.ua/news/1", now, 21),
            RawNews(2, "Внаслідок обстрілу у Херсоні виникла пожежа", "", "https://example.ua/news/2", now, 9),
            RawNews(3, "Пожежа в квартирі у Львові", "", "https://example.ua/news/3", now, 5),
        ]


class FakeTelegram:
    """Допис ДСНС Харківщини: пожежа після обстрілу (дайджест з кількох речень)."""

    channels = {"dsns_kharkiv": "Kharkiv"}

    def fetch(self, since, limit=300):
        now = datetime.now(timezone.utc) - timedelta(hours=2)
        return [RawNews(-101, "Унаслідок ворожого обстрілу Чугуєва виникла пожежа в приватному секторі", "",
                        "https://t.me/dsns_kharkiv/5001", now, 3)]


class FakeAlerts:
    """Харківщина: тривога триває 8 год; Луганщина: «вічна» тривога з 2022 (не рахується)."""

    def fetch(self):
        from app.conflict import _kyiv_tz

        started = (datetime.now(timezone.utc) - timedelta(hours=8)).astimezone(_kyiv_tz())
        return {"states": {
            "Харківська область": {"alertnow": True, "changed": started.strftime("%Y-%m-%d %H:%M:%S")},
            "Львівська область": {"alertnow": False, "changed": started.strftime("%Y-%m-%d %H:%M:%S")},
            "Луганська область": {"alertnow": True, "changed": "2022-04-04 19:45:39"},
        }}


class FakeFront:
    """«Окупована» ділянка на Донеччині: її західний край (37.9° сх. д.) — лінія фронту."""

    def fetch(self):
        ring = [[37.9, 47.5, 0], [39.5, 47.5, 0], [39.5, 48.5, 0], [37.9, 48.5, 0], [37.9, 47.5, 0]]
        return {"id": 1, "map": {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]},
             "properties": {"name": "Окуповано /// Occupied /// geoJSON.status.occupied"}},
        ]}}


@pytest.fixture()
def client():
    import app.main as main_mod
    import app.risk as risk_mod

    risk_mod.WEATHER_PAUSE_S = 0
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    main_mod._last_full_collect = -1e9
    app.state.source = FakeSource()
    app.state.news_source = FakeNews()
    from app.collector import ConflictSources

    app.state.conflict_sources = ConflictSources(FakeTelegram(), FakeAlerts(), FakeFront())
    with TestClient(app) as c:
        yield c
