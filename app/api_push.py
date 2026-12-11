"""API підписки на push-сповіщення (телефон / встановлений додаток)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import drones, push
from .config import settings
from .db import get_db
from .models import PushSubscription, Volunteer

router = APIRouter(prefix="/api/push", tags=["push notifications"])


class Keys(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=64)


class SubscriptionIn(BaseModel):
    endpoint: str = Field(pattern=r"^https://", max_length=600)
    keys: Keys


class SubscribeIn(BaseModel):
    subscription: SubscriptionIn
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    radius_km: float = Field(50, ge=5, le=500)
    min_level: int = Field(4, ge=4, le=5)
    lang: str = Field("uk", pattern="^(uk|en)$")


class EndpointIn(BaseModel):
    endpoint: str = Field(max_length=600)


def _out(s: PushSubscription) -> dict:
    return {"subscribed": True, "lat": s.lat, "lon": s.lon, "radius_km": s.radius_km,
            "min_level": s.min_level, "lang": s.lang, "volunteer": s.volunteer_id is not None}


@router.get("/key")
def public_key():
    return {"enabled": push.enabled(), "public_key": settings.vapid_public_key}


@router.post("/subscribe")
def subscribe(
    payload: SubscribeIn,
    x_volunteer_token: str | None = Header(None, description="Необов'язково: прив'язати до власника дрона"),
    db: Session = Depends(get_db),
):
    if not push.enabled():
        raise HTTPException(503, "Push-сповіщення на сервері вимкнені")
    if (payload.lat is None) != (payload.lon is None):
        raise HTTPException(422, "Потрібні обидві координати або жодної")
    sub = db.scalars(select(PushSubscription).where(PushSubscription.endpoint == payload.subscription.endpoint)).first()
    if sub is None:
        sub = PushSubscription(endpoint=payload.subscription.endpoint)
        db.add(sub)
    sub.p256dh, sub.auth = payload.subscription.keys.p256dh, payload.subscription.keys.auth
    sub.lat, sub.lon, sub.radius_km = payload.lat, payload.lon, payload.radius_km
    sub.min_level, sub.lang = payload.min_level, payload.lang
    if x_volunteer_token:
        v = db.scalars(select(Volunteer).where(Volunteer.token_hash == drones.hash_token(x_volunteer_token))).first()
        sub.volunteer_id = v.id if v else None
    db.commit()
    return _out(sub)


@router.post("/status")
def status(payload: EndpointIn, db: Session = Depends(get_db)):
    sub = db.scalars(select(PushSubscription).where(PushSubscription.endpoint == payload.endpoint)).first()
    return _out(sub) if sub else {"subscribed": False}


@router.post("/unsubscribe")
def unsubscribe(payload: EndpointIn, db: Session = Depends(get_db)):
    sub = db.scalars(select(PushSubscription).where(PushSubscription.endpoint == payload.endpoint)).first()
    if sub:
        db.delete(sub)
        db.commit()
    return {"subscribed": False}


@router.post("/test")
def test(payload: EndpointIn, db: Session = Depends(get_db)):
    """Пробне сповіщення на власний пристрій (лише на ту підписку, яку надіслав браузер)."""
    sub = db.scalars(select(PushSubscription).where(PushSubscription.endpoint == payload.endpoint)).first()
    if sub is None:
        raise HTTPException(404, "Підписку не знайдено")
    msg = (push.Message("EcoWatch UA", "Сповіщення працюють ✅", "/", "test") if sub.lang == "uk"
           else push.Message("EcoWatch UA", "Notifications work ✅", "/", "test"))
    return {"sent": push.dispatch(db, [(sub, msg)])}
