"use strict";

addI18n({
  en: {
    mapTitle: "Wildfire risk zones: Ukraine + 50 km of neighbouring countries",
    imageryDate: "Satellite image date:",
    refresh: "Refresh",
    legendLevel: "Risk:",
    lvl1: "I low", lvl2: "II moderate", lvl3: "III elevated", lvl4: "IV high", lvl5: "V extreme",
    legendFire: "satellite fire", legendNews: "news report", legendDrone: "volunteer drone", legendMission: "drone mission",
    formula: "Risk level = Nesterov fire-danger class (temperature, humidity, days without rain) + heatwave + satellite fire hotspots (48 h) + ecosystem-fire reports (72 h, Shukach and Telegram) + shelling (fire after an attack, a satellite fire within 10 km of the front line, or ≥ 6 h of air-raid alerts in 24 h). Grid 0.5° × 0.5°.",
    legendFront: "front line (DeepState)", legendFrontFire: "fire near the front", legendAlert: "air-raid alert now",
    conflictTitle: "Shelling: air-raid alerts by region",
    conflictNote: "Purple — alert now; red — 6 h or more of alerts in 24 h (adds +1 to wildfire risk). Source: ubilling.net.ua / Vadym Klymenko API.",
    noAlertsNow: "No air-raid alerts right now.",
    popShell: "Shelling signs", popShellNews: "reports", popShellFront: "fires near front", popShellAlert: "alerts 24 h",
    layerConflict: "Shelling: front line, alerts", frontFire: "Satellite fire near the front line (likely combat-related)", hours: "h",
    regionsTitle: "Regions by risk",
    newsTitle: "Fire news (Shukach media + Telegram)",
    newsAll: "All", newsNature: "Ecosystem fires", newsAttack: "Fires after attacks",
    alertsTitle: "Alerts",
    footer: "Data: NASA FIRMS (VIIRS/MODIS), NASA GIBS imagery, Esri World Imagery, Open-Meteo (ERA5, forecasts), Shukach media monitoring, official Telegram channels (SES, Air Force, regional administrations), air-raid alerts (ubilling.net.ua), front line DeepStateMap, geoBoundaries, GeoNames.",
    ovZones: "zones", ovHigh: "high/extreme", ovFires: "satellite fires 48 h", ovNews: "fire news 72 h",
    ovDrones: "volunteer drones", ovMissions: "active missions", ovUpdated: "updated",
    thRegion: "Region", thLevel: "Risk", thFires: "Fires", thNews: "News", thForecast: "Forecast",
    noNews: "No fire news in the last 72 hours.", noAlerts: "No active alerts.",
    popLevel: "Risk level", popFireClass: "Fire danger (Nesterov)", popForecast: "7-day forecast", popTmax: "Max temperature",
    popDry: "Days without rain", popHot: "Satellite hotspots (48 h)", popNews: "News: ecosystem / after attacks",
    popHeat: "Heatwave", popDrones: "Volunteer drones in reach", popThermal: "thermal", popExt: "firefighting",
    popHelp: "I have a drone nearby →", yes: "yes", no: "no",
    nature: "ecosystem fire", attack: "after attack", approx: "approx. location",
    firePopup: "Satellite fire hotspot", power: "Fire power", satellite: "Satellite",
    layerRisk: "Risk zones", layerFires: "Satellite fires (48 h)", layerNews: "Fire news", layerDrones: "Drones & missions",
    layerBorders: "Borders", baseMap: "Map", baseSat: "Satellite (Esri)", baseModis: "NASA MODIS Terra (daily)", baseViirs: "NASA VIIRS NOAA-20 (daily)",
    mission: "Mission", flying: "flying", approved: "approved", offered: "offered", open: "open", active: "active",
    droneVol: "Volunteer drone (approximate location)",
  },
  uk: {
    mapTitle: "Зони ризику пожеж: Україна + 50 км сусідніх країн",
    imageryDate: "Дата супутникового знімка:",
    refresh: "Оновити",
    legendLevel: "Ризик:",
    lvl1: "I низький", lvl2: "II помірний", lvl3: "III підвищений", lvl4: "IV високий", lvl5: "V надзвичайний",
    legendFire: "пожежа зі супутника", legendNews: "повідомлення ЗМІ", legendDrone: "дрон-волонтер", legendMission: "місія дронів",
    formula: "Рівень ризику = клас пожежної небезпеки Нестерова (температура, вологість, дні без дощу) + хвиля спеки + супутникові осередки пожеж (48 год) + повідомлення про пожежі в екосистемах (72 год, Шукач і Telegram) + обстріли (пожежа після атаки, супутниковий осередок ближче 10 км до лінії фронту або ≥ 6 год повітряної тривоги за добу). Сітка 0,5° × 0,5°.",
    legendFront: "лінія фронту (DeepState)", legendFrontFire: "пожежа біля фронту", legendAlert: "повітряна тривога зараз",
    conflictTitle: "Обстріли: повітряні тривоги по областях",
    conflictNote: "Фіолетовий — тривога зараз; червоний — 6 год і більше тривог за добу (+1 до ризику пожеж). Джерело: ubilling.net.ua / Vadym Klymenko API.",
    noAlertsNow: "Зараз повітряних тривог немає.",
    popShell: "Ознаки обстрілів", popShellNews: "повідомлень", popShellFront: "пожеж біля фронту", popShellAlert: "тривог за добу",
    layerConflict: "Обстріли: фронт, тривоги", frontFire: "Супутниковий осередок біля лінії фронту (ймовірно від бойових дій)", hours: "год",
    regionsTitle: "Регіони за ризиком",
    newsTitle: "Новини про пожежі («Шукач» + Telegram)",
    newsAll: "Усі", newsNature: "Пожежі в екосистемах", newsAttack: "Пожежі після обстрілів",
    alertsTitle: "Сповіщення",
    footer: "Дані: NASA FIRMS (VIIRS/MODIS), знімки NASA GIBS, Esri World Imagery, Open-Meteo (ERA5, прогнози), моніторинг ЗМІ «Шукач», офіційні Telegram-канали (ДСНС, Повітряні сили, ОВА), повітряні тривоги (ubilling.net.ua), лінія фронту DeepStateMap, geoBoundaries, GeoNames.",
    ovZones: "зон", ovHigh: "високий/надзвичайний", ovFires: "пожеж зі супутника за 48 год", ovNews: "новин про пожежі за 72 год",
    ovDrones: "дронів-волонтерів", ovMissions: "активних місій", ovUpdated: "оновлено",
    thRegion: "Регіон", thLevel: "Ризик", thFires: "Пожежі", thNews: "Новини", thForecast: "Прогноз",
    noNews: "За останні 72 години новин про пожежі немає.", noAlerts: "Активних сповіщень немає.",
    popLevel: "Рівень ризику", popFireClass: "Пожежна небезпека (Нестеров)", popForecast: "Прогноз на 7 діб", popTmax: "Макс. температура",
    popDry: "Днів без дощу", popHot: "Супутникові осередки (48 год)", popNews: "Новини: екосистеми / після обстрілів",
    popHeat: "Хвиля спеки", popDrones: "Дронів-волонтерів у досяжності", popThermal: "тепловізор", popExt: "гасіння",
    popHelp: "Маю дрон поруч →", yes: "так", no: "ні",
    nature: "пожежа в екосистемі", attack: "після обстрілу", approx: "приблизне місце",
    firePopup: "Осередок пожежі (супутник)", power: "Потужність", satellite: "Супутник",
    layerRisk: "Зони ризику", layerFires: "Пожежі зі супутника (48 год)", layerNews: "Новини про пожежі", layerDrones: "Дрони та місії",
    layerBorders: "Кордони", baseMap: "Карта", baseSat: "Супутник (Esri)", baseModis: "NASA MODIS Terra (щодня)", baseViirs: "NASA VIIRS NOAA-20 (щодня)",
    mission: "Місія", flying: "у польоті", approved: "підтверджено", offered: "запропоновано", open: "відкрита", active: "активна",
    droneVol: "Дрон-волонтер (приблизне місце)",
  },
});

const state = { cells: [], region: null, layers: {}, baseLayers: {}, control: null };

// ------------------------------------------------------------------ карта та шари

const map = L.map("riskMap", { zoomSnap: 0.5 }).setView([48.6, 31.5], 6);
// Перехід із push-сповіщення: /?lat=..&lon=.. — одразу показати зону ризику
const focus = new URLSearchParams(location.search);
if (focus.has("lat") && focus.has("lon")) map.setView([Number(focus.get("lat")), Number(focus.get("lon"))], 8);

function yesterdayIso() {
  return new Date(Date.now() - 864e5).toISOString().slice(0, 10);
}

function gibs(layer, date) {
  return L.tileLayer(
    `https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/${layer}/default/${date}/GoogleMapsCompatible_Level9/{z}/{y}/{x}.jpg`,
    { maxNativeZoom: 9, maxZoom: 14, attribution: "Imagery: NASA GIBS / EOSDIS" }
  );
}

function buildBaseLayers() {
  const date = $("#imageryDate").value || yesterdayIso();
  return {
    map: L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 18, attribution: "&copy; OpenStreetMap" }),
    sat: L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
      maxZoom: 18, attribution: "Imagery &copy; Esri, Maxar, Earthstar Geographics",
    }),
    modis: gibs("MODIS_Terra_CorrectedReflectance_TrueColor", date),
    viirs: gibs("VIIRS_NOAA20_CorrectedReflectance_TrueColor", date),
  };
}

function rebuildControl() {
  let activeBase = "map";
  for (const [k, l] of Object.entries(state.baseLayers)) if (map.hasLayer(l)) activeBase = k;
  Object.values(state.baseLayers).forEach((l) => map.removeLayer(l));
  state.baseLayers = buildBaseLayers();
  state.baseLayers[activeBase].addTo(map).bringToBack();
  if (state.control) state.control.remove();
  state.control = L.control.layers(
    { [t("baseMap")]: state.baseLayers.map, [t("baseSat")]: state.baseLayers.sat, [t("baseModis")]: state.baseLayers.modis, [t("baseViirs")]: state.baseLayers.viirs },
    {
      [t("layerRisk")]: state.layers.risk,
      [t("layerFires")]: state.layers.fires,
      [t("layerNews")]: state.layers.news,
      [t("layerDrones")]: state.layers.drones,
      [t("layerConflict")]: state.layers.conflict,
      [t("layerBorders")]: state.layers.borders,
    },
    { collapsed: window.innerWidth < 700 }  // на телефоні — згорнуто, щоб не закривати карту
  ).addTo(map);
}

["risk", "fires", "news", "drones", "conflict", "borders"].forEach((k) => (state.layers[k] = L.layerGroup().addTo(map)));

async function loadBorders() {
  const r = await api("/api/region");
  state.region = r;
  const g = state.layers.borders;
  g.clearLayers();
  L.geoJSON(r.zone, { style: { color: "#c9362c", weight: 1.5, dashArray: "6 4", fill: false }, interactive: false }).addTo(g);
  L.geoJSON(r.ukraine, { style: { color: "#1d4ed8", weight: 2, fill: false }, interactive: false }).addTo(g);
  for (const o of r.oblasts) {
    L.geoJSON(o.geometry, { style: { color: "#1d4ed8", weight: 0.6, opacity: 0.5, fill: false }, interactive: false }).addTo(g);
  }
}

function driverText(c) {
  return [
    `${t("popFireClass")}: <b>${ROMAN[c.fire_class]}</b> (${fmtNum(c.nesterov)})`,
    `${t("popForecast")}: <b>${ROMAN[c.forecast_class]}</b>`,
    `${t("popTmax")}: <b>${fmtNum(c.t_max)} °C</b> · ${t("popDry")}: <b>${c.dry_days}</b>`,
    `${t("popHeat")}: <b>${c.heatwave ? t("yes") : t("no")}</b>`,
    `${t("popHot")}: <b>${c.hotspots_48h}</b>${c.frp_48h ? ` (${fmtNum(c.frp_48h)} MW)` : ""}`,
    `${t("popNews")}: <b>${c.news_nature_72h} / ${c.news_attack_72h}</b>`,
    `${t("popShell")}: <b>${c.shelling ? "+1" : "0"}</b> <span class="muted">(${t("popShellNews")}: ${c.news_attack_72h} · ${t("popShellFront")}: ${c.front_hotspots_48h} · ${t("popShellAlert")}: ${fmtNum(c.alert_hours_24h)} ${t("hours")})</span>`,
  ].join("<br>");
}

function placeName(c) {
  if (c.country === "UKR" && c.oblast && state.region) {
    const o = state.region.oblasts.find((x) => x.key === c.oblast);
    if (o) return Common.lang === "uk" ? o.name : `${o.name_en}, ${t("countries").UKR}`;
  }
  return t("countries")[c.country] || c.country;
}

async function loadCells() {
  state.cells = await api("/api/risk/cells");
  const g = state.layers.risk;
  g.clearLayers();
  const half = (state.region?.step || 0.5) / 2;
  for (const c of state.cells) {
    const rect = L.rectangle(
      [[c.lat - half, c.lon - half], [c.lat + half, c.lon + half]],
      { color: LEVEL_COLORS[c.level], weight: 0.5, fillColor: LEVEL_COLORS[c.level], fillOpacity: 0.15 + c.level * 0.08 }
    );
    rect.bindPopup(() => {
      const div = document.createElement("div");
      div.innerHTML = `<b>${esc(placeName(c))}</b><br>${t("popLevel")}: <span class="fire-badge c${c.level}">${ROMAN[c.level]} · ${esc(t("levels")[c.level])}</span><br>${driverText(c)}
        <div class="drones-near muted">${esc(t("popDrones"))}: …</div>
        <a href="/drones?lat=${c.lat}&lon=${c.lon}">${esc(t("popHelp"))}</a>`;
      api(`/api/drones/near?lat=${c.lat}&lon=${c.lon}`).then((n) => {
        div.querySelector(".drones-near").textContent = `${t("popDrones")}: ${n.total} (${t("popThermal")}: ${n.thermal}, ${t("popExt")}: ${n.extinguish})`;
      }).catch(() => {});
      return div;
    });
    rect.addTo(g);
  }
}

async function loadFires() {
  const fires = await api("/api/fires?hours=48");
  const g = state.layers.fires;
  g.clearLayers();
  for (const f of fires) {
    L.circleMarker([f.latitude, f.longitude], {
      radius: Math.min(3 + Math.sqrt(f.frp || 1) * 1.5, 14), color: "#7a1a12", weight: 1, fillColor: "#ff3b1f", fillOpacity: 0.85,
    }).bindPopup(
      `<b>${esc(t("firePopup"))}</b><br>${esc(fmtTime(f.detected_at))} (${esc(fmtAgo(f.detected_at))})<br>` +
      `${esc(t("power"))}: ${f.frp !== null ? esc(fmtNum(f.frp)) + " MW" : "—"}<br>${esc(t("satellite"))}: ${esc(f.satellite)}<br>` +
      `<a href="/drones?lat=${f.latitude}&lon=${f.longitude}">${esc(t("popHelp"))}</a>`
    ).addTo(g);
  }
  return fires.length;
}

async function loadNews() {
  const cat = $("#newsFilter").value;
  const news = await api(`/api/news?hours=72${cat ? `&category=${cat}` : ""}`);
  const g = state.layers.news;
  g.clearLayers();
  for (const n of news.filter((x) => x.lat !== null)) {
    L.marker([n.lat, n.lon], {
      icon: L.divIcon({ className: `news-pin ${n.category}`, html: "📰", iconSize: [22, 22] }),
    }).bindPopup(
      `<b>${esc(n.title)}</b><br><span class="muted">${esc(n.source)} · ${esc(fmtAgo(n.published_at))}</span><br>` +
      `${esc(t(n.category))}${n.geo_method !== "place" ? ` · ${esc(t("approx"))}` : ""}: ${esc(n.place || "")}<br>` +
      `<a href="${esc(n.url)}" target="_blank" rel="noopener">↗ ${esc(n.source)}</a>`
    ).addTo(g);
  }
  const feed = $("#newsFeed");
  feed.innerHTML = news.length
    ? news.slice(0, 40).map((n) => `
        <div class="feed-item">
          <span class="badge ${n.category === "nature" ? "critical" : "warning"}">${esc(t(n.category))}</span>
          <a href="${esc(n.url)}" target="_blank" rel="noopener">${esc(n.title)}</a>
          <div class="muted small">${esc(n.place || "—")} · ${esc(n.source)} · ${esc(fmtAgo(n.published_at))}</div>
        </div>`).join("")
    : `<p class="muted">${esc(t("noNews"))}</p>`;
  return news.length;
}

async function loadDrones() {
  const d = await api("/api/drones/public");
  const g = state.layers.drones;
  g.clearLayers();
  for (const v of d.volunteers) {
    L.circleMarker([v.approx_lat, v.approx_lon], { radius: 6, color: "#fff", weight: 1.5, fillColor: "#2563eb", fillOpacity: 0.9 })
      .bindTooltip(`${t("droneVol")}: ${v.name} · ${v.drone_model}`).addTo(g);
  }
  for (const m of d.missions) {
    L.marker([m.lat, m.lon], { icon: L.divIcon({ className: "mission-pin", html: "🚁", iconSize: [24, 24] }) })
      .bindPopup(`<b>${esc(t("mission"))} #${m.id}: ${esc(m.title)}</b><br>${esc(t(m.status))} · ${esc(t("approved"))}: ${m.approved} · ${esc(t("flying"))}: ${m.flying}<br><a href="/drones#mission-${m.id}">→</a>`)
      .addTo(g);
  }
  return d;
}

async function loadConflict() {
  const d = await api("/api/conflict");
  const g = state.layers.conflict;
  g.clearLayers();
  if (state.region) {
    for (const a of d.alerts.filter((x) => x.active || x.intense)) {
      const o = state.region.oblasts.find((x) => x.key === a.oblast);
      if (!o) continue;
      L.geoJSON(o.geometry, {
        style: { color: a.intense ? "#c9362c" : "#7c3aed", weight: 1.5, fillColor: "#7c3aed", fillOpacity: a.active ? 0.12 : 0.04, dashArray: a.active ? null : "4 4" },
        interactive: false,
      }).addTo(g);
    }
  }
  if (d.front_line) {
    L.geoJSON(d.front_line, { style: { color: "#111827", weight: 3, opacity: 0.85 }, interactive: false }).addTo(g);
  }
  for (const f of d.front_hotspots) {
    L.circleMarker([f.lat, f.lon], { radius: 6, color: "#f97316", weight: 2.5, fillColor: "#111827", fillOpacity: 0.9 })
      .bindPopup(`<b>${esc(t("frontFire"))}</b><br>${esc(fmtTime(f.detected_at))} (${esc(fmtAgo(f.detected_at))})<br>${esc(t("power"))}: ${f.frp !== null ? esc(fmtNum(f.frp)) + " MW" : "—"}`)
      .addTo(g);
  }
  const shown = d.alerts.filter((a) => a.active || a.hours_24h > 0);
  $("#alertList").innerHTML = shown.length
    ? shown.map((a) => `<span class="alert-chip ${a.intense ? "intense" : a.active ? "on" : ""}">${esc(Common.lang === "uk" ? a.name : a.name_en)} · ${fmtNum(a.hours_24h)} ${esc(t("hours"))}</span>`).join("")
    : `<p class="muted">${esc(t("noAlertsNow"))}</p>`;
}

async function loadRegions() {
  const rows = await api("/api/risk/summary");
  $("#regionsTable").innerHTML =
    `<tr><th>${esc(t("thRegion"))}</th><th>${esc(t("thLevel"))}</th><th class="num">${esc(t("thFires"))}</th><th class="num">${esc(t("thNews"))}</th><th>${esc(t("thForecast"))}</th></tr>` +
    rows.map((r) => `<tr>
        <td>${esc(Common.lang === "uk" ? r.name : r.name_en)}</td>
        <td><span class="fire-badge c${r.max_level}">${ROMAN[r.max_level]}</span>${r.high_zones ? ` <span class="muted small">×${r.high_zones}</span>` : ""}</td>
        <td class="num">${r.hotspots}</td><td class="num">${r.news}</td>
        <td><span class="fire-badge c${r.max_forecast_class}">${ROMAN[r.max_forecast_class]}</span></td>
      </tr>`).join("");
}

async function loadAlerts() {
  const alerts = await api("/api/alerts?acknowledged=false&limit=30");
  const feed = $("#alertsFeed");
  feed.innerHTML = alerts.length
    ? alerts.map((a) => `<div class="feed-item"><span class="badge ${esc(a.severity)}">${esc(a.kind)}</span>
        ${esc(Common.lang === "uk" || !a.message_en ? a.message : a.message_en)}
        <div class="muted small">${esc(fmtAgo(a.measured_at))}</div></div>`).join("")
    : `<p class="muted">${esc(t("noAlerts"))}</p>`;
}

async function loadOverview(firesCount, newsCount, drones) {
  const o = await api("/api/overview");
  const high = (o.zones_by_level[4] || 0) + (o.zones_by_level[5] || 0);
  const active = drones.missions.filter((m) => m.status === "active" || m.status === "open").length;
  const item = (v, k, cls = "") => `<div class="stat ${cls}"><div class="v">${v}</div><div class="k">${esc(t(k))}</div></div>`;
  $("#overview").innerHTML = [
    item(o.zones, "ovZones"),
    item(high, "ovHigh", high ? "hot" : ""),
    item(o.hotspots_48h, "ovFires", o.hotspots_48h ? "hot" : ""),
    item(o.news_72h, "ovNews"),
    item(drones.volunteers.length, "ovDrones"),
    item(active, "ovMissions"),
    item(esc(fmtAgo(o.updated_at)), "ovUpdated"),
  ].join("");
}

async function refreshAll() {
  try {
    if (!state.region) await loadBorders();
    await loadCells();
    const [fires, news, drones] = await Promise.all([loadFires(), loadNews(), loadDrones()]);
    await Promise.all([loadRegions(), loadAlerts(), loadConflict(), loadOverview(fires, news, drones)]);
  } catch (err) {
    $("#overview").innerHTML = `<span class="muted">${esc(t("error"))}: ${esc(err.message)}</span>`;
  }
}

// ------------------------------------------------------------------ старт

renderNav("map");
$("#imageryDate").value = yesterdayIso();
$("#imageryDate").max = new Date().toISOString().slice(0, 10);
$("#imageryDate").addEventListener("change", rebuildControl);
$("#newsFilter").addEventListener("change", loadNews);
$("#refreshBtn").addEventListener("click", async () => {
  $("#refreshBtn").disabled = true;
  try { await api("/api/collect", { method: "POST" }); } catch {}
  await refreshAll();
  $("#refreshBtn").disabled = false;
});
Common.onLangChange.push(() => { rebuildControl(); refreshAll(); });
applyI18n();
rebuildControl();
refreshAll();
setInterval(refreshAll, 5 * 60 * 1000);
