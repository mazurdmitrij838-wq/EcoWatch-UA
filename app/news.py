"""Моніторинг ЗМІ: новини про пожежі з системи «Шукач» (shukach.pro).

Як це працює:
1. Повнотекстовий пошук Sphinx (SphinxQL) знаходить свіжі новини зі словами про вогонь.
2. Заголовок і анонс беруться з БД Шукача (лише читання).
3. Класифікація за ключовими словами:
   * nature — пожежа в екосистемі (ліс, трава, очерет, торф, поле, степ…);
   * attack — пожежа після обстрілу/атаки (теж джерело займання);
   * інші (побутові пожежі) відкидаються.
4. Геоприв'язка: назва населеного пункту → назва/основа області → регіон видання (portals.cat_region).
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol
from urllib.parse import urlparse

from .region import Region

log = logging.getLogger(__name__)

NATURE_RE = re.compile(
    r"лісов|лісі\b|ліс\b|лісу\b|лісосмуг|сухост|сух(ої|у|а) трав|трав'ян|трав’ян|очерет|торф|стерн|"
    r"\bпол(е|і|ях|ів)\b|\bстеп(у|ом|ах|ов\w*)?\b|відкритій території|відкритих територі|екосистем|чагарник|хмиз|"
    r"лесн|сухой трав|камыш|пожар.{0,20}лес|wildfire|forest fire",
    re.IGNORECASE,
)
ATTACK_RE = re.compile(
    r"обстріл|атак|бпла|дрон|шахед|ракет|удар|влучан|уламк|вибух|артилер|обстрел|беспилот",
    re.IGNORECASE,
)
# «вів/відкрив вогонь» — це стрілянина, а не пожежа
FIRE_RE = re.compile(
    r"пожеж|загоран|горить|горів|горіла|палає|(?<!вів )(?<!вели )(?<!веде )(?<!відкрив )(?<!відкрили )вогонь|"
    r"вогню|підпал|пожар|возгоран|горит",
    re.IGNORECASE,
)

# portals.cat_region → ключ області (див. таблицю category_region у Шукачі)
PORTAL_REGION_TO_OBLAST = {
    2: "Zaporizhzhia", 3: "Kharkiv", 4: "Donetsk", 5: "Lviv", 9: "Kherson", 10: "Chernihiv", 11: "Odessa",
    12: "Dnipropetrovsk", 15: "Luhansk", 16: "Kyiv", 17: "Mykolaiv", 19: "Sumy", 20: "Rivne", 21: "Poltava",
    22: "Chernivtsi", 23: "Crimea", 24: "Ternopil", 25: "Vinnytsia", 27: "Zakarpattia", 28: "Zhytomyr",
    35: "Khmelnytskyi", 36: "Cherkasy", 38: "Ivano-Frankivsk", 40: "Kirovohrad", 41: "Volyn",
    46: "Dnipropetrovsk", 47: "Donetsk", 48: "Zakarpattia", 49: "Kirovohrad",
}

SPHINX_QUERY = "(пожеж* | загоран* | горить | палає | підпал* | пожар* | возгоран*)"


@dataclass
class RawNews:
    id: int
    title: str
    lead: str
    url: str
    published_at: datetime
    portal_region: int | None


@dataclass
class NewsEvent:
    id: int
    title: str
    url: str
    source: str
    published_at: datetime
    category: str  # nature | attack
    place: str | None
    lat: float | None
    lon: float | None
    country: str | None
    oblast: str | None
    geo_method: str | None  # place | oblast | portal


class NewsSource(Protocol):
    def fetch(self, since: datetime, limit: int = 300) -> list[RawNews]: ...


def classify(text: str) -> str | None:
    if not FIRE_RE.search(text):
        return None
    if NATURE_RE.search(text):
        return "nature"
    if ATTACK_RE.search(text):
        return "attack"
    return None


def _place_stems(name: str) -> list[str]:
    """Основи назви для пошуку з урахуванням відмінків: Харків → Харков (Харкові), Кременчук → Кременчуц."""
    base = name.lower()
    stems = {base}
    if re.search(r"[аяеоиіуюьй]$", base) and len(base) > 4:
        stems.add(base[:-1])
    if base.endswith("ів"):
        stems.add(base[:-2] + "ов")
        stems.add(base[:-2] + "ев")
    for a, b in (("к", "ц"), ("г", "з"), ("х", "с")):
        if base.endswith(a):
            stems.add(base[:-1] + b)
    return [s for s in stems if len(s) >= 4]


class Geocoder:
    def __init__(self, region: Region):
        self.region = region
        self._places = []
        for p in region.places:
            # тільки однослівні/складені назви довжиною ≥ 4, щоб уникнути хибних збігів
            stems = _place_stems(p["name"])
            if stems:
                pattern = re.compile(r"(?<![\w-])(" + "|".join(re.escape(s) for s in stems) + r")\w*", re.IGNORECASE)
                self._places.append((p, pattern))
        self._oblasts = [
            (key, o, re.compile(r"(?<![\w-])(" + "|".join(re.escape(s) for s in o["stems"]) + r")\w*", re.IGNORECASE))
            for key, o in region.oblasts.items()
        ]

    def locate(self, text: str, portal_region: int | None) -> dict:
        # 1) конкретний населений пункт (найбільший зі згаданих)
        for p, pattern in self._places:
            if pattern.search(text):
                return {"place": p["name"], "lat": p["lat"], "lon": p["lon"], "country": p["country"],
                        "oblast": p["oblast"], "geo_method": "place"}
        # 2) область, згадана в тексті
        for key, o, pattern in self._oblasts:
            if pattern.search(text):
                return {"place": o["name"], "lat": o["lat"], "lon": o["lon"], "country": "UKR",
                        "oblast": key, "geo_method": "oblast"}
        # 3) регіон видання
        key = PORTAL_REGION_TO_OBLAST.get(portal_region or 0)
        if key and key in self.region.oblasts:
            o = self.region.oblasts[key]
            return {"place": o["name"], "lat": o["lat"], "lon": o["lon"], "country": "UKR",
                    "oblast": key, "geo_method": "portal"}
        return {"place": None, "lat": None, "lon": None, "country": None, "oblast": None, "geo_method": None}


def process(raw: list[RawNews], geocoder: Geocoder) -> list[NewsEvent]:
    events = []
    for n in raw:
        text = f"{n.title}. {n.lead}"
        category = classify(text)
        if category is None:
            continue
        geo = geocoder.locate(text, n.portal_region)
        url = urlparse(n.url) if n.url else None
        source = url.netloc.removeprefix("www.") if url else ""
        if source == "t.me":  # Telegram: джерело = канал
            source = "t.me/" + url.path.strip("/").split("/")[0]
        events.append(
            NewsEvent(
                id=n.id,
                title=n.title.strip()[:500],
                url=n.url,
                source=source,
                published_at=n.published_at,
                category=category,
                **geo,
            )
        )
    return events


class ShukachNewsSource:
    """Читання новин із Шукача: SphinxQL (пошук) + MariaDB spider4 (заголовки, URL). Лише SELECT."""

    def __init__(self, db_url: str, sphinx_host: str = "127.0.0.1", sphinx_port: int = 9306):
        import pymysql  # noqa: F401  (перевірка наявності драйвера)

        u = urlparse(db_url)
        self._db = {
            "host": u.hostname or "localhost",
            "port": u.port or 3306,
            "user": u.username,
            "password": u.password or "",
            "database": (u.path or "/spider4").lstrip("/"),
        }
        self._sphinx = {"host": sphinx_host, "port": sphinx_port}

    def fetch(self, since: datetime, limit: int = 300) -> list[RawNews]:
        import pymysql

        ts = int(since.timestamp())
        sx = pymysql.connect(**self._sphinx, charset="utf8mb4", connect_timeout=10)
        try:
            with sx.cursor() as cur:
                cur.execute(
                    "SELECT id, cat_region FROM news_noksf, delta WHERE MATCH(%s) AND date_load > %s "
                    "ORDER BY date_load DESC LIMIT %s OPTION max_matches=%s",
                    (SPHINX_QUERY, ts, limit, max(limit, 1000)),
                )
                hits = {int(row[0]): int(row[1]) for row in cur.fetchall()}
        finally:
            sx.close()
        if not hits:
            return []

        db = pymysql.connect(**self._db, charset="utf8mb4", connect_timeout=10, read_timeout=60)
        try:
            with db.cursor() as cur:
                ids = list(hits)
                marks = ",".join(["%s"] * len(ids))
                cur.execute(
                    f"SELECT n.id_news, n.url, n.date_load, b.id_block_type, b.block_text "
                    f"FROM news n JOIN block_data b ON b.id_news = n.id_news AND b.id_block_type IN (2, 6) "
                    f"WHERE n.id_news IN ({marks})",
                    ids,
                )
                rows = cur.fetchall()
        finally:
            db.close()

        items: dict[int, RawNews] = {}
        for news_id, url, date_load, block_type, text in rows:
            item = items.setdefault(
                news_id,
                RawNews(
                    id=news_id,
                    title="",
                    lead="",
                    url=url or "",
                    # date_load у Шукачі зберігається за київським часом; для простоти вважаємо UTC+2/+3 ≈ local
                    published_at=date_load.replace(tzinfo=timezone.utc) if date_load else datetime.now(timezone.utc),
                    portal_region=hits.get(news_id),
                ),
            )
            text = re.sub(r"<[^>]+>", " ", text or "")
            text = re.sub(r"\s+", " ", text).strip()
            if block_type == 2:
                item.title = text
            else:
                item.lead = text[:600]
        return [i for i in items.values() if i.title]
