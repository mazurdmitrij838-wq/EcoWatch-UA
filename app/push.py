"""Push-сповіщення на телефон (Web Push): ризик пожежі поруч, нові місії, рішення координатора.

Сповіщення надсилаються у фоновому потоці, щоб не гальмувати збір даних і відповіді API.
Підписки, які браузер скасував (HTTP 404/410), видаляються автоматично.
"""
from __future__ import annotations

import json
import logging
import threading
from dataclasses import asdict, dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .analysis import haversine_km
from .config import settings
from .db import SessionLocal
from .models import Assignment, Mission, PushSubscription, RiskCell, Volunteer, utcnow
from .region import Region
from .risk import ROMAN, region_key, region_names

log = logging.getLogger(__name__)

CELL_HALF_DIAGONAL_KM = 35  # клітинка 0,5° × 0,5°: від центру до кута ≈ 35 км
BACKGROUND = True  # у тестах — False (надсилання одразу)


@dataclass
class Message:
    title: str
    body: str
    url: str = "/"
    tag: str = "ecowatch"


def enabled() -> bool:
    return bool(settings.vapid_public_key and settings.vapid_private_key)


def _webpush(subscription_info: dict, payload: str) -> int | None:
    """Надсилає одне сповіщення. None — успіх, інакше HTTP-код помилки (-1 — мережа)."""
    from pywebpush import WebPushException, webpush

    try:
        webpush(subscription_info, payload, vapid_private_key=settings.vapid_private_key,
                vapid_claims={"sub": settings.vapid_subject}, ttl=6 * 3600, timeout=10)
        return None
    except WebPushException as exc:
        return exc.response.status_code if exc.response is not None else -1
    except Exception:
        log.exception("Push: помилка надсилання")
        return -1


sender = _webpush  # тести підміняють


def _run(jobs: list[tuple[int, dict, str]]) -> None:
    gone = []
    for sub_id, info, payload in jobs:
        code = sender(info, payload)
        if code in (404, 410):
            gone.append(sub_id)
        elif code:
            log.warning("Push: підписка %s — помилка %s", sub_id, code)
    if gone:
        with SessionLocal() as db:
            db.execute(delete(PushSubscription).where(PushSubscription.id.in_(gone)))
            db.commit()
        log.info("Push: видалено %d неактивних підписок", len(gone))


def dispatch(db: Session, items: list[tuple[PushSubscription, Message]]) -> int:
    if not items or not enabled():
        return 0
    now = utcnow()
    jobs = []
    for sub, msg in items:
        info = {"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}}
        jobs.append((sub.id, info, json.dumps(asdict(msg), ensure_ascii=False)))
        sub.last_sent_at = now
    db.commit()
    if BACKGROUND:
        threading.Thread(target=_run, args=(jobs,), daemon=True, name="push").start()
    else:
        _run(jobs)
    log.info("Push: надіслано %d сповіщень", len(jobs))
    return len(jobs)


# ------------------------------------------------------------------ тексти

def _zone_message(sub: PushSubscription, cells: list[RiskCell], region: Region) -> Message:
    top = max(c.level for c in cells)
    keys = list(dict.fromkeys(region_key(c) for c in sorted(cells, key=lambda c: -c.level)))
    names = [region_names(k, region)[0 if sub.lang == "uk" else 1] for k in keys[:3]]
    where = ", ".join(names) + ("…" if len(keys) > 3 else "")
    near = ""
    if sub.lat is not None:
        d = min(haversine_km(sub.lat, sub.lon, c.lat, c.lon) for c in cells)
        near = f" ~{d:.0f} км від вас." if sub.lang == "uk" else f" ~{d:.0f} km from you."
    if sub.lang == "uk":
        title = f"🔥 Ризик пожежі {ROMAN[top]} рівня" + (" поруч" if sub.lat is not None else "")
        body = f"{where}: зон високого ризику — {len(cells)}.{near} Відкрийте карту."
    else:
        title = f"🔥 Wildfire risk level {ROMAN[top]}" + (" near you" if sub.lat is not None else "")
        body = f"{where}: {len(cells)} high-risk zone(s).{near} Open the map."
    c = max(cells, key=lambda c: c.level)
    return Message(title, body, f"/?lat={c.lat}&lon={c.lon}", tag="zone-risk")


def notify_zone_alerts(db: Session, region: Region, cells: list[RiskCell], alerts: list) -> int:
    """Після нових регіональних сповіщень zone_risk — push підписникам, чиє місце поруч із цими зонами."""
    if not alerts or not enabled():
        return 0
    keys = {a.region_key for a in alerts}
    hot = [c for c in cells if c.level >= 4 and region_key(c) in keys]
    items = []
    for sub in db.scalars(select(PushSubscription)):
        matched = [
            c for c in hot
            if c.level >= sub.min_level and (
                sub.lat is None or haversine_km(sub.lat, sub.lon, c.lat, c.lon) <= sub.radius_km + CELL_HALF_DIAGONAL_KM
            )
        ]
        if matched:
            items.append((sub, _zone_message(sub, matched, region)))
    return dispatch(db, items)


def notify_new_mission(db: Session, mission: Mission) -> int:
    """Нова місія координатора — власникам дронів, у чий радіус вона потрапляє."""
    if not enabled():
        return 0
    near: dict[int, float] = {}
    for v in db.scalars(select(Volunteer).where(Volunteer.available.is_(True))):
        d = haversine_km(v.lat, v.lon, mission.lat, mission.lon)
        if d <= v.radius_km:
            near[v.id] = d
    if not near:
        return 0
    items = []
    for sub in db.scalars(select(PushSubscription).where(PushSubscription.volunteer_id.in_(near))):
        d = near[sub.volunteer_id]
        if sub.lang == "uk":
            msg = Message(f"🚁 Нова місія поруч: {mission.title}",
                          f"{d:.0f} км від вас. Відкрийте, щоб запропонувати допомогу.")
        else:
            msg = Message(f"🚁 New mission nearby: {mission.title}", f"{d:.0f} km from you. Open to offer help.")
        msg.url, msg.tag = f"/drones#mission-{mission.id}", f"mission-{mission.id}"
        items.append((sub, msg))
    return dispatch(db, items)


def notify_assignment(db: Session, assignment: Assignment) -> int:
    """Рішення координатора щодо вильоту — власнику дрона."""
    if not enabled():
        return 0
    mission = db.get(Mission, assignment.mission_id)
    title = mission.title if mission else ""
    items = []
    for sub in db.scalars(select(PushSubscription).where(PushSubscription.volunteer_id == assignment.volunteer_id)):
        ok = assignment.status == "approved"
        if sub.lang == "uk":
            msg = Message("✅ Виліт підтверджено" if ok else "Заявку відхилено", title)
        else:
            msg = Message("✅ Flight approved" if ok else "Request declined", title)
        msg.url, msg.tag = f"/drones#mission-{assignment.mission_id}", f"mission-{assignment.mission_id}"
        items.append((sub, msg))
    return dispatch(db, items)
