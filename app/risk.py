"""Зони ризику пожеж: об'єднання трьох джерел у рівень ризику 1–5 для кожної клітинки сітки.

    рівень = клас пожежної небезпеки за Нестеровим (1–5, погода)
           + 1, якщо триває хвиля спеки
           + 1 за ≥ 1 супутниковий осередок за 48 год (+2 за ≥ 5)
           + 1, якщо ЗМІ чи Telegram повідомляють про пожежу в екосистемі (72 год)
           + 1 за обстріли: повідомлення про пожежу після атаки (72 год), або супутниковий осередок
             ближче 10 км до лінії фронту (48 год), або ≥ 6 год повітряної тривоги в області за добу
    і обмежується діапазоном 1–5.
"""
from __future__ import annotations

import logging
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import conflict, wildfire
from .config import settings
from .models import AirAlertEvent, Alert, FireHotspot, FrontLine, NewsEvent, RiskCell
from .region import COUNTRY_NAMES, Region

log = logging.getLogger(__name__)

ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V"}

WEATHER_BATCH = 50
WEATHER_PAST_DAYS = 30  # «розігрів» накопичувального індексу Нестерова
WEATHER_PAUSE_S = 2.0


def shelling(news_attack: int, front_hotspots: int, alert_hours: float) -> bool:
    """Чи є ознаки обстрілів у зоні (окрема складова ризику)."""
    return bool(news_attack or front_hotspots or alert_hours >= conflict.ALERT_HOURS_THRESHOLD)


def compose_level(
    fire_class: int, heatwave: bool, hotspots: int, news_nature: int, news_attack: int,
    front_hotspots: int = 0, alert_hours: float = 0.0,
) -> int:
    level = fire_class
    level += 1 if heatwave else 0
    level += 2 if hotspots >= 5 else 1 if hotspots >= 1 else 0
    level += 1 if news_nature else 0
    level += 1 if shelling(news_attack, front_hotspots, alert_hours) else 0
    return max(1, min(5, level))


def drivers(cell: RiskCell) -> list[str]:
    """Що саме підвищило рівень ризику (коди для перекладу на фронтенді)."""
    out = [f"fire_class:{cell.fire_class}"]
    if cell.heatwave:
        out.append("heatwave")
    if cell.hotspots_48h:
        out.append(f"hotspots:{cell.hotspots_48h}")
    if cell.news_nature_72h:
        out.append(f"news_nature:{cell.news_nature_72h}")
    if cell.news_attack_72h:
        out.append(f"news_attack:{cell.news_attack_72h}")
    if cell.front_hotspots_48h:
        out.append(f"front:{cell.front_hotspots_48h}")
    if (cell.alert_hours_24h or 0) >= conflict.ALERT_HOURS_THRESHOLD:
        out.append(f"alerts:{cell.alert_hours_24h:g}")
    return out


def daily_from_grid(daily: dict) -> list[wildfire.DailyWeather]:
    """Добові дані Open-Meteo → DailyWeather (для сітки: T ≈ Tmax, Td ≈ середня точка роси)."""
    rows = []
    times = daily.get("time") or []
    for i, raw in enumerate(times):
        def val(field):
            seq = daily.get(field) or []
            return seq[i] if i < len(seq) else None

        t_max = val("temperature_2m_max")
        rows.append(
            wildfire.DailyWeather(
                day=date.fromisoformat(raw),
                t_noon=t_max,
                td_noon=val("dew_point_2m_mean"),
                t_max=t_max,
                t_min=val("temperature_2m_min"),
                apparent_max=val("apparent_temperature_max"),
                precip=val("precipitation_sum") or 0.0,
            )
        )
    return rows


def ensure_cells(db: Session, region: Region) -> None:
    existing = set(db.scalars(select(RiskCell.id)).all())
    for c in region.cells:
        if c.id not in existing:
            db.add(RiskCell(id=c.id, lat=c.lat, lon=c.lon, country=c.country, oblast=c.oblast))
    db.commit()


def weather_is_stale(db: Session) -> bool:
    oldest = db.execute(select(RiskCell.weather_at).order_by(RiskCell.weather_at.asc().nullsfirst()).limit(1)).first()
    if oldest is None:
        return True
    ts = oldest[0]
    return ts is None or datetime.now(timezone.utc) - ts > timedelta(hours=settings.risk_weather_hours)


def update_weather(db: Session, source, region: Region, force: bool = False) -> int:
    """Оновлює погодну складову (індекс Нестерова, прогноз, спека) для застарілих клітинок сітки.

    Працює порціями з комітом після кожної: якщо Open-Meteo відповість «забагато запитів» (429),
    уже отримані дані збережуться, а решта клітинок оновиться під час наступного запуску.
    """
    ensure_cells(db, region)
    now = datetime.now(timezone.utc)
    limit = now - timedelta(hours=settings.risk_weather_hours)
    cells = [
        c for c in db.scalars(select(RiskCell).order_by(RiskCell.id)).all()
        if force or c.weather_at is None or c.weather_at < limit
    ]
    updated = 0
    for i in range(0, len(cells), WEATHER_BATCH):
        batch = cells[i : i + WEATHER_BATCH]
        try:
            dailies = source.fetch_grid_daily([(c.lat, c.lon) for c in batch], past_days=WEATHER_PAST_DAYS)
        except Exception as exc:
            log.warning("Погода для сітки: зупинено після %d клітинок (%s); решта — наступного разу", updated, exc)
            break
        _apply_weather(batch, dailies, now)
        db.commit()
        updated += len(batch)
        if i + WEATHER_BATCH < len(cells):
            time.sleep(WEATHER_PAUSE_S)
    log.info("Погода для %d клітинок сітки оновлена", updated)
    return updated


def _apply_weather(cells: list[RiskCell], dailies: list[dict], now: datetime) -> None:
    today = now.date()
    for cell, daily in zip(cells, dailies):
        rows = wildfire.assess(daily_from_grid(daily), today=today)
        if not rows:
            continue
        current = next((r for r in rows if r.day == today), rows[-1])
        forecast = [r for r in rows if r.forecast]
        dry = 0
        for r in reversed([r for r in rows if not r.forecast]):
            if r.precip >= wildfire.RAIN_RESET_MM:
                break
            dry += 1
        cell.nesterov = current.nesterov
        cell.fire_class = current.fire_class
        cell.forecast_class = max((r.fire_class for r in forecast), default=current.fire_class)
        cell.t_max = current.t_max
        cell.heatwave = current.heatwave
        cell.dry_days = dry
        cell.weather_at = now


def update_levels(db: Session, region: Region) -> list[RiskCell]:
    """Перераховує супутникову та новинну складові і підсумковий рівень для кожної клітинки."""
    ensure_cells(db, region)
    now = datetime.now(timezone.utc)
    hot, front = Counter(), Counter()
    frp: dict[str, float] = defaultdict(float)
    front_line = latest_front_line(db)
    for h in db.scalars(select(FireHotspot).where(FireHotspot.detected_at > now - timedelta(hours=48))):
        c = region.cell_for(h.latitude, h.longitude)
        if c:
            hot[c.id] += 1
            frp[c.id] += h.frp or 0
            if conflict.near_front(h.latitude, h.longitude, front_line):
                front[c.id] += 1
    alert_hours = oblast_alert_hours(db, now)
    nature, attack = Counter(), Counter()
    for n in db.scalars(
        select(NewsEvent).where(NewsEvent.published_at > now - timedelta(hours=72), NewsEvent.lat.is_not(None))
    ):
        c = region.cell_for(n.lat, n.lon)
        if c:
            (nature if n.category == "nature" else attack)[c.id] += 1

    cells = db.scalars(select(RiskCell)).all()
    for cell in cells:
        cell.hotspots_48h = hot.get(cell.id, 0)
        cell.frp_48h = round(frp.get(cell.id, 0.0), 1)
        cell.news_nature_72h = nature.get(cell.id, 0)
        cell.news_attack_72h = attack.get(cell.id, 0)
        cell.front_hotspots_48h = front.get(cell.id, 0)
        cell.alert_hours_24h = alert_hours.get(cell.oblast, 0.0) if cell.country == "UKR" else 0.0
        cell.level = compose_level(
            cell.fire_class, cell.heatwave, cell.hotspots_48h, cell.news_nature_72h, cell.news_attack_72h,
            cell.front_hotspots_48h, cell.alert_hours_24h,
        )
        cell.updated_at = now
    db.commit()
    return cells


def latest_front_line(db: Session) -> str | None:
    row = db.scalars(select(FrontLine).order_by(FrontLine.fetched_at.desc()).limit(1)).first()
    return row.geojson if row else None


def oblast_alert_hours(db: Session, now: datetime) -> dict[str, float]:
    """Години повітряної тривоги за останні 24 год по кожній області."""
    since = now - timedelta(hours=24)
    by_oblast: dict[str, list[AirAlertEvent]] = defaultdict(list)
    for e in db.scalars(
        select(AirAlertEvent).where((AirAlertEvent.ended_at.is_(None)) | (AirAlertEvent.ended_at > since))
    ):
        by_oblast[e.oblast].append(e)
    return {k: conflict.alert_hours(v, since, now) for k, v in by_oblast.items()}


def region_key(cell: RiskCell) -> str:
    return f"UKR:{cell.oblast}" if cell.country == "UKR" and cell.oblast else cell.country


def region_names(key: str, region: Region) -> tuple[str, str]:
    if key.startswith("UKR:"):
        o = region.oblasts.get(key[4:])
        if o:
            return o["name"], f"{o['name_en']} region, Ukraine"
    uk, en = COUNTRY_NAMES.get(key, (key, key))
    if key != "UKR":
        return f"{uk} (до 50 км від кордону)", f"{en} (within 50 km of the border)"
    return uk, en


def zone_alerts(db: Session, region: Region, cells: list[RiskCell], min_level: int = 4) -> list[Alert]:
    """Одне сповіщення на область/країну, якщо є зони рівня ≥ min_level (антидублювання 12 год)."""
    groups: dict[str, list[RiskCell]] = defaultdict(list)
    for c in cells:
        if c.level >= min_level:
            groups[region_key(c)].append(c)
    now = datetime.now(timezone.utc)
    created = []
    for key, group in groups.items():
        top = max(c.level for c in group)
        recent = db.execute(
            select(Alert.id).where(
                Alert.region_key == key,
                Alert.kind == "zone_risk",
                Alert.value >= top,
                Alert.measured_at > now - timedelta(hours=12),
            )
        ).first()
        if recent:
            continue
        hotspots = sum(c.hotspots_48h for c in group)
        news = sum(c.news_nature_72h + c.news_attack_72h for c in group)
        name_uk, name_en = region_names(key, region)
        alert = Alert(
            region_key=key,
            parameter="risk",
            kind="zone_risk",
            severity="critical" if top == 5 else "warning",
            value=top,
            measured_at=now,
            message=(
                f"{name_uk}: ризик пожеж {ROMAN[top]} рівня у {len(group)} зон(і). "
                f"Супутникових осередків: {hotspots}, новин про пожежі: {news}"
            ),
            message_en=(
                f"{name_en}: wildfire risk level {ROMAN[top]} in {len(group)} zone(s). "
                f"Satellite hotspots: {hotspots}, fire news: {news}"
            ),
        )
        db.add(alert)
        created.append(alert)
    db.commit()
    return created
