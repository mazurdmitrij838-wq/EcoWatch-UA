"""ORM-моделі: станції, вимірювання, сповіщення."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base, UTCDateTime


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Station(Base):
    __tablename__ = "stations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class Measurement(Base):
    __tablename__ = "measurements"
    __table_args__ = (
        UniqueConstraint("station_id", "parameter", "measured_at", name="uq_measurement"),
    )

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id", ondelete="CASCADE"), index=True)
    parameter: Mapped[str] = mapped_column(String(32))
    value: Mapped[float] = mapped_column(Float)
    measured_at: Mapped[datetime] = mapped_column(UTCDateTime)
    source: Mapped[str] = mapped_column(String(32))


class FireHotspot(Base):
    """Осередок пожежі, виявлений супутником (NASA FIRMS)."""

    __tablename__ = "fire_hotspots"
    __table_args__ = (
        UniqueConstraint("latitude", "longitude", "detected_at", "satellite", name="uq_hotspot"),
    )

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    detected_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    satellite: Mapped[str] = mapped_column(String(16))
    confidence: Mapped[str] = mapped_column(String(16))
    frp: Mapped[float | None] = mapped_column(Float, nullable=True)
    daynight: Mapped[str] = mapped_column(String(4))


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Сповіщення або для станції, або для регіону (область України / сусідня країна) — zone_risk.
    station_id: Mapped[int | None] = mapped_column(
        ForeignKey("stations.id", ondelete="CASCADE"), index=True, nullable=True
    )
    region_key: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    parameter: Mapped[str] = mapped_column(String(32))
    kind: Mapped[str] = mapped_column(String(16))  # threshold | anomaly | fire_danger | heatwave | fire_nearby | zone_risk
    severity: Mapped[str] = mapped_column(String(16))  # warning | critical
    value: Mapped[float] = mapped_column(Float)
    message: Mapped[str] = mapped_column(Text)  # українською
    message_en: Mapped[str] = mapped_column(Text, default="")
    measured_at: Mapped[datetime] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


# ====================================================================== зони ризику

class RiskCell(Base):
    """Стан клітинки сітки 0,5° × 0,5°: погодна складова + супутник + новини → рівень ризику 1–5."""

    __tablename__ = "risk_cells"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)  # "50.25_30.75"
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    country: Mapped[str] = mapped_column(String(3), index=True)
    oblast: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # погода (оновлюється раз на RISK_WEATHER_HOURS)
    weather_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    nesterov: Mapped[float] = mapped_column(Float, default=0)
    fire_class: Mapped[int] = mapped_column(Integer, default=1)
    forecast_class: Mapped[int] = mapped_column(Integer, default=1)
    t_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    heatwave: Mapped[bool] = mapped_column(Boolean, default=False)
    dry_days: Mapped[int] = mapped_column(Integer, default=0)
    # супутник і ЗМІ (оновлюються щогодини)
    hotspots_48h: Mapped[int] = mapped_column(Integer, default=0)
    frp_48h: Mapped[float] = mapped_column(Float, default=0)
    news_nature_72h: Mapped[int] = mapped_column(Integer, default=0)
    news_attack_72h: Mapped[int] = mapped_column(Integer, default=0)
    # Обстріли: супутникові осередки біля лінії фронту та години повітряної тривоги в області
    front_hotspots_48h: Mapped[int] = mapped_column(Integer, default=0)
    alert_hours_24h: Mapped[float] = mapped_column(Float, default=0)
    level: Mapped[int] = mapped_column(Integer, default=1, index=True)
    updated_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class NewsEvent(Base):
    """Новина про пожежу з системи «Шукач», прив'язана до місцевості."""

    __tablename__ = "news_events"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)  # id_news Шукача
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(120))
    published_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    category: Mapped[str] = mapped_column(String(16))  # nature | attack
    place: Mapped[str | None] = mapped_column(String(120), nullable=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    country: Mapped[str | None] = mapped_column(String(3), nullable=True)
    oblast: Mapped[str | None] = mapped_column(String(32), nullable=True)
    geo_method: Mapped[str | None] = mapped_column(String(8), nullable=True)


# ====================================================================== дрони-волонтери

class Volunteer(Base):
    """Власник дрона, готовий допомагати з моніторингом або гасінням пожеж поблизу."""

    __tablename__ = "volunteers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))  # ім'я або позивний — видно іншим учасникам місії
    contact: Mapped[str] = mapped_column(String(160))  # телефон / Telegram — бачать лише координатори
    drone_model: Mapped[str] = mapped_column(String(80))
    capabilities: Mapped[str] = mapped_column(String(120))  # video,thermal,extinguish,delivery,lighting
    flight_time_min: Mapped[int] = mapped_column(Integer, default=25)
    max_wind_ms: Mapped[float] = mapped_column(Float, default=10)  # граничний вітер для цього дрона, м/с
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    radius_km: Mapped[float] = mapped_column(Float, default=20)
    available: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    has_permit: Mapped[bool] = mapped_column(Boolean, default=False)  # є дозвіл/реєстрація на польоти
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class Mission(Base):
    """Місія навколо події: осередок пожежі, зона високого ризику, новина або ручне завдання."""

    __tablename__ = "missions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(16), default="monitoring")  # monitoring | extinguish
    source: Mapped[str] = mapped_column(String(16))  # hotspot | zone | news | manual
    source_ref: Mapped[str] = mapped_column(String(64), index=True)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(16), default="open", index=True)  # open | active | completed | cancelled
    note: Mapped[str] = mapped_column(Text, default="")  # вказівки координатора
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class Assignment(Base):
    """Участь волонтера в місії: offered → approved (координатор дозволив виліт) / declined / withdrawn."""

    __tablename__ = "assignments"
    __table_args__ = (UniqueConstraint("mission_id", "volunteer_id", name="uq_assignment"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    mission_id: Mapped[int] = mapped_column(ForeignKey("missions.id", ondelete="CASCADE"), index=True)
    volunteer_id: Mapped[int] = mapped_column(ForeignKey("volunteers.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="offered")
    message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class DroneUpdate(Base):
    """Оновлення від дрона/власника під час місії (вручну з телефона або автоматична телеметрія)."""

    __tablename__ = "drone_updates"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    mission_id: Mapped[int] = mapped_column(ForeignKey("missions.id", ondelete="CASCADE"), index=True)
    volunteer_id: Mapped[int | None] = mapped_column(
        ForeignKey("volunteers.id", ondelete="SET NULL"), index=True, nullable=True
    )
    state: Mapped[str] = mapped_column(String(16))  # en_route | in_flight | on_site | returning | landed | finished | aborted | note
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    altitude_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    battery_pct: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, index=True)


class PushSubscription(Base):
    """Телефон/браузер, підписаний на push-сповіщення.

    lat/lon порожні = сповіщення по всій зоні моніторингу. volunteer_id — якщо підписався власник дрона
    (тоді ще й сповіщення про нові місії поруч і рішення координатора).
    """

    __tablename__ = "push_subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    endpoint: Mapped[str] = mapped_column(String(600), unique=True)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(64))
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    radius_km: Mapped[float] = mapped_column(Float, default=50)
    min_level: Mapped[int] = mapped_column(Integer, default=4)
    lang: Mapped[str] = mapped_column(String(2), default="uk")
    volunteer_id: Mapped[int | None] = mapped_column(
        ForeignKey("volunteers.id", ondelete="SET NULL"), index=True, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    last_sent_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class AirAlertEvent(Base):
    """Повітряна тривога в області: початок і кінець (ended_at = None, поки триває)."""

    __tablename__ = "air_alert_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    oblast: Mapped[str] = mapped_column(String(32), index=True)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class FrontLine(Base):
    """Остання відома лінія фронту (GeoJSON, lon/lat), обчислена з карти DeepStateMap."""

    __tablename__ = "front_line"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    geojson: Mapped[str] = mapped_column(Text)
    source_version: Mapped[str] = mapped_column(String(64), default="")
    fetched_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
