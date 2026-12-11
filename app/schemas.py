"""Pydantic-схеми API."""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class ParameterOut(BaseModel):
    code: str
    label: str
    label_en: str
    unit: str
    unit_en: str
    limit: float | None
    limit_window_hours: int
    limit_note: str
    limit_note_en: str


class RiskDayOut(BaseModel):
    day: date
    t_max: float | None
    t_min: float | None
    apparent_max: float | None
    precip: float
    nesterov: float
    fire_class: int
    hot_day: bool
    extreme_day: bool
    heatwave: bool
    tropical_night: bool
    forecast: bool


class RiskSummaryOut(BaseModel):
    days: int
    max_fire_class: int
    max_nesterov: float
    days_class_4_plus: int
    hot_days: int
    extreme_days: int
    heatwave_days: int
    heatwaves: int
    longest_heatwave: int
    tropical_nights: int
    max_temperature: float | None
    max_apparent: float | None
    forecast_max_fire_class: int | None


class RiskReportOut(BaseModel):
    station_id: int
    start: date
    end: date
    summary: RiskSummaryOut
    days: list[RiskDayOut]


class HotspotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    latitude: float
    longitude: float
    detected_at: datetime
    satellite: str
    confidence: str
    frp: float | None
    daynight: str


class StationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class StationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    latitude: float
    longitude: float
    active: bool
    created_at: datetime


class PointOut(BaseModel):
    t: datetime
    v: float


class SeriesOut(BaseModel):
    station_id: int
    parameter: str
    unit: str
    limit: float | None
    points: list[PointOut]


class SummaryItem(BaseModel):
    parameter: str
    label: str
    unit: str
    measured_at: datetime
    value: float
    window_mean: float | None
    window_hours: int
    limit: float | None
    status: str


class TrendOut(BaseModel):
    station_id: int
    parameter: str
    days: int
    n: int
    slope_per_day: float
    r2: float
    recent_mean: float
    previous_mean: float | None
    change_pct: float | None
    direction: str


class ChangeOut(BaseModel):
    station_id: int
    station_name: str
    parameter: str
    recent_mean: float | None
    previous_mean: float | None
    change_pct: float | None


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    station_id: int | None
    region_key: str | None
    parameter: str
    kind: str
    severity: str
    value: float
    message: str
    message_en: str
    measured_at: datetime
    created_at: datetime
    acknowledged: bool


class CollectOut(BaseModel):
    station_id: int
    station_name: str
    fetched: int
    inserted: int
    alerts: int
    error: str | None
