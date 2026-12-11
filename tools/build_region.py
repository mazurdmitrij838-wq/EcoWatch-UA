"""Підготовка географічних даних (запускається один раз; результат — app/data/*.json).

1. Межі України та областей — geoBoundaries (gbOpen, ODbL).
2. Межі сусідніх країн — geoBoundaries; беремо лише частину в межах 50 км від кордону України.
3. Зона моніторингу = Україна + буфер 50 км (рахується в метричній проєкції ETRS89-LAEA, EPSG:3035).
4. Сітка зон ризику 0,5° × 0,5°: залишаємо клітинки, центр яких у зоні моніторингу.
5. Довідник населених пунктів (GeoNames cities15000, CC BY 4.0) для прив'язки новин до місцевості.

Запуск:  python tools/build_region.py
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import httpx
from pyproj import Transformer
from shapely.geometry import Point, box, mapping, shape
from shapely.ops import transform, unary_union

OUT = Path(__file__).resolve().parent.parent / "app" / "data"
API = "https://www.geoboundaries.org/api/current/gbOpen/{iso}/{level}/"
NEIGHBORS = {"POL": "Польща", "SVK": "Словаччина", "HUN": "Угорщина", "ROU": "Румунія",
             "MDA": "Молдова", "BLR": "Білорусь", "RUS": "Росія"}
NEIGHBORS_EN = {"POL": "Poland", "SVK": "Slovakia", "HUN": "Hungary", "ROU": "Romania",
                "MDA": "Moldova", "BLR": "Belarus", "RUS": "Russia"}
ISO2 = {"UA": "UKR", "PL": "POL", "SK": "SVK", "HU": "HUN", "RO": "ROU", "MD": "MDA", "BY": "BLR", "RU": "RUS"}
BUFFER_M = 50_000
GRID_STEP = 0.5

# Англійські назви geoBoundaries → українські назви та «основи» для пошуку в тексті новин.
OBLASTS = {
    "Cherkasy": ("Черкаська область", ["Черкащин", "Черкаськ", "Черкас"]),
    "Chernihiv": ("Чернігівська область", ["Чернігівщин", "Чернігівськ", "Черніг"]),
    "Chernivtsi": ("Чернівецька область", ["Буковин", "Чернівецьк", "Чернівц"]),
    "Crimea": ("Автономна Республіка Крим", ["Крим", "Криму"]),
    "Dnipropetrovsk": ("Дніпропетровська область", ["Дніпропетровщин", "Дніпропетровськ", "Дніпр", "Січеслав"]),
    "Donetsk": ("Донецька область", ["Донеччин", "Донецьк"]),
    "Ivano-Frankivsk": ("Івано-Франківська область", ["Прикарпатт", "Івано-Франківськ", "Франківськ"]),
    "Kharkiv": ("Харківська область", ["Харківщин", "Харківськ", "Харків", "Харков"]),
    "Kherson": ("Херсонська область", ["Херсонщин", "Херсонськ", "Херсон"]),
    "Khmelnytskyi": ("Хмельницька область", ["Хмельниччин", "Хмельницьк"]),
    "Kirovohrad": ("Кіровоградська область", ["Кіровоградщин", "Кіровоградськ", "Кропивницьк"]),
    "Kyiv": ("Київська область", ["Київщин", "Київськ"]),
    "Kyiv City": ("Київ", ["Києв", "Київ"]),
    "Luhansk": ("Луганська область", ["Луганщин", "Луганськ"]),
    "Lviv": ("Львівська область", ["Львівщин", "Львівськ", "Львів", "Львов"]),
    "Mykolaiv": ("Миколаївська область", ["Миколаївщин", "Миколаївськ", "Миколаїв", "Миколаєв"]),
    "Odessa": ("Одеська область", ["Одещин", "Одеськ", "Одес"]),
    "Poltava": ("Полтавська область", ["Полтавщин", "Полтавськ", "Полтав"]),
    "Rivne": ("Рівненська область", ["Рівненщин", "Рівненськ", "Рівн"]),
    "Sevastopol": ("Севастополь", ["Севастопол"]),
    "Sumy": ("Сумська область", ["Сумщин", "Сумськ", "Сум"]),
    "Ternopil": ("Тернопільська область", ["Тернопільщин", "Тернопільськ", "Тернопол", "Тернопіл"]),
    "Vinnytsia": ("Вінницька область", ["Вінниччин", "Вінницьк", "Вінниц"]),
    "Volyn": ("Волинська область", ["Волин", "Луцьк"]),
    "Zakarpattia": ("Закарпатська область", ["Закарпатт", "Закарпатськ", "Ужгород"]),
    "Zaporizhzhia": ("Запорізька область", ["Запоріжж", "Запорізьк"]),
    "Zhytomyr": ("Житомирська область", ["Житомирщин", "Житомирськ", "Житомир"]),
}


def oblast_key(name_en: str) -> str:
    # Місто Київ у geoBoundaries — просто "Kyiv", область — "Kyiv Oblast": розрізняємо до відкидання " Oblast".
    if name_en.strip() in ("Kyiv", "Kiev", "Kyiv City", "Kyiv city"):
        return "Kyiv City"
    n = name_en.replace(" Oblast", "").replace("’", "'").strip()
    aliases = {"Kiev": "Kyiv", "Kiev City": "Kyiv City", "Kyiv city": "Kyiv City", "Kiev Oblast": "Kyiv",
               "Odesa": "Odessa", "Autonomous Republic of Crimea": "Crimea", "Zaporizhia": "Zaporizhzhia",
               "Khmelnytskyy": "Khmelnytskyi", "Chernihiv Oblast": "Chernihiv", "Ivano-Frankivs'k": "Ivano-Frankivsk",
               "Sevastopol City": "Sevastopol", "Zakarpattya": "Zakarpattia", "Transcarpathia": "Zakarpattia"}
    return aliases.get(n, n)


def fetch_geojson(client: httpx.Client, iso: str, level: str) -> dict:
    meta = client.get(API.format(iso=iso, level=level)).json()
    print(f"  {iso} {level}: {meta['boundaryName']} ({meta['boundaryLicense']})")
    return client.get(meta["simplifiedGeometryGeoJSON"]).json()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    to_m = Transformer.from_crs("EPSG:4326", "EPSG:3035", always_xy=True).transform
    to_deg = Transformer.from_crs("EPSG:3035", "EPSG:4326", always_xy=True).transform

    with httpx.Client(timeout=180, follow_redirects=True) as client:
        print("Межі (geoBoundaries):")
        ukr = fetch_geojson(client, "UKR", "ADM0")
        ukraine = unary_union([shape(f["geometry"]) for f in ukr["features"]]).buffer(0)
        adm1 = fetch_geojson(client, "UKR", "ADM1")

        ukraine_m = transform(to_m, ukraine)
        zone = transform(to_deg, ukraine_m.buffer(BUFFER_M, resolution=8)).simplify(0.01)
        ring50 = zone.difference(ukraine)

        neighbors = []
        for iso, name_uk in NEIGHBORS.items():
            gj = fetch_geojson(client, iso, "ADM0")
            geom = unary_union([shape(f["geometry"]) for f in gj["features"]]).buffer(0)
            part = geom.intersection(ring50).buffer(0)
            if not part.is_empty:
                neighbors.append({"iso": iso, "name": name_uk, "name_en": NEIGHBORS_EN[iso], "geom": part.simplify(0.005)})

        oblasts = []
        for f in adm1["features"]:
            key = oblast_key(f["properties"].get("shapeName", ""))
            if key not in OBLASTS:
                print("  ! невідома область:", f["properties"].get("shapeName"), file=sys.stderr)
                continue
            geom = shape(f["geometry"]).buffer(0)
            name_uk, stems = OBLASTS[key]
            c = geom.representative_point()
            oblasts.append({"key": key, "name": name_uk, "name_en": key, "stems": stems,
                            "lat": round(c.y, 4), "lon": round(c.x, 4), "geom": geom.simplify(0.01)})

        # ---- сітка зон ризику
        minx, miny, maxx, maxy = zone.bounds
        cells = []
        y = (miny // GRID_STEP) * GRID_STEP
        while y < maxy:
            x = (minx // GRID_STEP) * GRID_STEP
            while x < maxx:
                cell = box(x, y, x + GRID_STEP, y + GRID_STEP)
                c = cell.centroid
                if zone.contains(c):
                    country, oblast = None, None
                    if ukraine.contains(c):
                        country = "UKR"
                        oblast = next((o["key"] for o in oblasts if o["geom"].contains(c)), None)
                    else:
                        country = next((n["iso"] for n in neighbors if n["geom"].buffer(0.05).contains(c)), None)
                    if country is None:  # море (Чорне, Азовське) — пожеж там не буває
                        x += GRID_STEP
                        continue
                    cells.append({"id": f"{c.y:.2f}_{c.x:.2f}", "lat": round(c.y, 3), "lon": round(c.x, 3),
                                  "country": country, "oblast": oblast})
                x += GRID_STEP
            y += GRID_STEP
        print(f"Клітинок сітки: {len(cells)}")

        # ---- населені пункти (GeoNames): міста ≥ 15 тис. у зоні, без районів міст (PPLX)
        print("Населені пункти (GeoNames cities15000)…")
        raw = client.get("https://download.geonames.org/export/dump/cities15000.zip").content
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            text = zf.read("cities15000.txt").decode("utf-8")
        candidates = {}
        for row in csv.reader(io.StringIO(text), delimiter="\t"):
            if row[8] not in ISO2 or row[7] not in {"PPL", "PPLA", "PPLA2", "PPLA3", "PPLC"}:
                continue
            lat, lon = float(row[4]), float(row[5])
            if zone.contains(Point(lon, lat)):
                candidates[row[0]] = row

        # Українські (або, для сусідів, російські) назви з мітками мови — файли alternatenames/<CC>.zip.
        names: dict[str, dict[str, str]] = {}
        for cc in sorted({row[8] for row in candidates.values()}):
            print(f"  alternatenames/{cc}.zip")
            data = client.get(f"https://download.geonames.org/export/dump/alternatenames/{cc}.zip").content
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                body = zf.read(f"{cc}.txt").decode("utf-8")
            for line in body.splitlines():
                f = line.split("\t")
                if len(f) < 4 or f[1] not in candidates or f[2] not in ("uk", "ru"):
                    continue
                historic = len(f) > 7 and f[7] == "1"
                colloquial = len(f) > 6 and f[6] == "1"
                if historic or colloquial:
                    continue
                preferred = len(f) > 4 and f[4] == "1"
                slot = names.setdefault(f[1], {})
                if f[2] not in slot or preferred:
                    slot[f[2]] = f[3]

    places = []
    for gid, row in candidates.items():
        alt = names.get(gid, {})
        name = alt.get("uk") or alt.get("ru")
        if not name or not re.search(r"[А-Яа-яІіЇїЄєҐґ]", name):
            continue
        lat, lon = float(row[4]), float(row[5])
        pt = Point(lon, lat)
        oblast = next((o["key"] for o in oblasts if o["geom"].contains(pt)), None) if row[8] == "UA" else None
        places.append({"name": name, "name_en": row[1], "lat": round(lat, 4), "lon": round(lon, 4),
                       "country": ISO2[row[8]], "oblast": oblast, "population": int(row[14] or 0)})
    places.sort(key=lambda p: -p["population"])
    print(f"Населених пунктів у зоні: {len(places)}")

    region = {
        "source": "geoBoundaries gbOpen (ODbL 1.0); GeoNames (CC BY 4.0)",
        "buffer_km": BUFFER_M // 1000,
        "grid_step_deg": GRID_STEP,
        "ukraine": mapping(ukraine.simplify(0.01)),
        "zone": mapping(zone),
        "neighbors": [{**{k: v for k, v in n.items() if k != "geom"}, "geometry": mapping(n["geom"])} for n in neighbors],
        "oblasts": [{**{k: v for k, v in o.items() if k != "geom"}, "geometry": mapping(o["geom"])} for o in oblasts],
        "cells": cells,
    }
    (OUT / "region.json").write_text(json.dumps(region, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "places.json").write_text(json.dumps(places, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Готово:", OUT)


if __name__ == "__main__":
    main()
