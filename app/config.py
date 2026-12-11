"""Налаштування застосунку зі змінних середовища."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


# Станції, які створюються при першому запуску (назва, широта, довгота).
DEFAULT_STATIONS: list[tuple[str, float, float]] = [
    ("Київ", 50.4501, 30.5234),
    ("Львів", 49.8397, 24.0297),
    ("Харків", 49.9935, 36.2304),
    ("Одеса", 46.4825, 30.7233),
    ("Дніпро", 48.4647, 35.0462),
    ("Запоріжжя", 47.8388, 35.1396),
]


@dataclass
class Settings:
    database_url: str
    scheduler_enabled: bool
    collect_interval_minutes: int
    backfill_days: int
    seed_default_stations: bool
    alert_cooldown_hours: int
    anomaly_z_threshold: float
    risk_weather_hours: int
    shukach_db_url: str
    shukach_sphinx_host: str
    shukach_sphinx_port: int
    admin_key: str
    conflict_enabled: bool
    telegram_channels: str
    fast_interval_minutes: int
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:admin@example.org"
    twa_package: str = ""
    twa_sha256: str = ""
    default_stations: list[tuple[str, float, float]] = field(default_factory=lambda: list(DEFAULT_STATIONS))


def load_settings() -> Settings:
    return Settings(
        database_url=os.getenv("DATABASE_URL", "postgresql+psycopg://eco:eco@localhost:5432/eco"),
        scheduler_enabled=_bool(os.getenv("SCHEDULER_ENABLED", "true")),
        collect_interval_minutes=int(os.getenv("COLLECT_INTERVAL_MINUTES", "60")),
        backfill_days=int(os.getenv("BACKFILL_DAYS", "45")),
        seed_default_stations=_bool(os.getenv("SEED_DEFAULT_STATIONS", "true")),
        alert_cooldown_hours=int(os.getenv("ALERT_COOLDOWN_HOURS", "6")),
        anomaly_z_threshold=float(os.getenv("ANOMALY_Z_THRESHOLD", "3.5")),
        risk_weather_hours=int(os.getenv("RISK_WEATHER_HOURS", "12")),
        # Порожньо = моніторинг ЗМІ вимкнено. Приклад: mysql://eco_reader:***@localhost/spider4
        shukach_db_url=os.getenv("SHUKACH_DB_URL", ""),
        shukach_sphinx_host=os.getenv("SHUKACH_SPHINX_HOST", "127.0.0.1"),
        shukach_sphinx_port=int(os.getenv("SHUKACH_SPHINX_PORT", "9306")),
        # Ключ координатора (бачить контакти волонтерів, підтверджує вильоти). Порожньо = функції вимкнено.
        admin_key=os.getenv("ADMIN_KEY", ""),
        # Блок «Пожежі від обстрілів»: Telegram, повітряні тривоги, лінія фронту
        conflict_enabled=_bool(os.getenv("CONFLICT_ENABLED", "true")),
        # «канал:Область,канал2» ; порожньо = список за замовчуванням (conflict.DEFAULT_CHANNELS)
        telegram_channels=os.getenv("TELEGRAM_CHANNELS", ""),
        # Як часто перевіряти тривоги й Telegram (хв)
        fast_interval_minutes=int(os.getenv("FAST_INTERVAL_MINUTES", "10")),
        # Push-сповіщення (Web Push). Ключі генерує tools/gen_vapid.py. Порожньо = push вимкнено.
        vapid_public_key=os.getenv("VAPID_PUBLIC_KEY", ""),
        vapid_private_key=os.getenv("VAPID_PRIVATE_KEY", ""),
        vapid_subject=os.getenv("VAPID_SUBJECT", "mailto:admin@example.org"),
        # Android-додаток (TWA): назва пакета й SHA-256 відбитки ключа підпису (через кому)
        twa_package=os.getenv("TWA_PACKAGE", ""),
        twa_sha256=os.getenv("TWA_SHA256", ""),
    )


settings = load_settings()
