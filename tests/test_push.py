"""Push-сповіщення: підписка, ризик поруч, місії для власників дронів, мобільний додаток (PWA)."""
import json

import pytest

from app import push
from app.config import settings

SUB = {"endpoint": "https://push.example.org/abc", "keys": {"p256dh": "BPub", "auth": "secret"}}


@pytest.fixture()
def sent(monkeypatch):
    """Перехоплює надсилання: список (endpoint, payload)."""
    out = []
    monkeypatch.setattr(settings, "vapid_public_key", "BPublicKey")
    monkeypatch.setattr(settings, "vapid_private_key", "private")
    monkeypatch.setattr(push, "BACKGROUND", False)
    monkeypatch.setattr(push, "sender", lambda info, payload: out.append((info["endpoint"], json.loads(payload))))
    return out


def test_push_disabled_without_keys(client):
    assert client.get("/api/push/key").json()["enabled"] is False
    assert client.post("/api/push/subscribe", json={"subscription": SUB}).status_code == 503


def test_subscribe_status_test_unsubscribe(client, sent):
    assert client.get("/api/push/key").json() == {"enabled": True, "public_key": "BPublicKey"}
    r = client.post("/api/push/subscribe", json={"subscription": SUB, "lat": 46.5, "lon": 30.7, "radius_km": 40})
    assert r.status_code == 200 and r.json()["radius_km"] == 40
    # Повторна підписка того самого телефона оновлює налаштування, а не дублює
    client.post("/api/push/subscribe", json={"subscription": SUB, "lat": 46.5, "lon": 30.7, "min_level": 5})
    st = client.post("/api/push/status", json={"endpoint": SUB["endpoint"]}).json()
    assert st["subscribed"] and st["min_level"] == 5
    assert client.post("/api/push/subscribe", json={"subscription": SUB, "lat": 46.5}).status_code == 422
    assert client.post("/api/push/subscribe", json={"subscription": {**SUB, "endpoint": "http://x"}}).status_code == 422

    assert client.post("/api/push/test", json={"endpoint": SUB["endpoint"]}).json() == {"sent": 1}
    assert sent[-1][1]["title"] == "EcoWatch UA"
    client.post("/api/push/unsubscribe", json={"endpoint": SUB["endpoint"]})
    assert client.post("/api/push/status", json={"endpoint": SUB["endpoint"]}).json() == {"subscribed": False}


def test_zone_risk_push_only_near(client, sent):
    # Одеса (південь — спекотно й сухо у FakeSource → високий ризик), Чернігів (північ — низький)
    client.post("/api/push/subscribe", json={"subscription": SUB, "lat": 46.48, "lon": 30.72, "radius_km": 30})
    far = {**SUB, "endpoint": "https://push.example.org/north"}
    client.post("/api/push/subscribe", json={"subscription": far, "lat": 51.5, "lon": 31.3, "radius_km": 30, "lang": "en"})
    everywhere = {**SUB, "endpoint": "https://push.example.org/all"}
    client.post("/api/push/subscribe", json={"subscription": everywhere, "lang": "en"})

    client.post("/api/collect")
    endpoints = [e for e, _ in sent]
    assert SUB["endpoint"] in endpoints
    assert everywhere["endpoint"] in endpoints
    assert far["endpoint"] not in endpoints
    msg = next(p for e, p in sent if e == SUB["endpoint"])
    assert msg["title"].startswith("🔥 Ризик пожежі") and "км від вас" in msg["body"]
    assert msg["url"].startswith("/?lat=")


def test_expired_subscription_removed(client, sent, monkeypatch):
    client.post("/api/push/subscribe", json={"subscription": SUB})
    monkeypatch.setattr(push, "sender", lambda info, payload: 410)
    client.post("/api/push/test", json={"endpoint": SUB["endpoint"]})
    assert client.post("/api/push/status", json={"endpoint": SUB["endpoint"]}).json() == {"subscribed": False}


def test_volunteer_gets_mission_and_approval(client, sent, monkeypatch):
    monkeypatch.setattr(settings, "admin_key", "k")
    token = client.post("/api/volunteers", json={
        "name": "Сокіл", "contact": "+380001112233", "drone_model": "DJI Mavic 3T", "capabilities": ["video"],
        "latitude": 50.45, "longitude": 30.52, "radius_km": 30, "consent": True}).json()["token"]
    r = client.post("/api/push/subscribe", headers={"X-Volunteer-Token": token},
                    json={"subscription": SUB, "lat": 50.45, "lon": 30.52})
    assert r.json()["volunteer"] is True

    ah = {"X-Admin-Key": "k"}
    far = client.post("/api/coordinator/missions", headers=ah, json={"title": "Львів", "lat": 49.84, "lon": 24.03})
    assert far.status_code == 201 and not sent  # поза радіусом — тиша
    mid = client.post("/api/coordinator/missions", headers=ah,
                      json={"title": "Дим біля Ірпеня", "lat": 50.52, "lon": 30.25}).json()["id"]
    assert sent[-1][1]["title"] == "🚁 Нова місія поруч: Дим біля Ірпеня"
    assert sent[-1][1]["url"] == f"/drones#mission-{mid}"

    h = {"X-Volunteer-Token": token}
    client.post("/api/volunteers/me/offer", headers=h,
                json={"source": "mission", "ref": f"mission:{mid}", "lat": 50.52, "lon": 30.25})
    aid = client.get("/api/coordinator/missions", headers=ah).json()[0]["participants"][0]["assignment_id"]
    client.post(f"/api/coordinator/assignments/{aid}", headers=ah, json={"status": "approved"})
    assert sent[-1][1]["title"] == "✅ Виліт підтверджено"


def test_pwa_files(client, monkeypatch):
    m = client.get("/manifest.webmanifest")
    assert m.status_code == 200 and m.json()["display"] == "standalone"
    sizes = {i["sizes"] for i in m.json()["icons"]}
    assert {"192x192", "512x512"} <= sizes
    for icon in m.json()["icons"]:
        assert client.get(icon["src"]).status_code == 200
    sw = client.get("/sw.js")
    assert sw.status_code == 200 and "push" in sw.text and sw.headers["service-worker-allowed"] == "/"
    assert client.get("/offline").status_code == 200

    assert client.get("/.well-known/assetlinks.json").json() == []
    monkeypatch.setattr(settings, "twa_package", "pro.shukach.eco")
    monkeypatch.setattr(settings, "twa_sha256", "AA:BB")
    links = client.get("/.well-known/assetlinks.json").json()
    assert links[0]["target"]["package_name"] == "pro.shukach.eco"
