"""Майданчик для власників дронів: реєстрація, події поблизу, місії та моніторинг роботи дронів.

Принципи:
* Контакти волонтерів бачать лише координатори; публічно — ім'я/позивний і приблизне місце (~5 км).
* Виліт можливий лише після підтвердження координатором (assignment.status = approved).
* Безпека польоту оцінюється за поривами вітру на місці місії й граничним вітром кожного дрона.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .analysis import haversine_km
from .models import Assignment, DroneUpdate, FireHotspot, Mission, NewsEvent, RiskCell, Volunteer
from .region import Region

CAPABILITIES = ("video", "thermal", "extinguish", "delivery", "lighting")
FLIGHT_STATES = ("en_route", "in_flight", "on_site", "returning", "landed", "finished", "aborted")
STATES = FLIGHT_STATES + ("note",)
ACTIVE_MISSION = ("open", "active")


def new_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(24)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def approx(value: float, step: float = 0.05) -> float:
    """Округлення координат (~5 км), щоб не розкривати точну адресу волонтера."""
    return round(round(value / step) * step, 3)


def capabilities_list(raw: str) -> list[str]:
    return [c for c in (raw or "").split(",") if c in CAPABILITIES]


# ---------------------------------------------------------------- події поблизу

def nearby_events(db: Session, region: Region, lat: float, lon: float, radius_km: float) -> list[dict]:
    """Усе, що відбувається в радіусі волонтера: осередки пожеж, зони ризику IV–V, новини, місії."""
    now = datetime.now(timezone.utc)
    events: list[dict] = []

    # 1) Супутникові осередки (48 год), згруповані по клітинках сітки
    groups: dict[str, list[FireHotspot]] = {}
    for h in db.scalars(select(FireHotspot).where(FireHotspot.detected_at > now - timedelta(hours=48))):
        d = haversine_km(lat, lon, h.latitude, h.longitude)
        if d <= radius_km:
            cell = region.cell_for(h.latitude, h.longitude)
            groups.setdefault(cell.id if cell else f"{h.latitude:.2f}_{h.longitude:.2f}", []).append(h)
    for key, items in groups.items():
        strongest = max(items, key=lambda h: h.frp or 0)
        events.append(
            {
                "source": "hotspot",
                "ref": f"hot:{key}",
                "lat": strongest.latitude,
                "lon": strongest.longitude,
                "distance_km": round(haversine_km(lat, lon, strongest.latitude, strongest.longitude), 1),
                "count": len(items),
                "frp": round(sum(h.frp or 0 for h in items), 1),
                "last_seen": max(h.detected_at for h in items),
                "title": None,
            }
        )

    # 2) Зони ризику IV–V рівня
    for c in db.scalars(select(RiskCell).where(RiskCell.level >= 4)):
        d = haversine_km(lat, lon, c.lat, c.lon)
        if d <= radius_km:
            events.append(
                {"source": "zone", "ref": f"zone:{c.id}", "lat": c.lat, "lon": c.lon,
                 "distance_km": round(d, 1), "level": c.level, "title": None}
            )

    # 3) Новини про пожежі в екосистемах (72 год), прив'язані до населеного пункту
    for n in db.scalars(
        select(NewsEvent).where(
            NewsEvent.published_at > now - timedelta(hours=72),
            NewsEvent.lat.is_not(None),
            NewsEvent.category == "nature",
        )
    ):
        d = haversine_km(lat, lon, n.lat, n.lon)
        if d <= radius_km:
            events.append(
                {"source": "news", "ref": f"news:{n.id}", "lat": n.lat, "lon": n.lon, "distance_km": round(d, 1),
                 "title": n.title, "url": n.url, "place": n.place, "approximate": n.geo_method != "place",
                 "last_seen": n.published_at}
            )

    # 4) Відкриті місії
    for m in db.scalars(select(Mission).where(Mission.status.in_(ACTIVE_MISSION))):
        d = haversine_km(lat, lon, m.lat, m.lon)
        if d <= radius_km:
            events.append(
                {"source": "mission", "ref": f"mission:{m.id}", "mission_id": m.id, "lat": m.lat, "lon": m.lon,
                 "distance_km": round(d, 1), "title": m.title, "status": m.status, "kind": m.kind}
            )

    # Подія, для якої вже є місія, показується з її номером
    by_ref = {m.source_ref: m for m in db.scalars(select(Mission).where(Mission.status.in_(ACTIVE_MISSION)))}
    for e in events:
        if e["source"] != "mission" and e["ref"] in by_ref:
            e["mission_id"] = by_ref[e["ref"]].id
    events.sort(key=lambda e: e["distance_km"])
    return events


def get_or_create_mission(
    db: Session, source: str, ref: str, lat: float, lon: float, title: str, kind: str
) -> Mission:
    mission = db.scalars(
        select(Mission).where(Mission.source_ref == ref, Mission.status.in_(ACTIVE_MISSION))
    ).first()
    if mission is None:
        mission = Mission(title=title[:200], kind=kind, source=source, source_ref=ref, lat=lat, lon=lon)
        db.add(mission)
        db.flush()
    return mission


# ---------------------------------------------------------------- безпека польоту

def flight_safety(weather: dict, max_wind_ms: float | None) -> dict:
    """ok / caution / no_fly за поривами вітру, опадами та граничним вітром дрона."""
    gust = weather.get("wind_gusts_10m")
    wind = weather.get("wind_speed_10m")
    rain = weather.get("precipitation") or 0
    limit = max_wind_ms or 10.0
    reasons = []
    level = "ok"
    peak = max(v for v in (gust, wind, 0) if v is not None)
    if peak > limit:
        level = "no_fly"
        reasons.append("wind_over_limit")
    elif peak > 0.75 * limit:
        level = "caution"
        reasons.append("wind_near_limit")
    if rain >= 0.5:
        level = "caution" if level == "ok" else level
        reasons.append("precipitation")
    return {"level": level, "reasons": reasons, "limit_ms": limit}


# ---------------------------------------------------------------- дошка місії

def last_updates_by_volunteer(db: Session, mission_id: int) -> dict[int, DroneUpdate]:
    latest: dict[int, DroneUpdate] = {}
    for u in db.scalars(
        select(DroneUpdate).where(DroneUpdate.mission_id == mission_id).order_by(DroneUpdate.created_at)
    ):
        if u.volunteer_id is not None:
            latest[u.volunteer_id] = u
    return latest


def mission_board(db: Session, mission: Mission, weather: dict | None, with_contacts: bool = False) -> dict:
    assignments = db.scalars(select(Assignment).where(Assignment.mission_id == mission.id)).all()
    volunteers = {v.id: v for v in db.scalars(select(Volunteer).where(Volunteer.id.in_([a.volunteer_id for a in assignments])))}
    latest = last_updates_by_volunteer(db, mission.id)

    participants = []
    for a in assignments:
        v = volunteers.get(a.volunteer_id)
        if v is None:
            continue
        u = latest.get(v.id)
        p = {
            "assignment_id": a.id,
            "volunteer_id": v.id,
            "name": v.name,
            "drone_model": v.drone_model,
            "capabilities": capabilities_list(v.capabilities),
            "flight_time_min": v.flight_time_min,
            "max_wind_ms": v.max_wind_ms,
            "status": a.status,
            "distance_km": round(haversine_km(v.lat, v.lon, mission.lat, mission.lon), 1),
            "state": u.state if u else None,
            "lat": u.lat if u else None,
            "lon": u.lon if u else None,
            "battery_pct": u.battery_pct if u else None,
            "updated_at": u.created_at if u else None,
            "safety": flight_safety(weather or {}, v.max_wind_ms) if weather else None,
        }
        if with_contacts:
            p["contact"] = v.contact
            p["has_permit"] = v.has_permit
            p["message"] = a.message
        participants.append(p)

    names = {v.id: v.name for v in volunteers.values()}
    timeline = [
        {
            "id": u.id,
            "volunteer": names.get(u.volunteer_id, "—"),
            "state": u.state,
            "lat": u.lat,
            "lon": u.lon,
            "altitude_m": u.altitude_m,
            "battery_pct": u.battery_pct,
            "note": u.note,
            "created_at": u.created_at,
        }
        for u in db.scalars(
            select(DroneUpdate)
            .where(DroneUpdate.mission_id == mission.id)
            .order_by(DroneUpdate.created_at.desc())
            .limit(100)
        )
    ]

    now = datetime.now(timezone.utc)
    hotspots = [
        h for h in db.scalars(select(FireHotspot).where(FireHotspot.detected_at > now - timedelta(hours=48)))
        if haversine_km(mission.lat, mission.lon, h.latitude, h.longitude) <= 10
    ]
    return {
        "mission": {
            "id": mission.id,
            "title": mission.title,
            "kind": mission.kind,
            "source": mission.source,
            "source_ref": mission.source_ref,
            "lat": mission.lat,
            "lon": mission.lon,
            "status": mission.status,
            "note": mission.note,
            "created_at": mission.created_at,
            "updated_at": mission.updated_at,
        },
        "weather": weather,
        "safety": flight_safety(weather, None) if weather else None,
        "participants": participants,
        "timeline": timeline,
        "hotspots_10km": [
            {"lat": h.latitude, "lon": h.longitude, "frp": h.frp, "detected_at": h.detected_at} for h in hotspots
        ],
    }
