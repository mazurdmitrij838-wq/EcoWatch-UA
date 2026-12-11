"""Зона моніторингу: Україна + 50 км сусідніх країн; області, сітка зон ризику, населені пункти.

Дані готує tools/build_region.py (geoBoundaries, GeoNames) і зберігає в app/data/.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from shapely import prepared
from shapely.geometry import Point, shape

DATA_DIR = Path(__file__).parent / "data"

COUNTRY_NAMES = {
    "UKR": ("Україна", "Ukraine"),
    "POL": ("Польща", "Poland"),
    "SVK": ("Словаччина", "Slovakia"),
    "HUN": ("Угорщина", "Hungary"),
    "ROU": ("Румунія", "Romania"),
    "MDA": ("Молдова", "Moldova"),
    "BLR": ("Білорусь", "Belarus"),
    "RUS": ("Росія", "Russia"),
}


@dataclass(frozen=True)
class Cell:
    id: str
    lat: float
    lon: float
    country: str
    oblast: str | None


class Region:
    def __init__(self, data_dir: Path = DATA_DIR):
        self._raw = json.loads((data_dir / "region.json").read_text(encoding="utf-8"))
        self.places: list[dict] = json.loads((data_dir / "places.json").read_text(encoding="utf-8"))
        self.step: float = self._raw["grid_step_deg"]
        self.buffer_km: int = self._raw["buffer_km"]
        self.cells = [Cell(**c) for c in self._raw["cells"]]
        self.cells_by_id = {c.id: c for c in self.cells}
        self.oblasts = {o["key"]: o for o in self._raw["oblasts"]}

    @cached_property
    def _zone(self):
        return prepared.prep(shape(self._raw["zone"]))

    @cached_property
    def _ukraine(self):
        return prepared.prep(shape(self._raw["ukraine"]))

    @cached_property
    def _oblast_shapes(self):
        # Менші одиниці першими: місто Київ лежить усередині Київської області.
        shapes = sorted(((k, shape(o["geometry"])) for k, o in self.oblasts.items()), key=lambda item: item[1].area)
        return [(k, prepared.prep(g)) for k, g in shapes]

    @cached_property
    def _neighbor_shapes(self):
        return [(n["iso"], prepared.prep(shape(n["geometry"]).buffer(0.05))) for n in self._raw["neighbors"]]

    def in_zone(self, lat: float, lon: float) -> bool:
        return self._zone.contains(Point(lon, lat))

    def locate(self, lat: float, lon: float) -> tuple[str | None, str | None]:
        """(країна ISO3, ключ області) для точки; (None, None) — поза зоною моніторингу."""
        pt = Point(lon, lat)
        if self._ukraine.contains(pt):
            oblast = next((k for k, g in self._oblast_shapes if g.contains(pt)), None)
            return "UKR", oblast
        if not self._zone.contains(pt):
            return None, None
        return next((iso for iso, g in self._neighbor_shapes if g.contains(pt)), None), None

    def cell_for(self, lat: float, lon: float) -> Cell | None:
        """Клітинка сітки, у яку потрапляє точка."""
        y = (lat // self.step) * self.step + self.step / 2
        x = (lon // self.step) * self.step + self.step / 2
        return self.cells_by_id.get(f"{y:.2f}_{x:.2f}")

    def geojson(self) -> dict:
        """Межі для карти: Україна, зона 50 км, ділянки сусідніх країн, області."""
        return {
            "buffer_km": self.buffer_km,
            "ukraine": self._raw["ukraine"],
            "zone": self._raw["zone"],
            "neighbors": [
                {"iso": n["iso"], "name": n["name"], "name_en": n["name_en"], "geometry": n["geometry"]}
                for n in self._raw["neighbors"]
            ],
            "oblasts": [
                {"key": o["key"], "name": o["name"], "name_en": o["name_en"], "geometry": o["geometry"]}
                for o in self._raw["oblasts"]
            ],
            "step": self.step,
        }


_region: Region | None = None


def get_region() -> Region:
    global _region
    if _region is None:
        _region = Region()
    return _region
