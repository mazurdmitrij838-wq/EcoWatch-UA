def _create_station(client, name="Тестова"):
    r = client.post("/api/stations", json={"name": name, "latitude": 50.45, "longitude": 30.52})
    assert r.status_code == 201, r.text
    return r.json()


def test_station_crud(client):
    station = _create_station(client)
    assert client.post(
        "/api/stations", json={"name": "Тестова", "latitude": 1, "longitude": 1}
    ).status_code == 409
    assert client.post(
        "/api/stations", json={"name": "Погана", "latitude": 100, "longitude": 1}
    ).status_code == 422
    assert [s["name"] for s in client.get("/api/stations").json()] == ["Тестова"]

    assert client.delete(f"/api/stations/{station['id']}").status_code == 204
    assert client.get("/api/stations").json() == []
    assert client.get(f"/api/stations/{station['id']}/summary").status_code == 404


def test_collect_analyse_and_alert(client):
    station = _create_station(client)
    sid = station["id"]

    first = client.post("/api/collect").json()
    assert first[0]["error"] is None
    assert first[0]["inserted"] == first[0]["fetched"] > 0
    assert first[0]["alerts"] >= 1

    # Повторний збір тих самих даних — без дублікатів вимірювань і сповіщень.
    again = client.post(f"/api/collect?station_id={sid}&past_days=14").json()
    assert again[0]["inserted"] == 0
    assert again[0]["alerts"] == 0

    alerts = client.get("/api/alerts", params={"station_id": sid}).json()
    kinds = {(a["parameter"], a["kind"]) for a in alerts}
    assert ("pm2_5", "anomaly") in kinds
    assert all(a["severity"] in {"warning", "critical"} for a in alerts)

    summary = {i["parameter"]: i for i in client.get(f"/api/stations/{sid}/summary").json()}
    assert summary["pm2_5"]["value"] == 90.0
    assert summary["pm2_5"]["limit"] == 15

    series = client.get(
        f"/api/stations/{sid}/measurements", params={"parameter": "pm2_5", "hours": 48}
    ).json()
    assert len(series["points"]) >= 47
    assert series["unit"] == "µg/m³"

    trend = client.get(
        f"/api/stations/{sid}/trend", params={"parameter": "temperature", "days": 7}
    ).json()
    assert trend["direction"] == "rising"
    assert trend["slope_per_day"] > 0

    changes = client.get("/api/changes", params={"days": 7}).json()
    temp = next(c for c in changes if c["parameter"] == "temperature")
    assert temp["change_pct"] > 0

    alert_id = alerts[0]["id"]
    assert client.post(f"/api/alerts/{alert_id}/ack").json()["acknowledged"] is True
    open_ids = {a["id"] for a in client.get("/api/alerts", params={"acknowledged": False}).json()}
    assert alert_id not in open_ids


def test_fires_and_fire_nearby_alert(client):
    sid = _create_station(client)["id"]
    client.post("/api/collect")
    fires = client.get("/api/fires", params={"hours": 24}).json()
    assert len(fires) == 2
    alerts = client.get("/api/alerts", params={"station_id": sid}).json()
    nearby = [a for a in alerts if a["kind"] == "fire_nearby"]
    assert len(nearby) == 1
    assert "1 fire hotspot" in nearby[0]["message_en"]
    assert "найближчий" in nearby[0]["message"]


def test_heat_fire_report(client):
    sid = _create_station(client)["id"]
    r = client.get(
        f"/api/stations/{sid}/heat-fire", params={"start": "2024-07-01", "end": "2024-07-31"}
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["days"]) == 31
    s = body["summary"]
    # 60 днів «розігріву» починаються з дощу, далі 90 сухих спекотних днів → високий клас небезпеки
    assert s["max_fire_class"] >= 4
    assert s["hot_days"] == 31 and s["heatwaves"] == 1 and s["longest_heatwave"] == 31
    assert s["tropical_nights"] == 31

    bad = client.get(f"/api/stations/{sid}/heat-fire", params={"start": "2024-08-01", "end": "2024-07-01"})
    assert bad.status_code == 422


def test_unknown_parameter(client):
    sid = _create_station(client)["id"]
    r = client.get(f"/api/stations/{sid}/measurements", params={"parameter": "xyz"})
    assert r.status_code == 422


def test_dashboard_served(client):
    for path in ("/", "/stations", "/drones", "/about"):
        r = client.get(path)
        assert r.status_code == 200, path
        assert "EcoWatch UA" in r.text
    assert client.get("/health").json()["status"] == "ok"
