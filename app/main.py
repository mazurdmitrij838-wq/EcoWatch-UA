"""FastAPI-застосунок: REST API, планувальник збору даних, веб-дашборд."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import analysis, api_drones, api_push, api_risk, conflict, risk
from .collector import (ConflictSources, collect_all, collect_conflict, collect_station, raise_zone_alerts,
                        update_risk)
from .news import ShukachNewsSource
from .config import settings
from .db import SessionLocal, get_db, init_db
from .models import Alert, FireHotspot, Measurement, Station
from .parameters import PARAMETERS, unit_en
from .region import get_region
from .schemas import (
    AlertOut,
    ChangeOut,
    CollectOut,
    HotspotOut,
    ParameterOut,
    RiskReportOut,
    SeriesOut,
    StationCreate,
    StationOut,
    SummaryItem,
    TrendOut,
)
from .sources import OpenMeteoSource

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("eco-monitor")

STATIC_DIR = Path(__file__).parent / "static"


def seed_stations() -> None:
    with SessionLocal() as db:
        if db.scalar(select(func.count(Station.id))):
            return
        for name, lat, lon in settings.default_stations:
            db.add(Station(name=name, latitude=lat, longitude=lon))
        db.commit()
        log.info("Створено %d станцій за замовчуванням", len(settings.default_stations))


async def scheduler_loop(app: FastAPI) -> None:
    interval = settings.collect_interval_minutes * 60
    while True:
        try:
            await asyncio.to_thread(run_collection, app)
        except Exception:
            log.exception("Помилка планового збору")
        await asyncio.sleep(interval)


async def fast_loop(app: FastAPI) -> None:
    """Оперативні дані (Telegram, повітряні тривоги) — частіше за основний збір."""
    await asyncio.sleep(60)  # основний збір стартує першим
    while True:
        try:
            await asyncio.to_thread(run_fast_collection, app)
        except Exception:
            log.exception("Помилка оперативного збору")
        await asyncio.sleep(settings.fast_interval_minutes * 60)


def run_collection(app: FastAPI) -> None:
    with SessionLocal() as db:
        collect_all(db, app.state.source, news_source=app.state.news_source,
                    conflict_sources=app.state.conflict_sources)


def run_fast_collection(app: FastAPI) -> None:
    if app.state.conflict_sources is None:
        return
    with SessionLocal() as db:
        collect_conflict(db, app.state.conflict_sources)
        region = get_region()
        raise_zone_alerts(db, region, risk.update_levels(db, region))


def make_conflict_sources() -> ConflictSources | None:
    if not settings.conflict_enabled:
        log.info("Блок «Пожежі від обстрілів» вимкнено (CONFLICT_ENABLED=false)")
        return None
    return ConflictSources(
        telegram=conflict.TelegramSource(conflict.parse_channels(settings.telegram_channels)),
        alerts=conflict.AirAlertSource(),
        front=conflict.FrontLineSource(),
    )


def make_news_source():
    if not settings.shukach_db_url:
        log.info("Моніторинг ЗМІ вимкнено (SHUKACH_DB_URL не задано)")
        return None
    return ShukachNewsSource(settings.shukach_db_url, settings.shukach_sphinx_host, settings.shukach_sphinx_port)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if settings.seed_default_stations:
        seed_stations()
    if not hasattr(app.state, "source"):
        app.state.source = OpenMeteoSource()
    if not hasattr(app.state, "news_source"):
        app.state.news_source = make_news_source()
    if not hasattr(app.state, "conflict_sources"):
        app.state.conflict_sources = make_conflict_sources()
    tasks = [asyncio.create_task(scheduler_loop(app)), asyncio.create_task(fast_loop(app))] if settings.scheduler_enabled else []
    yield
    for task in tasks:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


app = FastAPI(
    title="EcoWatch UA — Extreme Heat & Wildfire Monitor",
    description="Моніторинг спеки, пожежної небезпеки, пожеж і якості повітря в Україні.",
    version="1.0.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(api_risk.router)
app.include_router(api_drones.router)
app.include_router(api_push.router)


def _get_station(db: Session, station_id: int) -> Station:
    station = db.get(Station, station_id)
    if station is None:
        raise HTTPException(404, "Станцію не знайдено")
    return station


def _check_parameter(parameter: str) -> None:
    if parameter not in PARAMETERS:
        raise HTTPException(422, f"Невідомий показник: {parameter}")


# ------------------------------------------------------------------ сторінки

@app.get("/", include_in_schema=False)
def risk_map_page():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/stations", include_in_schema=False)
def stations_page():
    return FileResponse(STATIC_DIR / "stations.html")


@app.get("/drones", include_in_schema=False)
def drones_page():
    return FileResponse(STATIC_DIR / "drones.html")


@app.get("/about", include_in_schema=False)
def about_page():
    return FileResponse(STATIC_DIR / "about.html")


# ------------------------------------------------------------------ мобільний додаток (PWA / Android)

@app.get("/manifest.webmanifest", include_in_schema=False)
def manifest():
    return FileResponse(STATIC_DIR / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js", include_in_schema=False)
def service_worker():
    # Service worker має лежати в корені сайту, щоб керувати всіма сторінками; не кешувати його самого.
    return FileResponse(STATIC_DIR / "sw.js", media_type="text/javascript",
                        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})


@app.get("/offline", include_in_schema=False)
def offline_page():
    return FileResponse(STATIC_DIR / "offline.html")


@app.get("/.well-known/assetlinks.json", include_in_schema=False)
def asset_links():
    """Підтвердження для Android-додатка (TWA): тоді він відкривається без адресного рядка браузера."""
    prints = [p.strip() for p in settings.twa_sha256.split(",") if p.strip()]
    if not settings.twa_package or not prints:
        return []
    return [{
        "relation": ["delegate_permission/common.handle_all_urls"],
        "target": {"namespace": "android_app", "package_name": settings.twa_package,
                   "sha256_cert_fingerprints": prints},
    }]


@app.get("/health")
def health(db: Session = Depends(get_db)):
    last = db.scalar(select(func.max(Measurement.measured_at)))
    return {"status": "ok", "last_measurement": last}


# ------------------------------------------------------------------ довідники

@app.get("/api/parameters", response_model=list[ParameterOut])
def list_parameters():
    return [
        ParameterOut(
            code=p.code,
            label=p.label,
            label_en=p.label_en,
            unit=p.unit,
            unit_en=unit_en(p.unit),
            limit=p.limit,
            limit_window_hours=p.limit_window_hours,
            limit_note=p.limit_note,
            limit_note_en=p.limit_note_en,
        )
        for p in PARAMETERS.values()
    ]


# ------------------------------------------------------------------ станції

@app.get("/api/stations", response_model=list[StationOut])
def list_stations(db: Session = Depends(get_db)):
    return db.scalars(select(Station).order_by(Station.name)).all()


@app.post("/api/stations", response_model=StationOut, status_code=201)
def create_station(payload: StationCreate, db: Session = Depends(get_db)):
    station = Station(name=payload.name.strip(), latitude=payload.latitude, longitude=payload.longitude)
    db.add(station)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Станція з такою назвою вже існує")
    db.refresh(station)
    return station


@app.delete("/api/stations/{station_id}", status_code=204)
def delete_station(station_id: int, db: Session = Depends(get_db)):
    station = _get_station(db, station_id)
    db.execute(delete(Measurement).where(Measurement.station_id == station_id))
    db.execute(delete(Alert).where(Alert.station_id == station_id))
    db.delete(station)
    db.commit()


@app.get("/api/stations/{station_id}/summary", response_model=list[SummaryItem])
def station_summary(station_id: int, db: Session = Depends(get_db)):
    _get_station(db, station_id)
    return analysis.station_summary(db, station_id)


@app.get("/api/stations/{station_id}/measurements", response_model=SeriesOut)
def station_measurements(
    station_id: int,
    parameter: str,
    hours: int = Query(168, ge=1, le=24 * 92),
    db: Session = Depends(get_db),
):
    _get_station(db, station_id)
    _check_parameter(parameter)
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    series = analysis.get_series(db, station_id, parameter, since)
    p = PARAMETERS[parameter]
    return SeriesOut(
        station_id=station_id,
        parameter=parameter,
        unit=p.unit,
        limit=p.limit,
        points=[{"t": t, "v": v} for t, v in series],
    )


@app.get("/api/stations/{station_id}/trend", response_model=TrendOut)
def station_trend(
    station_id: int,
    parameter: str,
    days: int = Query(7, ge=1, le=45),
    db: Session = Depends(get_db),
):
    _get_station(db, station_id)
    _check_parameter(parameter)
    trend = analysis.station_trend(db, station_id, parameter, days)
    if trend is None:
        raise HTTPException(404, "Недостатньо даних для оцінки тренду")
    return TrendOut(station_id=station_id, parameter=parameter, days=days, **trend.__dict__)


# ------------------------------------------------------------------ спека та пожежі

@app.get("/api/stations/{station_id}/heat-fire", response_model=RiskReportOut)
def heat_fire_report(
    request: Request,
    station_id: int,
    start: date | None = None,
    end: date | None = None,
    db: Session = Depends(get_db),
):
    """Індекс пожежної небезпеки Нестерова, жаркі дні, хвилі спеки, тропічні ночі.

    За замовчуванням: останні 30 діб + прогноз на 7 діб. Підтримуються дати з 1940 року (архів ERA5).
    """
    station = _get_station(db, station_id)
    today = datetime.now(timezone.utc).date()
    end = end or today + timedelta(days=7)
    start = start or today - timedelta(days=30)
    if start > end:
        raise HTTPException(422, "start має бути не пізніше end")
    if (end - start).days > 400:
        raise HTTPException(422, "Період не може перевищувати 400 діб")
    if start < date(1940, 1, 1) or end > today + timedelta(days=15):
        raise HTTPException(422, "Дати мають бути в межах 1940-01-01 … сьогодні + 15 діб")
    try:
        rows, summary = analysis.risk_report(
            request.app.state.source, station.latitude, station.longitude, start, end, today
        )
    except Exception as exc:
        log.exception("Помилка отримання погодних даних")
        raise HTTPException(502, f"Джерело погодних даних недоступне: {exc}")
    return RiskReportOut(
        station_id=station_id,
        start=start,
        end=end,
        summary=summary.__dict__,
        days=[r.__dict__ for r in rows],
    )


@app.get("/api/fires", response_model=list[HotspotOut])
def list_fires(hours: int = Query(72, ge=1, le=24 * 30), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    return db.scalars(
        select(FireHotspot).where(FireHotspot.detected_at > since).order_by(FireHotspot.detected_at.desc())
    ).all()


# ------------------------------------------------------------------ зміни та сповіщення

@app.get("/api/changes", response_model=list[ChangeOut])
def changes(days: int = Query(7, ge=1, le=45), db: Session = Depends(get_db)):
    return analysis.changes_overview(db, days)


@app.get("/api/alerts", response_model=list[AlertOut])
def list_alerts(
    station_id: int | None = None,
    acknowledged: bool | None = None,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    stmt = select(Alert).order_by(Alert.measured_at.desc(), Alert.id.desc()).limit(limit)
    if station_id is not None:
        stmt = stmt.where(Alert.station_id == station_id)
    if acknowledged is not None:
        stmt = stmt.where(Alert.acknowledged.is_(acknowledged))
    return db.scalars(stmt).all()


@app.post("/api/alerts/{alert_id}/ack", response_model=AlertOut)
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(404, "Сповіщення не знайдено")
    alert.acknowledged = True
    db.commit()
    return alert


# ------------------------------------------------------------------ збір даних

@app.post("/api/collect", response_model=list[CollectOut])
def trigger_collect(
    request: Request,
    station_id: int | None = None,
    past_days: int | None = Query(None, ge=0, le=92),
    db: Session = Depends(get_db),
):
    source = request.app.state.source
    if station_id is not None:
        results = [collect_station(db, _get_station(db, station_id), source, past_days)]
    else:
        # Захист від надто частих запусків (ліміти Open-Meteo / NASA): не частіше ніж раз на 5 хв.
        global _last_full_collect
        now = time.monotonic()
        if now - _last_full_collect < 300:
            update_risk(db, source)
            return []
        _last_full_collect = now
        results = collect_all(db, source, past_days, news_source=request.app.state.news_source,
                              conflict_sources=request.app.state.conflict_sources)
    return [CollectOut(**r.__dict__) for r in results]


_last_full_collect = -1e9
