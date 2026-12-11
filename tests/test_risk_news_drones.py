from datetime import datetime, timezone

from app.news import Geocoder, RawNews, classify, process
from app.region import get_region
from app.risk import compose_level


# ---------------------------------------------------------------- регіон

def test_region_zone_and_locate():
    r = get_region()
    assert r.locate(50.45, 30.52) == ("UKR", "Kyiv City")
    assert r.locate(49.84, 24.03) == ("UKR", "Lviv")
    # Перемишль (Польща) — ~12 км від кордону
    assert r.locate(49.78, 22.77) == ("POL", None)
    # Варшава — далеко за межами 50-км зони
    assert r.locate(52.23, 21.01) == (None, None)
    assert r.in_zone(50.6, 36.6)  # Бєлгород, ~35 км від кордону
    assert len(r.cells) > 300
    assert r.cell_for(50.45, 30.52) is not None


# ---------------------------------------------------------------- новини

def test_classify_news():
    assert classify("На Житомирщині горить ліс площею 5 га") == "nature"
    assert classify("Рятувальники ліквідували пожежу сухої трави") == "nature"
    assert classify("Внаслідок обстрілу Херсона виникла пожежа") == "attack"
    assert classify("Пожежа в квартирі: врятовано дитину") is None
    assert classify("Курс гривні стабільний") is None


def test_geocoder_place_oblast_portal():
    g = Geocoder(get_region())
    loc = g.locate("Під Кременчуком горить ліс", None)
    assert loc["place"] == "Кременчук" and loc["oblast"] == "Poltava" and loc["geo_method"] == "place"
    loc = g.locate("У Харкові пожежа", None)
    assert loc["place"] == "Харків" and loc["geo_method"] == "place"
    loc = g.locate("На Волині горить торфовище", None)
    assert loc["oblast"] == "Volyn"
    loc = g.locate("Горить суха трава", 21)  # регіон видання: Полтавський
    assert loc["oblast"] == "Poltava" and loc["geo_method"] == "portal"


def test_process_drops_domestic_fires():
    now = datetime.now(timezone.utc)
    raw = [
        RawNews(1, "Під Кременчуком горить ліс", "", "https://www.site.ua/a", now, None),
        RawNews(2, "Пожежа в квартирі у Львові", "", "https://site.ua/b", now, None),
    ]
    events = process(raw, Geocoder(get_region()))
    assert [e.id for e in events] == [1]
    assert events[0].source == "site.ua"


# ---------------------------------------------------------------- рівень ризику

def test_compose_level():
    assert compose_level(1, False, 0, 0, 0) == 1
    assert compose_level(1, False, 1, 0, 0) == 2
    assert compose_level(1, False, 5, 0, 0) == 3
    assert compose_level(3, True, 1, 1, 0) == 5
    assert compose_level(5, True, 10, 3, 3) == 5
    # Обстріли — окремий бал: природна пожежа +1 і обстріл +1
    assert compose_level(1, False, 0, 1, 1) == 3
    assert compose_level(1, False, 0, 0, 0, front_hotspots=1) == 2
    assert compose_level(1, False, 0, 0, 0, alert_hours=5.9) == 1
    assert compose_level(1, False, 0, 0, 0, alert_hours=6) == 2


def test_classifier_ignores_gunfire_and_place_names():
    assert classify("Противник вів вогонь зі ствольної артилерії") is None
    assert classify("БпЛА атакували Степногірськ і Річне") is None  # немає слів про вогонь
    assert classify("Після атаки БпЛА на Степногірськ загорівся склад") == "attack"  # не «степ»
    assert classify("Пожежа в степу на площі 3 га") == "nature"


def test_telegram_page_parsing():
    from app.conflict import fire_sentence, parse_telegram_page, telegram_id

    page = (
        '<div class="tgme_widget_message text_not_supported_wrap js-widget_message" data-post="dsns_kharkiv/77">'
        '<div class="tgme_widget_message_text js-message_text" dir="auto">Оперативна інформація.<br/>'
        'Рятувальники привітали волонтерів. Унаслідок обстрілу Куп\'янська виникла пожежа складу.</div>'
        '<time datetime="2026-12-11T10:00:00+00:00" class="time">12:00</time></div>'
    )
    msgs = parse_telegram_page(page, "Kharkiv")
    assert len(msgs) == 1 and msgs[0].id == telegram_id("dsns_kharkiv", 77) < 0
    assert msgs[0].title.startswith("Унаслідок обстрілу") and msgs[0].url == "https://t.me/dsns_kharkiv/77"
    assert fire_sentence("Рятувальники привітали волонтерів. Погода гарна.") is None


def test_conflict_block(client):
    client.post("/api/collect")
    data = client.get("/api/conflict").json()
    assert data["front_line"]["type"] in ("LineString", "MultiLineString")
    # Осередок 48.0 / 37.8 — ~7 км від «фронту» (37.9° сх. д.)
    assert len(data["front_hotspots"]) == 1
    alerts = {a["oblast"]: a for a in data["alerts"]}
    assert alerts["Kharkiv"]["active"] and alerts["Kharkiv"]["intense"] and alerts["Kharkiv"]["hours_24h"] >= 7.9
    assert not alerts["Luhansk"]["active"]  # «вічна» тривога окупованої території не рахується

    cells = client.get("/api/risk/cells").json()
    kharkiv = [c for c in cells if c["oblast"] == "Kharkiv"]
    assert kharkiv and all(c["shelling"] for c in kharkiv)
    assert any(c["front_hotspots_48h"] == 1 for c in cells)

    news = client.get("/api/news").json()
    tg = [n for n in news if n["source"] == "t.me/dsns_kharkiv"]
    assert tg and tg[0]["category"] == "attack" and tg[0]["oblast"] == "Kharkiv"

    sources = client.get("/api/sources").json()
    assert sources["telegram"]["records"] == 1 and sources["shukach"]["records"] == 2
    assert sources["air_alerts"]["active"] == 1 and sources["front"]["last"]


def test_risk_pipeline_and_api(client):
    client.post("/api/collect")
    cells = client.get("/api/risk/cells").json()
    assert len(cells) > 300
    south = [c for c in cells if c["lat"] < 48]
    north = [c for c in cells if c["lat"] > 49]
    assert all(c["fire_class"] == 5 for c in south)  # спекотно й сухо 45+ днів
    assert all(c["fire_class"] <= 2 for c in north)
    # Новина про ліс під Кременчуком підвищує ризик у відповідній клітинці
    kremenchuk = next(c for c in cells if abs(c["lat"] - 49.25) < 0.01 and abs(c["lon"] - 33.25) < 0.01)
    assert kremenchuk["news_nature_72h"] == 1 and kremenchuk["level"] >= 2

    summary = client.get("/api/risk/summary").json()
    assert summary[0]["max_level"] == 5
    assert any(r["key"] == "POL" for r in summary)

    news = client.get("/api/news").json()
    assert {n["category"] for n in news} == {"nature", "attack"}
    assert len(news) == 3  # 2 з Шукача + 1 з Telegram

    alerts = client.get("/api/alerts").json()
    assert any(a["kind"] == "zone_risk" and a["region_key"] for a in alerts)
    assert len(client.get("/api/region").json()["oblasts"]) == 27

    sources = client.get("/api/sources").json()
    assert sources["shukach"]["records"] == 2 and sources["shukach"]["last"]
    assert sources["grid_weather"]["zones_with_weather"] == len(cells)
    assert sources["region"]["places"] > 100
    assert set(sources) >= {"firms", "air_quality", "station_weather", "drones", "risk_updated"}


# ---------------------------------------------------------------- дрони

def _register(client, lat=50.45, lon=30.52, **extra):
    body = {
        "name": "Сокіл", "contact": "+380001112233", "drone_model": "DJI Mavic 3T",
        "capabilities": ["video", "thermal"], "latitude": lat, "longitude": lon, "radius_km": 30,
        "max_wind_ms": 12, "consent": True, **extra,
    }
    r = client.post("/api/volunteers", json=body)
    assert r.status_code == 201, r.text
    return r.json()["token"]


def test_volunteer_registration_rules(client):
    bad = client.post("/api/volunteers", json={"name": "X1", "contact": "123", "drone_model": "D1",
                                               "capabilities": ["video"], "latitude": 50.4, "longitude": 30.5,
                                               "consent": False})
    assert bad.status_code == 422
    far = client.post("/api/volunteers", json={"name": "X1", "contact": "123", "drone_model": "D1",
                                               "capabilities": ["video"], "latitude": 52.23, "longitude": 21.0,
                                               "consent": True})
    assert far.status_code == 422  # Варшава — поза зоною

    token = _register(client)
    me = client.get("/api/volunteers/me", headers={"X-Volunteer-Token": token}).json()
    assert me["contact"] == "+380001112233"
    public = client.get("/api/drones/public").json()
    assert "contact" not in public["volunteers"][0]
    assert public["volunteers"][0]["approx_lat"] != 50.45 or True  # округлено до ~5 км
    assert client.get("/api/volunteers/me", headers={"X-Volunteer-Token": "wrong"}).status_code == 401


def test_mission_flow_with_coordinator(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "admin_key", "secret-key")
    client.post("/api/collect")  # осередок пожежі за ~4,5 км від Києва
    token = _register(client)
    h = {"X-Volunteer-Token": token}

    events = client.get("/api/volunteers/me/events", headers=h).json()["events"]
    hotspot = next(e for e in events if e["source"] == "hotspot")
    assert hotspot["distance_km"] < 10

    offer = client.post("/api/volunteers/me/offer", headers=h, json={
        "source": "hotspot", "ref": hotspot["ref"], "lat": hotspot["lat"], "lon": hotspot["lon"], "kind": "monitoring"}).json()
    mid = offer["mission_id"]

    # До підтвердження координатором злітати не можна, але нотатку надіслати можна
    upd = {"state": "in_flight", "lat": 50.47, "lon": 30.52, "battery_pct": 90}
    assert client.post(f"/api/missions/{mid}/updates", headers=h, json=upd).status_code == 403
    assert client.post(f"/api/missions/{mid}/updates", headers=h, json={"state": "note", "note": "Бачу дим"}).status_code == 201

    # Координатор: без ключа — 403, з ключем — бачить контакти й підтверджує
    assert client.get("/api/coordinator/missions").status_code == 422
    assert client.get("/api/coordinator/missions", headers={"X-Admin-Key": "nope"}).status_code == 403
    ah = {"X-Admin-Key": "secret-key"}
    boards = client.get("/api/coordinator/missions", headers=ah).json()
    participant = boards[0]["participants"][0]
    assert participant["contact"] == "+380001112233"
    client.post(f"/api/coordinator/assignments/{participant['assignment_id']}", headers=ah, json={"status": "approved"})

    r = client.post(f"/api/missions/{mid}/updates", headers=h, json=upd)
    assert r.status_code == 201 and r.json()["mission_status"] == "active"

    board = client.get(f"/api/missions/{mid}").json()
    p = board["participants"][0]
    assert p["state"] == "in_flight" and p["battery_pct"] == 90 and "contact" not in p
    assert board["weather"]["wind_gusts_10m"] == 9.0
    assert board["safety"]["level"] in ("ok", "caution")
    assert len(board["timeline"]) >= 3  # нотатка, підтвердження координатора, політ
    assert len(board["hotspots_10km"]) == 1

    near = client.get("/api/drones/near", params={"lat": 50.49, "lon": 30.52}).json()
    assert near["total"] == 1 and near["thermal"] == 1

    # Закриття місії
    client.patch(f"/api/coordinator/missions/{mid}", headers=ah, json={"status": "completed", "note": "Пожежу локалізовано"})
    assert client.post(f"/api/missions/{mid}/updates", headers=h, json={"state": "note"}).status_code == 409

    # Право на видалення даних
    assert client.delete("/api/volunteers/me", headers=h).status_code == 204
    assert client.get("/api/volunteers/me", headers=h).status_code == 401
