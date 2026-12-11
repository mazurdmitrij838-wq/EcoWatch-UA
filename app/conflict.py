"""Блок «Пожежі від обстрілів»: оперативні канали Telegram, повітряні тривоги, лінія фронту.

Як це працює:
1. Telegram. Публічні канали ДСНС, Повітряних сил і обласних військових адміністрацій читаються
   через веб-версію t.me/s/<канал> (без акаунта). Повідомлення проходять той самий класифікатор
   і геокодер, що й новини Шукача (news.py), і зберігаються як новини з джерелом «t.me/<канал>».
2. Повітряні тривоги. Стан тривог по областях (ubilling.net.ua/aerialalerts, дані Vadym Klymenko API)
   перетворюється на події «початок–кінець»; рахуємо години тривоги за останні 24 год.
3. Лінія фронту. З карти DeepStateMap беремо окуповані та «сірі» території; їхня межа всередині
   України (без державного кордону й узбережжя) — це лінія фронту. Супутникові осередки ближче
   ніж FRONT_KM до неї вважаються ймовірно пов'язаними з бойовими діями.
"""
from __future__ import annotations

import html
import json
import logging
import re
import zlib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import httpx
from pyproj import Transformer
from shapely.geometry import Point, mapping, shape
from shapely.ops import transform, unary_union

from .news import RawNews, classify
from .region import Region

log = logging.getLogger(__name__)

FRONT_KM = 10  # осередок ближче до лінії фронту → «ймовірно від бойових дій»
ALERT_HOURS_THRESHOLD = 6  # стільки годин тривоги за добу = інтенсивні атаки (+1 до ризику)
STUCK_ALERT_DAYS = 3  # «вічні» тривоги на окупованих територіях (Крим, Луганщина) не рахуємо

UA_HEADERS = {"User-Agent": "Mozilla/5.0 (EcoWatch UA wildfire monitor)"}

# Канал → область (ключ із region.json) або None для загальнонаціональних каналів.
DEFAULT_CHANNELS: dict[str, str | None] = {
    "dsns_telegram": None,            # ДСНС України
    "kpszsu": None,                   # Повітряні сили ЗСУ
    "dsns_kharkiv": "Kharkiv",        # ДСНС Харківщини
    "synegubov": "Kharkiv",           # Харківська ОВА
    "DSNS_Sumy": "Sumy",              # ДСНС Сумщини
    "chernigivskaODA": "Chernihiv",   # Чернігівська ОВА
    "kyivoda": "Kyiv",                # Київська ОВА
    "poltavskaOVA": "Poltava",        # Полтавська ОВА
    "dnipropetrovskaODA": "Dnipropetrovsk",
    "dsnsdnipro": "Dnipropetrovsk",   # ДСНС Дніпро
    "zoda_gov_ua": "Zaporizhzhia",    # Запорізька ОВА
    "ivan_fedorov_zp": "Zaporizhzhia",
    "donetskaODA": "Donetsk",
    "luhanskaVTSA": "Luhansk",
    "khersonskaODA": "Kherson",
    "DSNS_Kherson": "Kherson",        # ДСНС Херсонщини
    "mykolaivskaODA": "Mykolaiv",
    "odeskaODA": "Odessa",
}

# Ключ області → код регіону порталу Шукача (щоб геокодер мав запасний варіант — область каналу).
OBLAST_TO_PORTAL_REGION = {
    "Zaporizhzhia": 2, "Kharkiv": 3, "Donetsk": 4, "Lviv": 5, "Kherson": 9, "Chernihiv": 10, "Odessa": 11,
    "Dnipropetrovsk": 12, "Luhansk": 15, "Kyiv": 16, "Mykolaiv": 17, "Sumy": 19, "Rivne": 20, "Poltava": 21,
}


def parse_channels(spec: str) -> dict[str, str | None]:
    """«канал:Область,канал2» → словник. Порожній рядок → канали за замовчуванням."""
    if not spec.strip():
        return dict(DEFAULT_CHANNELS)
    out: dict[str, str | None] = {}
    for item in spec.split(","):
        name, _, oblast = item.strip().partition(":")
        if name:
            out[name.strip().lstrip("@")] = oblast.strip() or None
    return out


def telegram_id(channel: str, msg_id: int) -> int:
    """Стабільний від'ємний id, щоб не перетинатися з id новин Шукача (вони додатні)."""
    return -(zlib.crc32(channel.lower().encode()) * 100_000_000 + msg_id)


# ----------------------------------------------------------------------------- Telegram

_MSG_RE = re.compile(r'<div class="tgme_widget_message [^"]*"[^>]*data-post="([^"/]+)/(\d+)"(.*?)(?=<div class="tgme_widget_message |\Z)', re.S)
_TEXT_RE = re.compile(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', re.S)
_TIME_RE = re.compile(r'<time[^>]*datetime="([^"]+)"')


def _strip_html(fragment: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", fragment)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


_SENTENCE_SPLIT = re.compile(r"(?<=[.!?…])\s+|\n+")


def fire_sentence(text: str) -> str | None:
    """Перше речення про пожежу в довгому дописі (дайджести ДСНС/ОВА описують багато подій).

    Класифікуємо кожне речення окремо, щоб слова «пожежа» й «дрон» з різних подій не змішувались.
    """
    for sentence in _SENTENCE_SPLIT.split(text):
        sentence = sentence.strip(" •-—–•\t")
        if len(sentence) >= 15 and classify(sentence):
            return sentence
    return None


def parse_telegram_page(page: str, channel_oblast: str | None = None) -> list[RawNews]:
    """HTML сторінки t.me/s/<канал> → повідомлення у форматі новин."""
    out = []
    for channel, msg_id, body in _MSG_RE.findall(page):
        text_m, time_m = _TEXT_RE.search(body), _TIME_RE.search(body)
        if not text_m or not time_m:
            continue
        report = fire_sentence(_strip_html(text_m.group(1)))
        if not report:
            continue
        out.append(
            RawNews(
                id=telegram_id(channel, int(msg_id)),
                title=report[:300],
                lead="",
                url=f"https://t.me/{channel}/{msg_id}",
                published_at=datetime.fromisoformat(time_m.group(1)).astimezone(timezone.utc),
                portal_region=OBLAST_TO_PORTAL_REGION.get(channel_oblast or ""),
            )
        )
    return out


class TelegramSource:
    """Останні ~20 повідомлень кожного каналу (веб-версія Telegram, без авторизації)."""

    def __init__(self, channels: dict[str, str | None], client: httpx.Client | None = None):
        self.channels = channels
        self._client = client or httpx.Client(timeout=20, headers=UA_HEADERS, follow_redirects=True)

    def fetch(self, since: datetime, limit: int = 300) -> list[RawNews]:
        items: list[RawNews] = []
        for channel, oblast in self.channels.items():
            try:
                r = self._client.get(f"https://t.me/s/{channel}")
                r.raise_for_status()
                items += [m for m in parse_telegram_page(r.text, oblast) if m.published_at >= since]
            except Exception as exc:  # один канал не повинен зупиняти решту
                log.warning("Telegram %s: %s", channel, exc)
        return items[:limit] if limit else items


# ----------------------------------------------------------------------------- Повітряні тривоги

ALERTS_URL = "https://ubilling.net.ua/aerialalerts/"


@lru_cache(maxsize=1)
def _kyiv_tz():
    """Часовий пояс Києва (стара база tzdata знає лише назву Europe/Kiev)."""
    from zoneinfo import ZoneInfo

    for name in ("Europe/Kyiv", "Europe/Kiev"):
        try:
            return ZoneInfo(name)
        except Exception:
            continue
    return timezone(timedelta(hours=2))


def _kyiv_to_utc(value: str) -> datetime | None:
    """Час в API ubilling — київський."""
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(tzinfo=_kyiv_tz()).astimezone(timezone.utc)
    except ValueError:
        return None


@dataclass
class AlertState:
    oblast: str  # ключ області
    active: bool
    changed_at: datetime | None


def parse_alert_states(data: dict, region: Region, now: datetime | None = None) -> list[AlertState]:
    """Відповідь API → стан тривоги для кожної області. «Вічні» тривоги окупованих територій відкидаються."""
    now = now or datetime.now(timezone.utc)
    by_name = {o["name"]: key for key, o in region.oblasts.items()}
    by_name["м. Київ"] = "Kyiv City"
    out = []
    for name, st in (data.get("states") or {}).items():
        key = by_name.get(name)
        if not key:
            continue
        changed = _kyiv_to_utc(st.get("changed") or "")
        active = bool(st.get("alertnow"))
        if active and changed and now - changed > timedelta(days=STUCK_ALERT_DAYS):
            active = False
        out.append(AlertState(key, active, changed))
    return out


class AirAlertSource:
    def __init__(self, client: httpx.Client | None = None):
        self._client = client or httpx.Client(timeout=20, headers=UA_HEADERS)

    def fetch(self) -> dict:
        r = self._client.get(ALERTS_URL)
        r.raise_for_status()
        return r.json()


def alert_hours(events, since: datetime, now: datetime) -> float:
    """Сума годин тривоги в інтервалі [since, now] (події можуть бути незакриті)."""
    total = 0.0
    for e in events:
        start = max(e.started_at, since)
        end = min(e.ended_at or now, now)
        if end > start:
            total += (end - start).total_seconds() / 3600
    return round(total, 1)


# ----------------------------------------------------------------------------- Лінія фронту

DEEPSTATE_URL = "https://deepstatemap.live/api/history/last"
_OCCUPIED_MARKERS = ("geoJSON.status.occupied", "geoJSON.status.unknown")

_to_m = Transformer.from_crs("EPSG:4326", "EPSG:3035", always_xy=True).transform
_to_deg = Transformer.from_crs("EPSG:3035", "EPSG:4326", always_xy=True).transform


def frontline_from_deepstate(data: dict, ukraine_geojson: dict) -> dict | None:
    """Карта DeepState → лінія фронту (GeoJSON у lon/lat): межа окупованих і «сірих» зон усередині України."""
    polys = []
    for f in (data.get("map") or {}).get("features", []):
        geom = f.get("geometry") or {}
        name = (f.get("properties") or {}).get("name", "")
        if geom.get("type") in ("Polygon", "MultiPolygon") and any(m in name for m in _OCCUPIED_MARKERS):
            g = shape(geom)
            if g.has_z:
                g = transform(lambda x, y, z=None: (x, y), g)
            polys.append(g.buffer(0))
    if not polys:
        return None
    occupied = transform(_to_m, unary_union(polys))
    # Україна, зменшена на 3 км: так межа з Росією й узбережжя не стають «фронтом».
    inner = transform(_to_m, shape(ukraine_geojson)).buffer(-3000)
    line = occupied.boundary.intersection(inner)
    if line.is_empty:
        return None
    return mapping(transform(_to_deg, line.simplify(200)))


class FrontLineSource:
    def __init__(self, client: httpx.Client | None = None):
        self._client = client or httpx.Client(timeout=60, headers=UA_HEADERS)

    def fetch(self) -> dict:
        r = self._client.get(DEEPSTATE_URL)
        r.raise_for_status()
        return r.json()


@lru_cache(maxsize=4)
def _front_metric(geojson_text: str):
    return transform(_to_m, shape(json.loads(geojson_text)))


def near_front(lat: float, lon: float, geojson_text: str | None, km: float = FRONT_KM) -> bool:
    if not geojson_text:
        return False
    x, y = _to_m(lon, lat)
    return _front_metric(geojson_text).distance(Point(x, y)) <= km * 1000
