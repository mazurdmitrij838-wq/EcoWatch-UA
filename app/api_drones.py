"""API майданчика дронів-волонтерів і моніторингу роботи дронів у місіях."""
from __future__ import annotations

import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import drones, push
from .analysis import haversine_km
from .config import settings
from .db import get_db
from .models import Assignment, DroneUpdate, Mission, Volunteer, utcnow
from .region import get_region

router = APIRouter(prefix="/api", tags=["drone volunteers"])


# ---------------------------------------------------------------- схеми

class VolunteerIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    contact: str = Field(min_length=3, max_length=160)
    drone_model: str = Field(min_length=2, max_length=80)
    capabilities: list[str] = Field(min_length=1)
    flight_time_min: int = Field(25, ge=1, le=600)
    max_wind_ms: float = Field(10, ge=1, le=40)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    radius_km: float = Field(20, ge=1, le=150)
    available: bool = True
    has_permit: bool = False
    consent: bool = Field(description="Згода на обробку даних і правила безпеки")

    @field_validator("capabilities")
    @classmethod
    def _caps(cls, v: list[str]) -> list[str]:
        bad = [c for c in v if c not in drones.CAPABILITIES]
        if bad:
            raise ValueError(f"Невідомі можливості: {bad}")
        return v

    @field_validator("consent")
    @classmethod
    def _consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Потрібна згода з правилами")
        return v


class OfferIn(BaseModel):
    source: str = Field(pattern="^(hotspot|zone|news|mission)$")
    ref: str = Field(max_length=64)
    lat: float
    lon: float
    title: str = Field("", max_length=200)
    kind: str = Field("monitoring", pattern="^(monitoring|extinguish)$")
    message: str = Field("", max_length=500)


class UpdateIn(BaseModel):
    state: str
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    altitude_m: float | None = Field(None, ge=0, le=5000)
    battery_pct: int | None = Field(None, ge=0, le=100)
    note: str = Field("", max_length=1000)

    @field_validator("state")
    @classmethod
    def _state(cls, v: str) -> str:
        if v not in drones.STATES:
            raise ValueError(f"state має бути одним із {drones.STATES}")
        return v


class MissionIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    kind: str = Field("monitoring", pattern="^(monitoring|extinguish)$")
    note: str = Field("", max_length=2000)


class MissionPatch(BaseModel):
    status: str | None = Field(None, pattern="^(open|active|completed|cancelled)$")
    note: str | None = Field(None, max_length=2000)


class AssignmentPatch(BaseModel):
    status: str = Field(pattern="^(approved|declined)$")


# ---------------------------------------------------------------- автентифікація

def current_volunteer(
    x_volunteer_token: str = Header(..., description="Токен, отриманий під час реєстрації"),
    db: Session = Depends(get_db),
) -> Volunteer:
    v = db.scalars(select(Volunteer).where(Volunteer.token_hash == drones.hash_token(x_volunteer_token))).first()
    if v is None:
        raise HTTPException(401, "Невірний токен волонтера")
    return v


def require_coordinator(x_admin_key: str = Header(..., description="Ключ координатора")) -> None:
    if not settings.admin_key:
        raise HTTPException(403, "Функції координатора вимкнені (ADMIN_KEY не задано)")
    if not secrets.compare_digest(x_admin_key, settings.admin_key):
        raise HTTPException(403, "Невірний ключ координатора")


def volunteer_out(v: Volunteer, private: bool) -> dict:
    out = {
        "id": v.id,
        "name": v.name,
        "drone_model": v.drone_model,
        "capabilities": drones.capabilities_list(v.capabilities),
        "flight_time_min": v.flight_time_min,
        "max_wind_ms": v.max_wind_ms,
        "radius_km": v.radius_km,
        "available": v.available,
    }
    if private:
        out.update(contact=v.contact, latitude=v.lat, longitude=v.lon, has_permit=v.has_permit,
                   created_at=v.created_at, updated_at=v.updated_at)
    else:
        out.update(approx_lat=drones.approx(v.lat), approx_lon=drones.approx(v.lon))
    return out


def _weather(request: Request, lat: float, lon: float) -> dict | None:
    try:
        return request.app.state.source.fetch_current_weather(lat, lon)
    except Exception:
        return None


# ---------------------------------------------------------------- публічна частина

@router.get("/drones/public")
def public_overview(db: Session = Depends(get_db)):
    """Доступні дрони (приблизне місце, без контактів) і активні місії — для загальної карти."""
    vols = db.scalars(select(Volunteer).where(Volunteer.available.is_(True))).all()
    missions = db.scalars(select(Mission).where(Mission.status.in_(drones.ACTIVE_MISSION))).all()
    out_missions = []
    for m in missions:
        assignments = db.scalars(select(Assignment).where(Assignment.mission_id == m.id)).all()
        latest = drones.last_updates_by_volunteer(db, m.id)
        flying = sum(1 for u in latest.values() if u.state in ("en_route", "in_flight", "on_site", "returning"))
        out_missions.append(
            {"id": m.id, "title": m.title, "kind": m.kind, "status": m.status, "lat": m.lat, "lon": m.lon,
             "offered": sum(a.status == "offered" for a in assignments),
             "approved": sum(a.status == "approved" for a in assignments),
             "flying": flying, "updated_at": m.updated_at}
        )
    return {"volunteers": [volunteer_out(v, private=False) for v in vols], "missions": out_missions}


@router.get("/drones/near")
def drones_near(lat: float, lon: float, radius_km: float = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    """Скільки доступних дронів може дістатися точки (з урахуванням їхнього радіусу)."""
    count = {"total": 0, "thermal": 0, "extinguish": 0}
    for v in db.scalars(select(Volunteer).where(Volunteer.available.is_(True))):
        d = haversine_km(lat, lon, v.lat, v.lon)
        if d <= min(radius_km, v.radius_km):
            caps = drones.capabilities_list(v.capabilities)
            count["total"] += 1
            count["thermal"] += "thermal" in caps
            count["extinguish"] += "extinguish" in caps
    return count


@router.get("/missions/{mission_id}")
def mission_public(mission_id: int, request: Request, db: Session = Depends(get_db)):
    """Дошка місії: учасники (позивні), статуси дронів, стрічка оновлень, погода, безпека польоту."""
    m = db.get(Mission, mission_id)
    if m is None:
        raise HTTPException(404, "Місію не знайдено")
    return drones.mission_board(db, m, _weather(request, m.lat, m.lon))


# ---------------------------------------------------------------- волонтер

@router.post("/volunteers", status_code=201)
def register(payload: VolunteerIn, db: Session = Depends(get_db)):
    """Реєстрація. Токен показується ОДИН раз — його треба зберегти (браузер зберігає автоматично)."""
    if not get_region().in_zone(payload.latitude, payload.longitude):
        raise HTTPException(422, "Місце має бути в Україні або до 50 км від її кордону")
    token, token_hash = drones.new_token()
    v = Volunteer(
        name=payload.name.strip(),
        contact=payload.contact.strip(),
        drone_model=payload.drone_model.strip(),
        capabilities=",".join(payload.capabilities),
        flight_time_min=payload.flight_time_min,
        max_wind_ms=payload.max_wind_ms,
        lat=payload.latitude,
        lon=payload.longitude,
        radius_km=payload.radius_km,
        available=payload.available,
        has_permit=payload.has_permit,
        token_hash=token_hash,
    )
    db.add(v)
    db.commit()
    return {"id": v.id, "token": token}


@router.get("/volunteers/me")
def me(v: Volunteer = Depends(current_volunteer)):
    return volunteer_out(v, private=True)


@router.put("/volunteers/me")
def update_me(payload: VolunteerIn, v: Volunteer = Depends(current_volunteer), db: Session = Depends(get_db)):
    if not get_region().in_zone(payload.latitude, payload.longitude):
        raise HTTPException(422, "Місце має бути в Україні або до 50 км від її кордону")
    v.name, v.contact, v.drone_model = payload.name.strip(), payload.contact.strip(), payload.drone_model.strip()
    v.capabilities = ",".join(payload.capabilities)
    v.flight_time_min, v.max_wind_ms = payload.flight_time_min, payload.max_wind_ms
    v.lat, v.lon, v.radius_km = payload.latitude, payload.longitude, payload.radius_km
    v.available, v.has_permit = payload.available, payload.has_permit
    v.updated_at = utcnow()
    db.commit()
    return volunteer_out(v, private=True)


@router.delete("/volunteers/me", status_code=204)
def delete_me(v: Volunteer = Depends(current_volunteer), db: Session = Depends(get_db)):
    """Видалення всіх своїх даних (право на забуття)."""
    for a in db.scalars(select(Assignment).where(Assignment.volunteer_id == v.id)):
        db.delete(a)
    for u in db.scalars(select(DroneUpdate).where(DroneUpdate.volunteer_id == v.id)):
        u.volunteer_id = None
    db.delete(v)
    db.commit()


@router.get("/volunteers/me/events")
def my_events(v: Volunteer = Depends(current_volunteer), db: Session = Depends(get_db)):
    """Що відбувається в моєму радіусі + мої місії."""
    events = drones.nearby_events(db, get_region(), v.lat, v.lon, v.radius_km)
    mine = []
    for a in db.scalars(select(Assignment).where(Assignment.volunteer_id == v.id)):
        m = db.get(Mission, a.mission_id)
        if m:
            mine.append({"mission_id": m.id, "title": m.title, "status": m.status, "kind": m.kind,
                         "assignment_status": a.status, "lat": m.lat, "lon": m.lon,
                         "distance_km": round(haversine_km(v.lat, v.lon, m.lat, m.lon), 1)})
    mine.sort(key=lambda x: (x["status"] not in drones.ACTIVE_MISSION, x["distance_km"]))
    return {"events": events, "missions": mine}


@router.post("/volunteers/me/offer", status_code=201)
def offer_help(payload: OfferIn, v: Volunteer = Depends(current_volunteer), db: Session = Depends(get_db)):
    """«Можу допомогти»: створює місію для події (або приєднує до наявної) зі статусом offered."""
    if haversine_km(v.lat, v.lon, payload.lat, payload.lon) > v.radius_km + 5:
        raise HTTPException(422, "Подія поза вашим радіусом")
    if payload.source == "mission":
        mission = db.get(Mission, int(payload.ref.split(":")[-1]))
        if mission is None or mission.status not in drones.ACTIVE_MISSION:
            raise HTTPException(404, "Місію не знайдено або її закрито")
    else:
        titles = {"hotspot": "Осередок пожежі (супутник)", "zone": "Зона високого ризику пожеж", "news": "Пожежа за даними ЗМІ"}
        mission = drones.get_or_create_mission(
            db, payload.source, payload.ref, payload.lat, payload.lon, payload.title or titles[payload.source], payload.kind
        )
    a = db.scalars(select(Assignment).where(Assignment.mission_id == mission.id, Assignment.volunteer_id == v.id)).first()
    if a is None:
        a = Assignment(mission_id=mission.id, volunteer_id=v.id, message=payload.message)
        db.add(a)
    elif a.status in ("withdrawn", "declined"):
        a.status, a.message, a.updated_at = "offered", payload.message, utcnow()
    mission.updated_at = utcnow()
    db.commit()
    return {"mission_id": mission.id, "assignment_id": a.id, "status": a.status}


@router.post("/missions/{mission_id}/withdraw")
def withdraw(mission_id: int, v: Volunteer = Depends(current_volunteer), db: Session = Depends(get_db)):
    a = db.scalars(select(Assignment).where(Assignment.mission_id == mission_id, Assignment.volunteer_id == v.id)).first()
    if a is None:
        raise HTTPException(404, "Ви не берете участі в цій місії")
    a.status, a.updated_at = "withdrawn", utcnow()
    db.commit()
    return {"status": a.status}


@router.post("/missions/{mission_id}/updates", status_code=201)
def post_update(
    mission_id: int, payload: UpdateIn, v: Volunteer = Depends(current_volunteer), db: Session = Depends(get_db)
):
    """Оновлення стану дрона (вручну або автоматична телеметрія). Політні стани — лише після підтвердження."""
    m = db.get(Mission, mission_id)
    if m is None:
        raise HTTPException(404, "Місію не знайдено")
    a = db.scalars(select(Assignment).where(Assignment.mission_id == mission_id, Assignment.volunteer_id == v.id)).first()
    if a is None:
        raise HTTPException(403, "Спочатку запропонуйте допомогу в цій місії")
    if payload.state in drones.FLIGHT_STATES and a.status != "approved":
        raise HTTPException(403, "Виліт ще не підтверджено координатором")
    if m.status not in drones.ACTIVE_MISSION:
        raise HTTPException(409, "Місію закрито")
    u = DroneUpdate(mission_id=m.id, volunteer_id=v.id, **payload.model_dump())
    db.add(u)
    if payload.state in ("en_route", "in_flight", "on_site") and m.status == "open":
        m.status = "active"
    m.updated_at = utcnow()
    db.commit()
    return {"id": u.id, "mission_status": m.status}


# ---------------------------------------------------------------- координатор

@router.get("/coordinator/volunteers", dependencies=[Depends(require_coordinator)])
def coord_volunteers(db: Session = Depends(get_db)):
    return [volunteer_out(v, private=True) for v in db.scalars(select(Volunteer).order_by(Volunteer.id))]


@router.get("/coordinator/nearby", dependencies=[Depends(require_coordinator)])
def coord_nearby(lat: float, lon: float, radius_km: float = Query(50, ge=1, le=300), db: Session = Depends(get_db)):
    """Найближчі доступні дрони до точки (з контактами) — для швидкого виклику."""
    out = []
    for v in db.scalars(select(Volunteer).where(Volunteer.available.is_(True))):
        d = haversine_km(lat, lon, v.lat, v.lon)
        if d <= radius_km:
            out.append({**volunteer_out(v, private=True), "distance_km": round(d, 1), "within_own_radius": d <= v.radius_km})
    out.sort(key=lambda x: x["distance_km"])
    return out


@router.get("/coordinator/missions", dependencies=[Depends(require_coordinator)])
def coord_missions(
    request: Request, status: str | None = Query(None, pattern="^(open|active|completed|cancelled)$"),
    db: Session = Depends(get_db),
):
    stmt = select(Mission).order_by(Mission.updated_at.desc()).limit(100)
    if status:
        stmt = stmt.where(Mission.status == status)
    return [drones.mission_board(db, m, None, with_contacts=True) for m in db.scalars(stmt)]


@router.post("/coordinator/missions", status_code=201, dependencies=[Depends(require_coordinator)])
def coord_create_mission(payload: MissionIn, db: Session = Depends(get_db)):
    m = Mission(title=payload.title, kind=payload.kind, source="manual",
                source_ref=f"manual:{datetime.now(timezone.utc).timestamp():.0f}",
                lat=payload.lat, lon=payload.lon, note=payload.note)
    db.add(m)
    db.commit()
    push.notify_new_mission(db, m)
    return {"id": m.id}


@router.patch("/coordinator/missions/{mission_id}", dependencies=[Depends(require_coordinator)])
def coord_patch_mission(mission_id: int, payload: MissionPatch, db: Session = Depends(get_db)):
    m = db.get(Mission, mission_id)
    if m is None:
        raise HTTPException(404, "Місію не знайдено")
    if payload.status:
        m.status = payload.status
    if payload.note is not None:
        m.note = payload.note
    m.updated_at = utcnow()
    db.add(DroneUpdate(mission_id=m.id, volunteer_id=None, state="note",
                       note=f"[координатор] статус: {m.status}" + (f" — {m.note}" if payload.note else "")))
    db.commit()
    return {"id": m.id, "status": m.status, "note": m.note}


@router.post("/coordinator/assignments/{assignment_id}", dependencies=[Depends(require_coordinator)])
def coord_assignment(assignment_id: int, payload: AssignmentPatch, db: Session = Depends(get_db)):
    a = db.get(Assignment, assignment_id)
    if a is None:
        raise HTTPException(404, "Заявку не знайдено")
    a.status, a.updated_at = payload.status, utcnow()
    v = db.get(Volunteer, a.volunteer_id)
    verdict = "виліт ПІДТВЕРДЖЕНО" if payload.status == "approved" else "заявку відхилено"
    db.add(DroneUpdate(mission_id=a.mission_id, volunteer_id=None, state="note",
                       note=f"[координатор] {v.name if v else '—'}: {verdict}"))
    db.commit()
    push.notify_assignment(db, a)
    return {"id": a.id, "status": a.status}
