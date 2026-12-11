"""Джерела даних.

* Open-Meteo: якість повітря (CAMS), погода, історичний архів (ERA5) та прогноз. Без API-ключа.
* NASA FIRMS: супутникові осередки пожеж (VIIRS NOAA-20, MODIS). Публічні файли, без API-ключа.
"""
from __future__ import annotations

import csv
import io
import logging
import time
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Protocol

import httpx

from .parameters import PARAMETERS, Parameter

log = logging.getLogger(__name__)

AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

FIRMS_BASE = "https://firms.modaps.eosdis.nasa.gov/data/active_fire"
FIRMS_FILES = (
    "noaa-20-viirs-c2/csv/J1_VIIRS_C2_Europe_7d.csv",
    "noaa-21-viirs-c2/csv/J2_VIIRS_C2_Europe_7d.csv",
    "modis-c6.1/csv/MODIS_C6_1_Europe_7d.csv",
)
# Прямокутник навколо України (з невеликим запасом).
REGION_BBOX = (44.0, 22.0, 52.5, 40.5)  # lat_min, lon_min, lat_max, lon_max

# Параметри, потрібні для аналізу спеки й пожежної небезпеки.
RISK_FIELDS = {
    "temperature": "temperature_2m",
    "dew_point": "dew_point_2m",
    "precipitation": "precipitation",
    "apparent_temperature": "apparent_temperature",
}
GRID_BATCH = 50
GRID_DAILY_FIELDS = (
    "temperature_2m_max",
    "temperature_2m_min",
    "dew_point_2m_mean",
    "precipitation_sum",
    "apparent_temperature_max",
)
FORECAST_PAST_LIMIT_DAYS = 85  # forecast API віддає ~3 місяці минулого; старіше — з архіву
FORECAST_AHEAD_DAYS = 15


@dataclass(frozen=True)
class Reading:
    parameter: str
    value: float
    measured_at: datetime
    source: str


@dataclass(frozen=True)
class Hotspot:
    latitude: float
    longitude: float
    detected_at: datetime
    satellite: str
    confidence: str
    frp: float | None  # потужність випромінювання вогню, МВт
    daynight: str


class DataSource(Protocol):
    def fetch(self, latitude: float, longitude: float, past_days: int) -> list[Reading]: ...

    def fetch_hourly_range(
        self, latitude: float, longitude: float, start: date, end: date
    ) -> dict[str, list[tuple[datetime, float]]]: ...

    def fetch_hotspots(self) -> list[Hotspot]: ...


def parse_hourly(
    payload: dict, params: Iterable[Parameter], source: str, now: datetime
) -> Iterator[Reading]:
    """Розбирає блок `hourly` відповіді Open-Meteo; пропускає порожні значення та прогноз (час > now)."""
    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []
    for p in params:
        values = hourly.get(p.api_field)
        if values is None:
            continue
        for raw_time, value in zip(times, values):
            if value is None:
                continue
            ts = datetime.fromisoformat(raw_time).replace(tzinfo=timezone.utc)
            if ts > now:
                continue
            yield Reading(p.code, float(value), ts, source)


def parse_firms_csv(text: str, bbox: tuple[float, float, float, float] = REGION_BBOX) -> list[Hotspot]:
    lat_min, lon_min, lat_max, lon_max = bbox
    out = []
    for row in csv.DictReader(io.StringIO(text)):
        try:
            lat, lon = float(row["latitude"]), float(row["longitude"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (lat_min <= lat <= lat_max and lon_min <= lon <= lon_max):
            continue
        hhmm = (row.get("acq_time") or "0").zfill(4)
        detected = datetime.strptime(f"{row['acq_date']} {hhmm}", "%Y-%m-%d %H%M").replace(tzinfo=timezone.utc)
        try:
            frp = float(row["frp"]) if row.get("frp") else None
        except ValueError:
            frp = None
        out.append(
            Hotspot(
                latitude=lat,
                longitude=lon,
                detected_at=detected,
                satellite=(row.get("satellite") or "").strip(),
                confidence=(row.get("confidence") or "").strip(),
                frp=frp,
                daynight=(row.get("daynight") or "").strip(),
            )
        )
    return out


class OpenMeteoSource:
    def __init__(self, client: httpx.Client | None = None, timeout: float = 60.0):
        self._client = client or httpx.Client(timeout=timeout, headers={"User-Agent": "eco-monitor/1.0"})
        self._cache: dict[tuple, tuple[float, dict]] = {}

    # ---------------------------------------------------------- поточні дані для станцій
    def fetch(self, latitude: float, longitude: float, past_days: int) -> list[Reading]:
        now = datetime.now(timezone.utc)
        readings: list[Reading] = []
        for source_key, url, source_name in (
            ("air", AIR_URL, "open-meteo-air"),
            ("weather", WEATHER_URL, "open-meteo-weather"),
        ):
            params = [p for p in PARAMETERS.values() if p.source == source_key]
            response = self._client.get(
                url,
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "hourly": ",".join(p.api_field for p in params),
                    "past_days": max(0, min(past_days, 92)),
                    "forecast_days": 1,
                    "timezone": "UTC",
                },
            )
            response.raise_for_status()
            readings.extend(parse_hourly(response.json(), params, source_name, now))
        return readings

    # ---------------------------------------------------------- історія + прогноз для аналізу ризику
    def fetch_hourly_range(
        self, latitude: float, longitude: float, start: date, end: date
    ) -> dict[str, list[tuple[datetime, float]]]:
        """Погодинні ряди для аналізу спеки/пожеж: архів для давніх дат, forecast API — для свіжих і майбутніх."""
        today = datetime.now(timezone.utc).date()
        end = min(end, today + timedelta(days=FORECAST_AHEAD_DAYS))
        split = today - timedelta(days=FORECAST_PAST_LIMIT_DAYS)
        parts = []
        if start < split:
            parts.append((ARCHIVE_URL, start, min(end, split - timedelta(days=1))))
        if end >= split:
            parts.append((WEATHER_URL, max(start, split), end))

        result: dict[str, list[tuple[datetime, float]]] = {code: [] for code in RISK_FIELDS}
        for url, s, e in parts:
            payload = self._get_cached(
                url,
                {
                    "latitude": round(latitude, 4),
                    "longitude": round(longitude, 4),
                    "start_date": s.isoformat(),
                    "end_date": e.isoformat(),
                    "hourly": ",".join(RISK_FIELDS.values()),
                    "timezone": "UTC",
                },
            )
            hourly = payload.get("hourly") or {}
            times = [datetime.fromisoformat(t).replace(tzinfo=timezone.utc) for t in hourly.get("time", [])]
            for code, field in RISK_FIELDS.items():
                for t, v in zip(times, hourly.get(field) or []):
                    if v is not None:
                        result[code].append((t, float(v)))
        return result

    def _get_cached(self, url: str, params: dict, ttl: float = 3600) -> dict:
        key = (url, tuple(sorted(params.items())))
        hit = self._cache.get(key)
        if hit and time.monotonic() - hit[0] < ttl:
            return hit[1]
        response = self._client.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        if len(self._cache) > 200:
            self._cache.clear()
        self._cache[key] = (time.monotonic(), data)
        return data

    # ---------------------------------------------------------- сітка зон ризику (багато точок одним запитом)
    def fetch_grid_daily(
        self, points: list[tuple[float, float]], past_days: int = 45, forecast_days: int = 8
    ) -> list[dict]:
        """Добові дані для списку точок: [{'time': [...], 'temperature_2m_max': [...], ...}, ...]."""
        out: list[dict] = []
        for i in range(0, len(points), GRID_BATCH):
            batch = points[i : i + GRID_BATCH]
            response = self._client.get(
                WEATHER_URL,
                params={
                    "latitude": ",".join(f"{lat:.3f}" for lat, _ in batch),
                    "longitude": ",".join(f"{lon:.3f}" for _, lon in batch),
                    "daily": ",".join(GRID_DAILY_FIELDS),
                    "past_days": past_days,
                    "forecast_days": forecast_days,
                    "timezone": "UTC",
                },
            )
            response.raise_for_status()
            data = response.json()
            data = data if isinstance(data, list) else [data]
            out.extend(d.get("daily") or {} for d in data)
        return out

    # ---------------------------------------------------------- погода на місці місії (для безпеки польоту)
    def fetch_current_weather(self, latitude: float, longitude: float) -> dict:
        payload = self._get_cached(
            WEATHER_URL,
            {
                "latitude": round(latitude, 3),
                "longitude": round(longitude, 3),
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_gusts_10m,"
                "wind_direction_10m,precipitation",
                "wind_speed_unit": "ms",
                "timezone": "UTC",
            },
            ttl=600,
        )
        return payload.get("current") or {}

    # ---------------------------------------------------------- супутникові осередки пожеж
    def fetch_hotspots(self) -> list[Hotspot]:
        hotspots: list[Hotspot] = []
        for path in FIRMS_FILES:
            try:
                response = self._client.get(f"{FIRMS_BASE}/{path}")
                response.raise_for_status()
                hotspots.extend(parse_firms_csv(response.text))
            except Exception as exc:  # один недоступний супутник не повинен зупиняти решту
                log.warning("FIRMS %s недоступний: %s", path, exc)
        return hotspots
