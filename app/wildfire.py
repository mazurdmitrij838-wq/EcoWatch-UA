"""Спека та пожежна небезпека: індекс Нестерова, хвилі спеки, тропічні ночі.

Усі функції тут «чисті» (без БД і мережі), тому їх легко перевіряти тестами.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime

# Час, о який беруться температура й точка роси для індексу Нестерова.
# Методика використовує значення близько 13–15 год за місцевим часом; для України це ~12:00 UTC.
NOON_UTC_HOUR = 12

RAIN_RESET_MM = 3.0  # добові опади, що «скидають» накопичений індекс до нуля

# Межі класів пожежної небезпеки за Нестеровим: I … V.
NESTEROV_BOUNDS = (300, 1000, 4000, 10000)

HOT_DAY_C = 30.0  # жаркий день: Tmax ≥ 30 °C
EXTREME_DAY_C = 35.0  # сильна спека: Tmax ≥ 35 °C
TROPICAL_NIGHT_C = 20.0  # тропічна ніч: Tmin ≥ 20 °C
HEATWAVE_MIN_DAYS = 3  # хвиля спеки: щонайменше 3 жаркі дні поспіль


@dataclass
class DailyWeather:
    day: date
    t_noon: float | None = None
    td_noon: float | None = None
    t_max: float | None = None
    t_min: float | None = None
    apparent_max: float | None = None
    precip: float = 0.0


@dataclass
class DailyRisk:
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
    forecast: bool = False


@dataclass
class RiskSummary:
    days: int = 0
    max_fire_class: int = 1
    max_nesterov: float = 0.0
    days_class_4_plus: int = 0
    hot_days: int = 0
    extreme_days: int = 0
    heatwave_days: int = 0
    heatwaves: int = 0
    longest_heatwave: int = 0
    tropical_nights: int = 0
    max_temperature: float | None = None
    max_apparent: float | None = None
    forecast_max_fire_class: int | None = None


def fire_class(index: float) -> int:
    """Клас пожежної небезпеки 1–5 за значенням індексу Нестерова."""
    for cls, bound in enumerate(NESTEROV_BOUNDS, start=1):
        if index <= bound:
            return cls
    return 5


def daily_from_hourly(hourly: dict[str, Iterable[tuple[datetime, float]]]) -> list[DailyWeather]:
    """Агрегує погодинні ряди (temperature, dew_point, precipitation, apparent_temperature) у добові."""
    days: dict[date, DailyWeather] = defaultdict(lambda: DailyWeather(day=date.min))

    def get(d: date) -> DailyWeather:
        item = days[d]
        item.day = d
        return item

    for t, v in hourly.get("temperature", []):
        item = get(t.date())
        item.t_max = v if item.t_max is None else max(item.t_max, v)
        item.t_min = v if item.t_min is None else min(item.t_min, v)
        if t.hour == NOON_UTC_HOUR:
            item.t_noon = v
    for t, v in hourly.get("dew_point", []):
        if t.hour == NOON_UTC_HOUR:
            get(t.date()).td_noon = v
    for t, v in hourly.get("precipitation", []):
        get(t.date()).precip += v
    for t, v in hourly.get("apparent_temperature", []):
        item = get(t.date())
        item.apparent_max = v if item.apparent_max is None else max(item.apparent_max, v)
    return [days[d] for d in sorted(days)]


def nesterov_series(days: Sequence[DailyWeather]) -> list[float]:
    """Комплексний показник Нестерова: G = Σ T·(T − Td) за дні без дощу (≥ 3 мм скидає суму до 0)."""
    total = 0.0
    out = []
    for d in days:
        if d.precip >= RAIN_RESET_MM:
            total = 0.0
        elif d.t_noon is not None and d.td_noon is not None and d.t_noon > 0:
            total += d.t_noon * max(d.t_noon - d.td_noon, 0.0)
        out.append(total)
    return out


def heatwave_flags(days: Sequence[DailyWeather]) -> list[bool]:
    """Позначає дні, що входять у серію з ≥ HEATWAVE_MIN_DAYS жарких днів поспіль."""
    flags = [False] * len(days)
    run_start = None
    for i, d in enumerate(list(days) + [DailyWeather(day=date.max)]):
        hot = d.t_max is not None and d.t_max >= HOT_DAY_C
        if hot and run_start is None:
            run_start = i
        elif not hot and run_start is not None:
            if i - run_start >= HEATWAVE_MIN_DAYS:
                for j in range(run_start, i):
                    flags[j] = True
            run_start = None
    return flags


def assess(days: Sequence[DailyWeather], first_day: date | None = None, today: date | None = None) -> list[DailyRisk]:
    """Повний добовий аналіз. Дні до `first_day` використовуються лише для «розігріву» індексу."""
    index = nesterov_series(days)
    heat = heatwave_flags(days)
    result = []
    for d, g, hw in zip(days, index, heat):
        if first_day and d.day < first_day:
            continue
        result.append(
            DailyRisk(
                day=d.day,
                t_max=d.t_max,
                t_min=d.t_min,
                apparent_max=d.apparent_max,
                precip=round(d.precip, 2),
                nesterov=round(g, 1),
                fire_class=fire_class(g),
                hot_day=d.t_max is not None and d.t_max >= HOT_DAY_C,
                extreme_day=d.t_max is not None and d.t_max >= EXTREME_DAY_C,
                heatwave=hw,
                tropical_night=d.t_min is not None and d.t_min >= TROPICAL_NIGHT_C,
                forecast=today is not None and d.day > today,
            )
        )
    return result


def summarize(rows: Sequence[DailyRisk]) -> RiskSummary:
    s = RiskSummary(days=len(rows))
    observed = [r for r in rows if not r.forecast]
    forecast = [r for r in rows if r.forecast]
    for r in observed:
        s.max_fire_class = max(s.max_fire_class, r.fire_class)
        s.max_nesterov = max(s.max_nesterov, r.nesterov)
        s.days_class_4_plus += r.fire_class >= 4
        s.hot_days += r.hot_day
        s.extreme_days += r.extreme_day
        s.heatwave_days += r.heatwave
        s.tropical_nights += r.tropical_night
        if r.t_max is not None:
            s.max_temperature = r.t_max if s.max_temperature is None else max(s.max_temperature, r.t_max)
        if r.apparent_max is not None:
            s.max_apparent = r.apparent_max if s.max_apparent is None else max(s.max_apparent, r.apparent_max)
    # кількість і тривалість окремих хвиль спеки
    run = 0
    for r in observed + [None]:
        if r is not None and r.heatwave:
            run += 1
        elif run:
            s.heatwaves += 1
            s.longest_heatwave = max(s.longest_heatwave, run)
            run = 0
    if forecast:
        s.forecast_max_fire_class = max(r.fire_class for r in forecast)
    return s
