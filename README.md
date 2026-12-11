# EcoWatch UA — Wildfire Risk Alerts for Ukraine and its Borderlands

**GENIUS Olympiad 2027 · Coding · Topic: Extreme Heat & Wildfires**

Live: https://eco.shukach.pro · Project map: `/about`

EcoWatch UA finds **wildfire risk zones in Ukraine and within 50 km of its borders**:
Poland, Slovakia, Hungary, Romania, Moldova, Belarus and Russia. It combines three independent sources:

1. 🛰️ **Satellite monitoring:** NASA FIRMS active-fire hotspots (VIIRS, MODIS) and daily satellite images (NASA GIBS).
2. 🌡️ **Temperature and weather dynamics:** the Nesterov fire-danger index, heatwaves and a 7-day forecast for every zone (Open-Meteo, ERA5).
3. 📰 **Media monitoring:** fire reports found in Ukrainian news by the *Shukach* news-monitoring system, classified and placed on the map.

It warns about high-risk regions and runs a **platform for citizens with drones**. Volunteers near a fire or a high-risk zone
can offer their drone for monitoring or firefighting. After a coordinator approves the flight, everyone in the mission
sees each drone's status, battery and position, and the wind on site.

## Why

- Ukrainian summers are getting hotter and longer. In summer 2024 the system counts 61 days ≥ 30 °C and fire danger class V in Zaporizhzhia.
- Because of the war, many fires start after shelling in places where firefighters cannot work.
- Fire information is scattered between satellite maps, weather sites and the news. Nobody combines them for the border areas.
- Many people own drones (including thermal ones) and want to help, but there is no safe way to connect them with fires and coordinators.

## Project map

```
 🛰 Satellite (NASA FIRMS, GIBS)   🌡 Temperature (Open-Meteo, ERA5)   📰 Media (Shukach: Sphinx + news DB)
                  \                         |                                /
                   ▼                        ▼                               ▼
       ┌────────────────── Risk analysis core (Python) ──────────────────┐
       │ 408 zones 0.5°×0.5° · Ukraine + 50 km (geoBoundaries, EPSG:3035) │
       │ Nesterov class I–V + heatwave + hotspots (48 h) + news (72 h)    │
       └─────────────────────────────────────────────────────────────────┘
              ▼                        ▼                           ▼
        🗺 Risk map              🔔 Region alerts          🚁 Drone volunteer platform
    (zones, fires, news,      (level IV–V, heat, fire   (nearby events → offer help → coordinator
     drones, imagery)          near a station, API)       approval → live drone monitoring)
```

## Risk model

**Nesterov index:** `G = Σ T·(T − Td)` over days without rain. A day with ≥ 3 mm of rain resets it to 0.
Classes: I ≤ 300 · II ≤ 1000 · III ≤ 4000 · IV ≤ 10000 · V > 10000.

**Risk level of a zone (1–5):**

```
level = fire-danger class (today)
      + 1  if a heatwave is going on (≥ 3 days with Tmax ≥ 30 °C)
      + 1  if there are ≥ 1 satellite hotspots in the last 48 h (+2 for ≥ 5)
      + 1  if the media reported an ecosystem fire or a fire after an attack (72 h)
      (limited to 1…5)
```

**News processing:**
1. Full-text search for fire words.
2. Classification:
   - **ecosystem fire**: forest, grass, reeds, peat, stubble, fields;
   - **fire after an attack**: shelling, drones, missiles;
   - house fires are ignored.
3. Geolocation by town name (GeoNames, Ukrainian names; case endings handled), then by region name, then by the media outlet's region.

## Drone volunteer platform

| Step | What happens |
|---|---|
| Register | Call sign, drone model and abilities (video, thermal, firefighting, delivery, lighting), flight time, maximum wind, help radius. Contacts are visible **only to coordinators**; the public sees an approximate location (≈ 5 km). |
| Nearby events | Satellite hotspots, level IV–V zones, fire news and open missions within the volunteer's radius |
| Offer help | One click creates a mission, or joins an existing one |
| Approval | A coordinator (State Emergency Service or community) approves the flight. **Flight states are blocked until approval.** |
| Monitoring | The pilot reports *en route → in flight → on site → returning → landed* with battery, altitude, GPS position and notes. The mission board shows all drones on a map, a log, and the wind and gusts compared with each drone's limit (OK / caution / NO FLY). |
| Privacy | A volunteer can delete all their data at any time |

⚠ Under martial law, civilian drone flights in Ukraine are restricted. The platform states that flights are allowed
only after coordinator approval, in coordination with the State Emergency Service (101), and only for legally permitted pilots.

## Mobile app (Android) and push notifications

EcoWatch UA is a Progressive Web App: one code base serves the website and the phone app.

- **Install:** open https://eco.shukach.pro in Chrome on Android and tap *Install app* (📲). The app gets its own icon,
  opens full-screen and shows the last loaded data when the phone is offline.
- **Push notifications (🔔):** choose *near my location* (GPS + radius) or the *whole monitored area*, and level IV+ or V only.
  The server sends a push when a new level IV–V zone alert appears near that place. Drone owners registered on the same
  phone also get **new missions inside their help radius** and the **coordinator's decision** on their flight.
- **APK for Google Play / direct install:** the PWA is wrapped as a Trusted Web Activity (see below).

How it works: `app/static/manifest.webmanifest` (name, icons, colours), `app/static/sw.js` (offline cache, push display,
click opens the right map point or mission), `app/static/pwa.js` (install button, notification settings),
`app/push.py` + `app/api_push.py` (subscriptions and Web Push with VAPID keys; expired subscriptions are deleted automatically).

Server setup: `python tools/gen_vapid.py >> .env` (the private key is a secret), restart the service.

### Building the Android APK

1. Go to https://www.pwabuilder.com, enter `https://eco.shukach.pro`, choose **Android → Generate package**
   (package id e.g. `pro.shukach.eco`). You get a signed `.apk` (for phones), an `.aab` (for Google Play),
   a **signing key** (keep it safe — it is needed for every update) and `assetlinks.json`.
2. Put the package id and the SHA-256 fingerprint from that file into the server `.env`:
   `TWA_PACKAGE=pro.shukach.eco` and `TWA_SHA256=AB:CD:…`, restart. The server then serves
   `/.well-known/assetlinks.json`, and the app opens without the browser address bar.
3. Install the `.apk` on a phone (allow *install from unknown sources*) or upload the `.aab` to Google Play Console.

## Architecture

| Module | Purpose |
|---|---|
| `app/region.py`, `tools/build_region.py` | borders, 50-km zone, grid, towns |
| `app/sources.py` | Open-Meteo (current, archive, forecast, many points per request), NASA FIRMS |
| `app/news.py` | Shukach media monitoring: SphinxQL search, classification, geolocation |
| `app/wildfire.py` | Nesterov index, heatwaves, tropical nights (pure functions) |
| `app/risk.py` | zone risk levels, region alerts |
| `app/drones.py`, `app/api_drones.py` | volunteers, missions, drone updates, flight safety |
| `app/analysis.py`, `app/collector.py` | stations, anomalies, trends, hourly collection |
| `app/push.py`, `app/api_push.py` | push notifications: subscriptions, risk near you, missions for drone owners |
| `app/static/` | web pages: risk map, drones, stations, project map (Leaflet, Chart.js); PWA: manifest, service worker, `pwa.js` |

**Stack:**
- Python 3.10+, FastAPI, SQLAlchemy 2, PostgreSQL, Shapely, pyproj, httpx, PyMySQL;
- Leaflet and Chart.js in the browser;
- Linux, systemd, Apache and HTTPS on the server.

Data is collected every hour. The grid weather is updated every 12 h, in small batches to respect API limits.

## Run locally

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt        # Windows: .venv\Scripts\pip
export DATABASE_URL=sqlite:///./eco.db                # or postgresql+psycopg://…
export ADMIN_KEY=choose-a-coordinator-key
.venv/bin/uvicorn app.main:app --reload
```

Open http://localhost:8000. The API documentation is at `/docs`. All settings are listed in `.env.example`.
Media monitoring needs read-only access to a Shukach database (`SHUKACH_DB_URL`). Without it, that block is switched off.

## Tests

`python -m pytest`: 38 tests covering the Nesterov index, heatwaves, the risk formula, borders and the 50-km zone,
news classification and geolocation, FIRMS parsing, the full mission flow (offer → approval → flight → completion),
privacy rules, push notifications (only subscribers near a high-risk zone are notified; volunteers get missions in
their radius) and the PWA files. The tests use simulated data and need no internet.

## AI usage

*GENIUS rules allow AI tools but require explaining how they were used.*

> **To the author:** fill this in honestly, in your own words, before you submit. Describe what you did yourself (the idea,
> the concept with satellites, temperature, the Shukach media monitoring and the drone platform, design decisions,
> testing, checking the results) and what the AI assistant did. Judges will ask about the code, so be ready to explain every part.

- AI assistant used: Claude (Anthropic), as a coding assistant.
- What the AI helped with: …
- What I did myself: …
- How I checked the results: …

## Limitations and next steps

- Air-quality data and grid weather are model data (CAMS, Open-Meteo). Ground sensors could be added.
- The Nesterov index ignores wind and vegetation. Next steps: the Canadian Fire Weather Index and NDVI or burned areas from Sentinel-2.
- Notifications through Telegram for volunteers and communities (push notifications to phones already work).
- Live telemetry straight from drone SDKs. The API endpoint `POST /api/missions/{id}/updates` is ready for it.

## Data sources and licences

NASA FIRMS and NASA GIBS (public), Esri World Imagery, Open-Meteo (CC BY 4.0), geoBoundaries (ODbL and others),
GeoNames (CC BY 4.0), WHO Air Quality Guidelines 2021, the Shukach media monitoring system.
