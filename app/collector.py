"""Збір даних (супутник, ЗМІ, станції, погода для сітки) і збереження в БД."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from . import conflict
from . import news as news_mod
from . import push, risk
from .analysis import evaluate_station
from .config import settings
from .models import AirAlertEvent, FireHotspot, FrontLine, Measurement, NewsEvent, Station
from .region import get_region
from .sources import DataSource, Hotspot, Reading

log = logging.getLogger(__name__)

CHUNK = 1000


@dataclass
class CollectResult:
    station_id: int
    station_name: str
    fetched: int = 0
    inserted: int = 0
    alerts: int = 0
    error: str | None = None


def _insert_stmt(db: Session):
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    elif dialect == "sqlite":
        from sqlalchemy.dialects.sqlite import insert
    else:  # pragma: no cover
        raise RuntimeError(f"Непідтримувана СУБД: {dialect}")
    return insert


def store_readings(db: Session, station_id: int, readings: list[Reading]) -> int:
    """Ідемпотентне збереження: повторні (станція, показник, час) ігноруються."""
    if not readings:
        return 0
    insert = _insert_stmt(db)
    rows = [
        {
            "station_id": station_id,
            "parameter": r.parameter,
            "value": r.value,
            "measured_at": r.measured_at,
            "source": r.source,
        }
        for r in readings
    ]
    inserted = 0
    for i in range(0, len(rows), CHUNK):
        stmt = (
            insert(Measurement)
            .values(rows[i : i + CHUNK])
            .on_conflict_do_nothing(index_elements=["station_id", "parameter", "measured_at"])
        )
        inserted += max(db.execute(stmt).rowcount or 0, 0)
    db.commit()
    return inserted


def store_hotspots(db: Session, hotspots: list[Hotspot]) -> int:
    if not hotspots:
        return 0
    insert = _insert_stmt(db)
    rows = [h.__dict__ for h in hotspots]
    inserted = 0
    for i in range(0, len(rows), CHUNK):
        stmt = (
            insert(FireHotspot)
            .values(rows[i : i + CHUNK])
            .on_conflict_do_nothing(index_elements=["latitude", "longitude", "detected_at", "satellite"])
        )
        inserted += max(db.execute(stmt).rowcount or 0, 0)
    db.commit()
    return inserted


def collect_hotspots(db: Session, source: DataSource) -> int:
    try:
        hotspots = source.fetch_hotspots()
        inserted = store_hotspots(db, hotspots)
        log.info("FIRMS: отримано %d осередків у регіоні, нових %d", len(hotspots), inserted)
        return inserted
    except Exception:
        db.rollback()
        log.exception("Помилка збору осередків пожеж")
        return 0


def collect_station(
    db: Session, station: Station, source: DataSource, past_days: int | None = None
) -> CollectResult:
    result = CollectResult(station.id, station.name)
    if past_days is None:
        has_data = db.execute(select(exists().where(Measurement.station_id == station.id))).scalar()
        past_days = 1 if has_data else settings.backfill_days
    try:
        readings = source.fetch(station.latitude, station.longitude, past_days)
        result.fetched = len(readings)
        result.inserted = store_readings(db, station.id, readings)
        result.alerts = len(evaluate_station(db, station))
    except Exception as exc:  # одна станція не повинна зупиняти весь збір
        db.rollback()
        log.exception("Помилка збору для станції %s", station.name)
        result.error = str(exc)
    return result


def collect_news(db: Session, news_source, hours: int = 72, label: str = "Шукач") -> int:
    """Новини про пожежі (Шукач або Telegram) → класифікація → геоприв'язка → news_events."""
    if news_source is None:
        return 0
    try:
        since = datetime.now(timezone.utc) - timedelta(hours=hours)
        raw = news_source.fetch(since)
        events = news_mod.process(raw, news_mod.Geocoder(get_region()))
        ids = [e.id for e in events]
        known = set(db.scalars(select(NewsEvent.id).where(NewsEvent.id.in_(ids))).all()) if ids else set()
        added = 0
        for e in events:
            if e.id not in known:
                db.add(NewsEvent(**e.__dict__))
                added += 1
        db.commit()
        log.info("%s: знайдено %d повідомлень, про пожежі %d, нових %d", label, len(raw), len(events), added)
        return added
    except Exception:
        db.rollback()
        log.exception("Помилка моніторингу: %s", label)
        return 0


@dataclass
class ConflictSources:
    """Джерела блоку «Пожежі від обстрілів» (див. conflict.py)."""

    telegram: object | None = None
    alerts: object | None = None
    front: object | None = None


FRONT_REFRESH_HOURS = 6


def collect_air_alerts(db: Session, alert_source, now: datetime | None = None) -> int:
    """Стан тривог → події «початок–кінець». Повертає кількість активних тривог."""
    if alert_source is None:
        return 0
    now = now or datetime.now(timezone.utc)
    try:
        states = conflict.parse_alert_states(alert_source.fetch(), get_region(), now)
        open_events = {e.oblast: e for e in db.scalars(select(AirAlertEvent).where(AirAlertEvent.ended_at.is_(None)))}
        for s in states:
            ev = open_events.get(s.oblast)
            recent = s.changed_at if s.changed_at and now - timedelta(hours=24) < s.changed_at <= now else None
            if s.active and ev is None:
                db.add(AirAlertEvent(oblast=s.oblast, started_at=recent or now))
            elif not s.active and ev is not None:
                ev.ended_at = recent if recent and recent > ev.started_at else now
        db.query(AirAlertEvent).filter(AirAlertEvent.ended_at < now - timedelta(days=30)).delete()
        db.commit()
        active = sum(s.active for s in states)
        log.info("Повітряні тривоги: активні в %d областях", active)
        return active
    except Exception:
        db.rollback()
        log.exception("Помилка отримання повітряних тривог")
        return 0


def collect_front_line(db: Session, front_source, force: bool = False) -> bool:
    """Оновлює лінію фронту (не частіше ніж раз на FRONT_REFRESH_HOURS)."""
    if front_source is None:
        return False
    now = datetime.now(timezone.utc)
    last = db.scalars(select(FrontLine).order_by(FrontLine.fetched_at.desc()).limit(1)).first()
    if last and not force and now - last.fetched_at < timedelta(hours=FRONT_REFRESH_HOURS):
        return False
    try:
        data = front_source.fetch()
        line = conflict.frontline_from_deepstate(data, get_region()._raw["ukraine"])
        if line is None:
            log.warning("Лінія фронту: дані без окупованих територій — залишаю попередню")
            return False
        db.query(FrontLine).delete()
        db.add(FrontLine(geojson=json.dumps(line), source_version=str(data.get("id", "")), fetched_at=now))
        db.commit()
        log.info("Лінія фронту оновлена (DeepState %s)", data.get("id"))
        return True
    except Exception:
        db.rollback()
        log.exception("Помилка оновлення лінії фронту")
        return False


def collect_conflict(db: Session, sources: ConflictSources | None) -> None:
    """Блок «Пожежі від обстрілів»: Telegram, тривоги, лінія фронту."""
    if sources is None:
        return
    collect_news(db, sources.telegram, label="Telegram")
    collect_air_alerts(db, sources.alerts)
    collect_front_line(db, sources.front)


def update_risk(db: Session, source: DataSource, force_weather: bool = False) -> int:
    """Оновлює зони ризику; повертає кількість нових регіональних сповіщень."""
    region = get_region()
    try:
        risk.ensure_cells(db, region)
        if force_weather or risk.weather_is_stale(db):
            risk.update_weather(db, source, region, force=force_weather)
    except Exception:
        db.rollback()
        log.exception("Помилка оновлення погоди для сітки")
    return raise_zone_alerts(db, region, risk.update_levels(db, region))


def raise_zone_alerts(db: Session, region, cells) -> int:
    """Регіональні сповіщення про зони ризику + push на телефони підписників поруч."""
    alerts = risk.zone_alerts(db, region, cells)
    try:
        push.notify_zone_alerts(db, region, cells, alerts)
    except Exception:
        db.rollback()
        log.exception("Помилка push-сповіщень про зони ризику")
    return len(alerts)


def collect_all(
    db: Session, source: DataSource, past_days: int | None = None, news_source=None,
    conflict_sources: ConflictSources | None = None,
) -> list[CollectResult]:
    collect_hotspots(db, source)
    collect_news(db, news_source)
    collect_conflict(db, conflict_sources)
    stations = db.scalars(select(Station).where(Station.active.is_(True)).order_by(Station.id)).all()
    results = [collect_station(db, s, source, past_days) for s in stations]
    try:
        log.info("Зони ризику оновлено, нових регіональних сповіщень: %d", update_risk(db, source))
    except Exception:
        db.rollback()
        log.exception("Помилка оновлення зон ризику")
    log.info(
        "Збір завершено: станцій %d, нових вимірювань %d, нових сповіщень %d",
        len(results),
        sum(r.inserted for r in results),
        sum(r.alerts for r in results),
    )
    return results
