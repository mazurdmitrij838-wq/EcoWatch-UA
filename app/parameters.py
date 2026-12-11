"""Довідник показників, що відстежуються, та їхніх порогових значень."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Parameter:
    code: str
    label: str  # українською
    label_en: str
    unit: str
    source: str  # "air" | "weather" — який API Open-Meteo
    api_field: str
    limit: float | None = None
    limit_window_hours: int = 24  # за яке вікно усереднювати перед порівнянням із порогом
    limit_note: str = ""
    limit_note_en: str = ""


# Пороги забруднювачів — рекомендації ВООЗ щодо якості повітря (2021).
PARAMETERS: dict[str, Parameter] = {
    p.code: p
    for p in [
        Parameter("temperature", "Температура", "Temperature", "°C", "weather", "temperature_2m",
                  35, 1, "поріг сильної спеки", "extreme heat threshold"),
        Parameter("apparent_temperature", "Відчутна температура", "Feels-like temperature", "°C", "weather",
                  "apparent_temperature", 40, 1, "небезпечний тепловий стрес", "dangerous heat stress"),
        Parameter("dew_point", "Точка роси", "Dew point", "°C", "weather", "dew_point_2m"),
        Parameter("humidity", "Відносна вологість", "Relative humidity", "%", "weather", "relative_humidity_2m"),
        Parameter("precipitation", "Опади", "Precipitation", "мм", "weather", "precipitation"),
        Parameter("wind_speed", "Швидкість вітру", "Wind speed", "км/год", "weather", "wind_speed_10m",
                  62, 1, "штормовий поріг", "gale threshold"),
        Parameter("soil_moisture", "Вологість ґрунту (0–1 см)", "Soil moisture (0–1 cm)", "м³/м³", "weather",
                  "soil_moisture_0_to_1cm"),
        Parameter("pm2_5", "PM2.5", "PM2.5", "µg/m³", "air", "pm2_5",
                  15, 24, "норматив ВООЗ (24 год)", "WHO guideline (24 h)"),
        Parameter("pm10", "PM10", "PM10", "µg/m³", "air", "pm10",
                  45, 24, "норматив ВООЗ (24 год)", "WHO guideline (24 h)"),
        Parameter("no2", "NO₂", "NO₂", "µg/m³", "air", "nitrogen_dioxide",
                  25, 24, "норматив ВООЗ (24 год)", "WHO guideline (24 h)"),
        Parameter("o3", "O₃", "O₃", "µg/m³", "air", "ozone",
                  100, 8, "норматив ВООЗ (8 год)", "WHO guideline (8 h)"),
        Parameter("so2", "SO₂", "SO₂", "µg/m³", "air", "sulphur_dioxide",
                  40, 24, "норматив ВООЗ (24 год)", "WHO guideline (24 h)"),
        Parameter("co", "CO", "CO", "µg/m³", "air", "carbon_monoxide",
                  4000, 24, "норматив ВООЗ (24 год)", "WHO guideline (24 h)"),
        Parameter("eaqi", "Індекс якості повітря (EAQI)", "European AQI", "", "air", "european_aqi",
                  60, 1, "рівень «погано» EAQI", "EAQI 'poor' level"),
    ]
}


_UNIT_EN = {"мм": "mm", "км/год": "km/h", "м³/м³": "m³/m³"}


def unit_en(unit: str) -> str:
    return _UNIT_EN.get(unit, unit)


def classify_level(value: float | None, limit: float | None) -> str:
    """Рівень відносно порогу: good / warning / critical / unknown."""
    if value is None or limit is None:
        return "unknown"
    if value >= 2 * limit:
        return "critical"
    if value > limit:
        return "warning"
    return "good"
