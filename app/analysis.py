"""Аналіз екологічних змін: перевищення порогів, аномалії, тренди, спека й пожежі."""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from statistics import mean, median

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from . import wildfire
from .config import settings
from .models import Alert, FireHotspot, Measurement, Station
from .parameters import PARAMETERS, classify_level, unit_en

NEARBY_FIRE_KM = 30.0
NEARBY_FIRE_HOURS = 48
ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V"}

Point = tuple[datetime, float]

MIN_BASELINE_POINTS = 24


def fmt(value: float) -> str:
    """Кількість знаків після коми залежно від масштабу величини."""
    a = abs(value)
    if a >= 100:
        return f"{value:.0f}"
    if a >= 1:
        return f"{value:.1f}"
    return f"{value:.3f}"


# ---------------------------------------------------------------- чисті функції

def robust_zscore(value: float, baseline: Sequence[float]) -> float | None:
    """Робастний z-score (медіана + MAD). None, якщо бази замало або вона вироджена."""
    if len(baseline) < MIN_BASELINE_POINTS:
        return None
    med = median(baseline)
    mad = median(abs(x - med) for x in baseline)
    if mad == 0:
        return None
    return 0.6745 * (value - med) / mad


def window_mean(series: Sequence[Point], end: datetime, hours: int) -> float | None:
    start = end - timedelta(hours=hours)
    values = [v for t, v in series if start < t <= end]
    return mean(values) if values else None


@dataclass
class Trend:
    n: int
    slope_per_day: float
    r2: float
    recent_mean: float
    previous_mean: float | None
    change_pct: float | None
    direction: str  # rising | falling | stable


def linear_regression(points: Sequence[Point]) -> tuple[float, float, float] | None:
    """Метод найменших квадратів: (нахил за добу, вільний член, R²)."""
    if len(points) < 3:
        return None
    t0 = points[0][0]
    xs = [(t - t0).total_seconds() / 86400 for t, _ in points]
    ys = [v for _, v in points]
    mx, my = mean(xs), mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys))
    r2 = 1 - ss_res / ss_tot if ss_tot else 0.0
    return slope, intercept, r2


def pct_change(recent: float | None, previous: float | None) -> float | None:
    if recent is None or previous is None or previous == 0:
        return None
    return (recent - previous) / abs(previous) * 100


def trend_direction(slope_per_day: float, r2: float, days: float, level: float) -> str:
    """Тренд вважається значущим, якщо він пояснює ≥20% дисперсії і змінює рівень ≥10% за період."""
    total_change = slope_per_day * days
    if r2 < 0.2 or abs(total_change) < 0.1 * max(abs(level), 1e-9):
        return "stable"
    return "rising" if slope_per_day > 0 else "falling"


def compute_trend(recent: Sequence[Point], previous: Sequence[Point], days: float) -> Trend | None:
    reg = linear_regression(recent)
    if reg is None:
        return None
    slope, _, r2 = reg
    recent_mean = mean(v for _, v in recent)
    previous_mean = mean(v for _, v in previous) if previous else None
    return Trend(
        n=len(recent),
        slope_per_day=slope,
        r2=r2,
        recent_mean=recent_mean,
        previous_mean=previous_mean,
        change_pct=pct_change(recent_mean, previous_mean),
        direction=trend_direction(slope, r2, days, recent_mean),
    )


# ---------------------------------------------------------------- робота з БД

def get_series(
    db: Session, station_id: int, parameter: str, since: datetime, until: datetime | None = None
) -> list[Point]:
    stmt = (
        select(Measurement.measured_at, Measurement.value)
        .where(
            Measurement.station_id == station_id,
            Measurement.parameter == parameter,
            Measurement.measured_at > since,
        )
        .order_by(Measurement.measured_at)
    )
    if until is not None:
        stmt = stmt.where(Measurement.measured_at <= until)
    return [(t, v) for t, v in db.execute(stmt)]


def latest_point(db: Session, station_id: int, parameter: str) -> Point | None:
    row = db.execute(
        select(Measurement.measured_at, Measurement.value)
        .where(Measurement.station_id == station_id, Measurement.parameter == parameter)
        .order_by(Measurement.measured_at.desc())
        .limit(1)
    ).first()
    return (row[0], row[1]) if row else None


def station_summary(db: Session, station_id: int) -> list[dict]:
    """Останнє значення, середнє за вікно порогу та статус для кожного показника станції."""
    items = []
    for p in PARAMETERS.values():
        latest = latest_point(db, station_id, p.code)
        if latest is None:
            continue
        t, v = latest
        series = get_series(db, station_id, p.code, t - timedelta(hours=p.limit_window_hours), t)
        avg = window_mean(series, t, p.limit_window_hours)
        items.append(
            {
                "parameter": p.code,
                "label": p.label,
                "unit": p.unit,
                "measured_at": t,
                "value": v,
                "window_mean": avg,
                "window_hours": p.limit_window_hours,
                "limit": p.limit,
                "status": classify_level(avg, p.limit),
            }
        )
    return items


def station_trend(
    db: Session, station_id: int, parameter: str, days: int, now: datetime | None = None
) -> Trend | None:
    now = now or datetime.now(timezone.utc)
    recent_start = now - timedelta(days=days)
    recent = get_series(db, station_id, parameter, recent_start, now)
    previous = get_series(db, station_id, parameter, recent_start - timedelta(days=days), recent_start)
    return compute_trend(recent, previous, days)


def changes_overview(db: Session, days: int, now: datetime | None = None) -> list[dict]:
    """Порівняння середніх значень за останні `days` діб із попереднім таким самим періодом (усі станції)."""
    now = now or datetime.now(timezone.utc)
    recent_start = now - timedelta(days=days)
    prev_start = recent_start - timedelta(days=days)
    m = Measurement
    stmt = (
        select(
            m.station_id,
            Station.name,
            m.parameter,
            func.avg(case((m.measured_at > recent_start, m.value))).label("recent"),
            func.avg(case((m.measured_at <= recent_start, m.value))).label("previous"),
        )
        .join(Station, Station.id == m.station_id)
        .where(m.measured_at > prev_start, m.measured_at <= now, Station.active.is_(True))
        .group_by(m.station_id, Station.name, m.parameter)
        .order_by(Station.name, m.parameter)
    )
    result = []
    for station_id, name, parameter, recent, previous in db.execute(stmt):
        if parameter not in PARAMETERS:
            continue
        result.append(
            {
                "station_id": station_id,
                "station_name": name,
                "parameter": parameter,
                "recent_mean": recent,
                "previous_mean": previous,
                "change_pct": pct_change(recent, previous),
            }
        )
    return result


# ---------------------------------------------------------------- спека та пожежі

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Відстань між двома точками на поверхні Землі, км."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(a))


def nearby_hotspots(
    db: Session, lat: float, lon: float, radius_km: float, since: datetime
) -> list[tuple[FireHotspot, float]]:
    """Осередки пожеж у радіусі `radius_km` від точки, від найближчого."""
    dlat = radius_km / 111.0
    dlon = radius_km / (111.0 * max(math.cos(math.radians(lat)), 0.01))
    rows = db.scalars(
        select(FireHotspot).where(
            FireHotspot.detected_at > since,
            FireHotspot.latitude.between(lat - dlat, lat + dlat),
            FireHotspot.longitude.between(lon - dlon, lon + dlon),
        )
    ).all()
    found = [(h, haversine_km(lat, lon, h.latitude, h.longitude)) for h in rows]
    found = [(h, d) for h, d in found if d <= radius_km]
    found.sort(key=lambda item: item[1])
    return found


def stored_risk(db: Session, station_id: int, days: int = 45) -> list[wildfire.DailyRisk]:
    """Добовий аналіз спеки/пожежної небезпеки за даними, вже збереженими в БД."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    hourly = {
        code: get_series(db, station_id, code, since)
        for code in ("temperature", "dew_point", "precipitation", "apparent_temperature")
    }
    return wildfire.assess(wildfire.daily_from_hourly(hourly))


def risk_report(source, latitude: float, longitude: float, start, end, today):
    """Аналіз спеки й пожежної небезпеки за довільний період (архів + прогноз).

    60 днів перед `start` завантажуються для «розігріву» накопичувального індексу Нестерова.
    """
    hourly = source.fetch_hourly_range(latitude, longitude, start - timedelta(days=60), end)
    rows = wildfire.assess(wildfire.daily_from_hourly(hourly), first_day=start, today=today)
    rows = [r for r in rows if r.day <= end]
    return rows, wildfire.summarize(rows)


def _heat_fire_candidates(db: Session, station: Station) -> list[Alert]:
    candidates: list[Alert] = []
    latest = latest_point(db, station.id, "temperature")
    risk = stored_risk(db, station.id)
    if latest and risk:
        t, _ = latest
        today = risk[-1]
        if today.fire_class >= 4:
            cls = ROMAN[today.fire_class]
            candidates.append(
                Alert(
                    station_id=station.id,
                    parameter="nesterov",
                    kind="fire_danger",
                    severity="critical" if today.fire_class == 5 else "warning",
                    value=today.nesterov,
                    measured_at=t,
                    message=f"Пожежна небезпека {cls} класу (індекс Нестерова {today.nesterov:.0f})",
                    message_en=f"Fire danger class {cls} (Nesterov index {today.nesterov:.0f})",
                )
            )
        if today.heatwave:
            run = 0
            for r in reversed(risk):
                if not r.heatwave:
                    break
                run += 1
            candidates.append(
                Alert(
                    station_id=station.id,
                    parameter="temperature",
                    kind="heatwave",
                    severity="critical" if today.extreme_day else "warning",
                    value=today.t_max,
                    measured_at=t,
                    message=f"Хвиля спеки: {run} дн. поспіль з Tmax ≥ 30 °C, сьогодні до {today.t_max:.1f} °C",
                    message_en=f"Heatwave: {run} consecutive days with Tmax ≥ 30 °C, today up to {today.t_max:.1f} °C",
                )
            )

    since = datetime.now(timezone.utc) - timedelta(hours=NEARBY_FIRE_HOURS)
    fires = nearby_hotspots(db, station.latitude, station.longitude, NEARBY_FIRE_KM, since)
    if fires:
        nearest = fires[0][1]
        last_seen = max(h.detected_at for h, _ in fires)
        candidates.append(
            Alert(
                station_id=station.id,
                parameter="fire",
                kind="fire_nearby",
                severity="critical" if len(fires) >= 5 or nearest < 10 else "warning",
                value=len(fires),
                measured_at=last_seen,
                message=(
                    f"Осередків пожеж у радіусі {NEARBY_FIRE_KM:.0f} км за {NEARBY_FIRE_HOURS} год: "
                    f"{len(fires)}, найближчий — {nearest:.1f} км"
                ),
                message_en=(
                    f"{len(fires)} fire hotspot(s) within {NEARBY_FIRE_KM:.0f} km in the last "
                    f"{NEARBY_FIRE_HOURS} h, nearest {nearest:.1f} km away"
                ),
            )
        )
    return candidates


def evaluate_station(db: Session, station: Station) -> list[Alert]:
    """Перевіряє останні дані станції та створює нові сповіщення (з антидублюванням)."""
    cooldown = timedelta(hours=settings.alert_cooldown_hours)
    candidates: list[Alert] = []

    for p in PARAMETERS.values():
        latest = latest_point(db, station.id, p.code)
        if latest is None:
            continue
        latest_t, latest_v = latest
        series = get_series(db, station.id, p.code, latest_t - timedelta(days=7, hours=1), latest_t)
        u_en = unit_en(p.unit)

        # 1) Перевищення порогу (середнє за нормативне вікно).
        if p.limit is not None:
            avg = window_mean(series, latest_t, p.limit_window_hours)
            level = classify_level(avg, p.limit)
            if level in ("warning", "critical"):
                candidates.append(
                    Alert(
                        station_id=station.id,
                        parameter=p.code,
                        kind="threshold",
                        severity=level,
                        value=avg,
                        measured_at=latest_t,
                        message=(
                            f"{p.label}: середнє за {p.limit_window_hours} год {fmt(avg)} {p.unit} "
                            f"перевищує {p.limit_note} {p.limit:g} {p.unit}"
                        ).replace("  ", " "),
                        message_en=(
                            f"{p.label_en}: {p.limit_window_hours} h mean {fmt(avg)} {u_en} "
                            f"exceeds the {p.limit_note_en} of {p.limit:g} {u_en}"
                        ).replace("  ", " "),
                    )
                )

        # 2) Аномалія відносно попередніх 7 діб.
        baseline = [v for _, v in series[:-1]]
        z = robust_zscore(latest_v, baseline)
        if z is not None and abs(z) >= settings.anomaly_z_threshold:
            base = fmt(median(baseline))
            candidates.append(
                Alert(
                    station_id=station.id,
                    parameter=p.code,
                    kind="anomaly",
                    severity="critical" if abs(z) >= 2 * settings.anomaly_z_threshold else "warning",
                    value=latest_v,
                    measured_at=latest_t,
                    message=(
                        f"{p.label}: {'різке зростання' if z > 0 else 'різке падіння'} — {fmt(latest_v)} {p.unit} "
                        f"(медіана за 7 діб {base}, z = {z:.1f})"
                    ).replace("  ", " "),
                    message_en=(
                        f"{p.label_en}: sudden {'rise' if z > 0 else 'drop'} to {fmt(latest_v)} {u_en} "
                        f"(7-day median {base}, z = {z:.1f})"
                    ).replace("  ", " "),
                )
            )

    # 3) Спека, пожежна небезпека, пожежі поблизу.
    candidates.extend(_heat_fire_candidates(db, station))

    created = []
    for alert in candidates:
        duplicate = db.execute(
            select(Alert.id)
            .where(
                Alert.station_id == alert.station_id,
                Alert.parameter == alert.parameter,
                Alert.kind == alert.kind,
                Alert.measured_at > alert.measured_at - cooldown,
            )
            .limit(1)
        ).first()
        if duplicate is None:
            db.add(alert)
            created.append(alert)
    db.commit()
    return created


