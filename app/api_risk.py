"""API карти ризиків: межі регіону, зони ризику, новини, підсумки по областях і країнах."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

import json

from . import conflict, risk
from .db import get_db
from .models import AirAlertEvent, FireHotspot, FrontLine, Measurement, Mission, NewsEvent, RiskCell, Volunteer
from .region import get_region

router = APIRouter(prefix="/api", tags=["risk map"])


@lru_cache(maxsize=1)
def _region_geojson() -> dict:
    return get_region().geojson()


@router.get("/region")
def region_geometry():
    """Межі України, зона 50 км, ділянки сусідніх країн, області (GeoJSON-геометрії)."""
    return _region_geojson()


@router.get("/risk/cells")
def risk_cells(min_level: int = Query(1, ge=1, le=5), db: Session = Depends(get_db)):
    cells = db.scalars(select(RiskCell).where(RiskCell.level >= min_level)).all()
    return [
        {
            "id": c.id,
            "lat": c.lat,
            "lon": c.lon,
            "country": c.country,
            "oblast": c.oblast,
            "level": c.level,
            "fire_class": c.fire_class,
            "forecast_class": c.forecast_class,
            "nesterov": c.nesterov,
            "t_max": c.t_max,
            "heatwave": c.heatwave,
            "dry_days": c.dry_days,
            "hotspots_48h": c.hotspots_48h,
            "frp_48h": c.frp_48h,
            "news_nature_72h": c.news_nature_72h,
            "news_attack_72h": c.news_attack_72h,
            "front_hotspots_48h": c.front_hotspots_48h,
            "alert_hours_24h": c.alert_hours_24h,
            "shelling": risk.shelling(c.news_attack_72h, c.front_hotspots_48h, c.alert_hours_24h),
            "drivers": risk.drivers(c),
            "weather_at": c.weather_at,
            "updated_at": c.updated_at,
        }
        for c in cells
    ]


@router.get("/risk/summary")
def risk_summary(db: Session = Depends(get_db)):
    """Підсумок по областях України та сусідніх країнах (50-км смуга)."""
    region = get_region()
    groups: dict[str, dict] = defaultdict(lambda: {"zones": 0, "max_level": 1, "high_zones": 0, "hotspots": 0,
                                                    "news": 0, "max_fire_class": 1, "max_forecast_class": 1})
    for c in db.scalars(select(RiskCell)):
        key = risk.region_key(c)
        g = groups[key]
        g["zones"] += 1
        g["max_level"] = max(g["max_level"], c.level)
        g["high_zones"] += c.level >= 4
        g["hotspots"] += c.hotspots_48h
        g["news"] += c.news_nature_72h + c.news_attack_72h
        g["max_fire_class"] = max(g["max_fire_class"], c.fire_class)
        g["max_forecast_class"] = max(g["max_forecast_class"], c.forecast_class)
    out = []
    for key, g in groups.items():
        name_uk, name_en = risk.region_names(key, region)
        out.append({"key": key, "name": name_uk, "name_en": name_en, **g})
    out.sort(key=lambda r: (-r["max_level"], -r["hotspots"], -r["news"], r["name"]))
    return out


@router.get("/news")
def news_events(
    hours: int = Query(72, ge=1, le=24 * 30),
    category: str | None = Query(None, pattern="^(nature|attack)$"),
    db: Session = Depends(get_db),
):
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    stmt = select(NewsEvent).where(NewsEvent.published_at > since).order_by(NewsEvent.published_at.desc()).limit(500)
    if category:
        stmt = stmt.where(NewsEvent.category == category)
    return [
        {
            "id": n.id,
            "title": n.title,
            "url": n.url,
            "source": n.source,
            "published_at": n.published_at,
            "category": n.category,
            "place": n.place,
            "lat": n.lat,
            "lon": n.lon,
            "country": n.country,
            "oblast": n.oblast,
            "geo_method": n.geo_method,
        }
        for n in db.scalars(stmt)
    ]


@router.get("/conflict")
def conflict_layer(db: Session = Depends(get_db)):
    """Блок «Пожежі від обстрілів»: лінія фронту, осередки біля фронту, тривоги по областях."""
    now = datetime.now(timezone.utc)
    front = db.scalars(select(FrontLine).order_by(FrontLine.fetched_at.desc()).limit(1)).first()
    front_text = front.geojson if front else None
    hotspots = [
        {"lat": h.latitude, "lon": h.longitude, "detected_at": h.detected_at, "frp": h.frp, "satellite": h.satellite}
        for h in db.scalars(select(FireHotspot).where(FireHotspot.detected_at > now - timedelta(hours=48)))
        if conflict.near_front(h.latitude, h.longitude, front_text)
    ]
    hours = risk.oblast_alert_hours(db, now)
    active = {e.oblast: e.started_at for e in db.scalars(select(AirAlertEvent).where(AirAlertEvent.ended_at.is_(None)))}
    region = get_region()
    alerts = [
        {"oblast": key, "name": o["name"], "name_en": o["name_en"], "active": key in active,
         "since": active.get(key), "hours_24h": hours.get(key, 0.0),
         "intense": hours.get(key, 0.0) >= conflict.ALERT_HOURS_THRESHOLD}
        for key, o in region.oblasts.items()
    ]
    alerts.sort(key=lambda a: (-a["active"], -a["hours_24h"], a["name"]))
    return {
        "front_line": json.loads(front_text) if front_text else None,
        "front_updated": front.fetched_at if front else None,
        "front_km": conflict.FRONT_KM,
        "alert_threshold_hours": conflict.ALERT_HOURS_THRESHOLD,
        "front_hotspots": hotspots,
        "alerts": alerts,
    }


@router.get("/sources")
def data_sources(request: Request, db: Session = Depends(get_db)):
    """Живий стан кожного джерела даних: скільки записів у базі й коли востаннє оновлено."""
    now = datetime.now(timezone.utc)
    by_sat = dict(db.execute(select(FireHotspot.satellite, func.count()).group_by(FireHotspot.satellite)).all())
    meas = {
        src: {"records": n, "last": last}
        for src, n, last in db.execute(
            select(Measurement.source, func.count(), func.max(Measurement.measured_at)).group_by(Measurement.source)
        ).all()
    }
    cells = db.scalars(select(RiskCell)).all()
    conflict_src = getattr(request.app.state, "conflict_sources", None)
    conflict_on = conflict_src is not None
    return {
        "firms": {
            "records": db.scalar(select(func.count()).select_from(FireHotspot)) or 0,
            "last_48h": db.scalar(select(func.count()).select_from(FireHotspot)
                                  .where(FireHotspot.detected_at > now - timedelta(hours=48))) or 0,
            "last": db.scalar(select(func.max(FireHotspot.detected_at))),
            "by_satellite": by_sat,
        },
        "grid_weather": {
            "zones": len(cells),
            "zones_with_weather": sum(1 for c in cells if c.weather_at),
            "last": max((c.weather_at for c in cells if c.weather_at), default=None),
        },
        "station_weather": meas.get("open-meteo-weather", {"records": 0, "last": None}),
        "air_quality": meas.get("open-meteo-air", {"records": 0, "last": None}),
        "shukach": {
            "enabled": getattr(request.app.state, "news_source", None) is not None,
            "records": db.scalar(select(func.count()).select_from(NewsEvent).where(NewsEvent.id > 0)) or 0,
            "last_72h": db.scalar(select(func.count()).select_from(NewsEvent)
                                  .where(NewsEvent.id > 0, NewsEvent.published_at > now - timedelta(hours=72))) or 0,
            "last": db.scalar(select(func.max(NewsEvent.published_at)).where(NewsEvent.id > 0)),
        },
        "telegram": {
            "enabled": conflict_on and getattr(conflict_src, "telegram", None) is not None,
            "channels": len(getattr(getattr(conflict_src, "telegram", None), "channels", {}) or {}),
            "records": db.scalar(select(func.count()).select_from(NewsEvent).where(NewsEvent.id < 0)) or 0,
            "last": db.scalar(select(func.max(NewsEvent.published_at)).where(NewsEvent.id < 0)),
        },
        "air_alerts": {
            "enabled": conflict_on,
            "active": db.scalar(select(func.count()).select_from(AirAlertEvent).where(AirAlertEvent.ended_at.is_(None))) or 0,
            "records": db.scalar(select(func.count()).select_from(AirAlertEvent)) or 0,
            "last": db.scalar(select(func.max(AirAlertEvent.started_at))),
        },
        "front": {
            "enabled": conflict_on,
            "last": db.scalar(select(func.max(FrontLine.fetched_at))),
            "hotspots_near": sum(c.front_hotspots_48h for c in cells),
        },
        "region": {"zones": len(cells), "places": len(get_region().places)},
        "drones": {
            "volunteers": db.scalar(select(func.count()).select_from(Volunteer)) or 0,
            "missions": db.scalar(select(func.count()).select_from(Mission)) or 0,
        },
        "risk_updated": max((c.updated_at for c in cells if c.updated_at), default=None),
    }


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    """Короткі цифри для шапки карти."""
    now = datetime.now(timezone.utc)
    cells = db.scalars(select(RiskCell)).all()
    return {
        "zones": len(cells),
        "zones_by_level": {lvl: sum(1 for c in cells if c.level == lvl) for lvl in range(1, 6)},
        "hotspots_48h": db.query(FireHotspot).filter(FireHotspot.detected_at > now - timedelta(hours=48)).count(),
        "news_72h": db.query(NewsEvent).filter(NewsEvent.published_at > now - timedelta(hours=72)).count(),
        "weather_at": max((c.weather_at for c in cells if c.weather_at), default=None),
        "updated_at": max((c.updated_at for c in cells if c.updated_at), default=None),
    }
