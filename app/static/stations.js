"use strict";

// ------------------------------------------------------------------ переклади (EN за замовчуванням, UA)

const I18N = {
  en: {
    subtitle: "Monitoring extreme heat, wildfire danger, active fires and air quality in Ukraine",
    refresh: "Refresh data",
    stationsMap: "Stations & active fires",
    fireLayer: "Satellite fires:",
    stationName: "Station name",
    lat: "Latitude",
    lon: "Longitude",
    add: "Add",
    mapHint: "Click the map to fill in coordinates. Red dots = fire hotspots detected by NASA satellites (size = fire power).",
    delete: "Delete",
    selectStation: "Select a station",
    noData: "No data yet. Press “Refresh data”.",
    riskTitle: "Extreme heat & wildfire danger",
    riskHint: "Daily Nesterov fire-danger index (bars) and maximum temperature (line). Faded bars are the 7-day forecast.",
    presetRecent: "Last 30 days + 7-day forecast",
    presetSummer2025: "Summer 2025",
    presetSummer2024: "Summer 2024",
    presetCustom: "Custom period",
    analyze: "Analyze",
    classLegend: "fire danger class (Nesterov)",
    seriesTitle: "Measurement history",
    p24: "24 hours", p7: "7 days", p14: "14 days", p30: "30 days",
    alerts: "Alerts",
    showAck: "show acknowledged",
    noAlerts: "No alerts.",
    changesTitle: "Week-over-week changes",
    changesHint: "Mean of the last 7 days compared with the previous 7 days.",
    needMoreData: "At least 8 days of data are needed.",
    footer: "Data: Open-Meteo (ERA5 reanalysis, forecasts, CAMS air quality) · NASA FIRMS (VIIRS/MODIS active fires) · WHO 2021 air-quality guidelines.",
    // динамічні
    fireToday: "Fire danger today",
    maxClass: "Max fire class", daysClass4: "Days class IV–V", hotDays: "Hot days ≥30 °C", extremeDays: "Extreme ≥35 °C",
    heatwaves: "Heatwaves", longest: "Longest heatwave", tropical: "Tropical nights ≥20 °C", maxT: "Max temperature",
    maxApparent: "Max feels-like", forecastClass: "Forecast max class", days: "days",
    nesterov: "Nesterov index", tmax: "Max temperature, °C", fireClass: "Fire danger class", forecast: "forecast",
    trend: "Trend over", d: "d", slope: "Slope", perDay: "/day", mean: "Mean", prev: "previous period", change: "Change",
    rising: "rising", falling: "falling", stable: "stable", noTrend: "Not enough data to estimate a trend.",
    thTime: "Time", thStation: "Station", thType: "Type", thDescr: "Description",
    thParam: "Parameter", thWeek: "Week", thPrev: "Previous", thChange: "Change",
    kinds: { threshold: "Threshold", anomaly: "Anomaly", fire_danger: "Fire danger", heatwave: "Heatwave", fire_nearby: "Fire nearby" },
    collecting: "Collecting data…", collected: (n, a, e) => `New measurements: ${n}, alerts: ${a}${e ? `, errors: ${e}` : ""}`,
    added: (n) => `Station “${n}” added`, loadingHistory: (n) => `Station “${n}” added, loading history…`,
    confirmDelete: (n) => `Delete station “${n}” with all its data?`, error: "Error", loading: "Loading…",
    window: (h) => `${h} h mean`, limit: "limit", firePopup: "Fire hotspot", power: "Fire power", satellite: "Satellite",
    hotspots: (n) => `${n} hotspots`,
  },
  uk: {
    subtitle: "Моніторинг екстремальної спеки, пожежної небезпеки, пожеж і якості повітря в Україні",
    refresh: "Оновити дані",
    stationsMap: "Станції та активні пожежі",
    fireLayer: "Пожежі зі супутників:",
    stationName: "Назва станції",
    lat: "Широта",
    lon: "Довгота",
    add: "Додати",
    mapHint: "Клацніть на карті, щоб підставити координати. Червоні точки — осередки пожеж, виявлені супутниками NASA (розмір — потужність вогню).",
    delete: "Видалити",
    selectStation: "Оберіть станцію",
    noData: "Даних ще немає. Натисніть «Оновити дані».",
    riskTitle: "Екстремальна спека та пожежна небезпека",
    riskHint: "Добовий індекс пожежної небезпеки Нестерова (стовпці) і максимальна температура (лінія). Бліді стовпці — прогноз на 7 діб.",
    presetRecent: "Останні 30 діб + прогноз на 7 діб",
    presetSummer2025: "Літо 2025",
    presetSummer2024: "Літо 2024",
    presetCustom: "Власний період",
    analyze: "Аналізувати",
    classLegend: "клас пожежної небезпеки (Нестеров)",
    seriesTitle: "Історія вимірювань",
    p24: "24 години", p7: "7 діб", p14: "14 діб", p30: "30 діб",
    alerts: "Сповіщення",
    showAck: "показати підтверджені",
    noAlerts: "Сповіщень немає.",
    changesTitle: "Зміни за тиждень",
    changesHint: "Середнє за останні 7 діб порівняно з попередніми 7 добами.",
    needMoreData: "Потрібно щонайменше 8 діб даних.",
    footer: "Дані: Open-Meteo (реаналіз ERA5, прогнози, якість повітря CAMS) · NASA FIRMS (пожежі VIIRS/MODIS) · рекомендації ВООЗ 2021.",
    fireToday: "Пожежна небезпека сьогодні",
    maxClass: "Макс. клас небезпеки", daysClass4: "Днів IV–V класу", hotDays: "Жарких днів ≥30 °C", extremeDays: "Спека ≥35 °C",
    heatwaves: "Хвиль спеки", longest: "Найдовша хвиля", tropical: "Тропічних ночей ≥20 °C", maxT: "Макс. температура",
    maxApparent: "Макс. відчутна", forecastClass: "Прогноз: макс. клас", days: "дн.",
    nesterov: "Індекс Нестерова", tmax: "Макс. температура, °C", fireClass: "Клас пожежної небезпеки", forecast: "прогноз",
    trend: "Тренд за", d: "доб.", slope: "Нахил", perDay: "/добу", mean: "Середнє", prev: "попередній період", change: "Зміна",
    rising: "зростає", falling: "спадає", stable: "стабільний", noTrend: "Недостатньо даних для оцінки тренду.",
    thTime: "Час", thStation: "Станція", thType: "Тип", thDescr: "Опис",
    thParam: "Показник", thWeek: "Тиждень", thPrev: "Попередній", thChange: "Зміна",
    kinds: { threshold: "Поріг", anomaly: "Аномалія", fire_danger: "Пожежна небезпека", heatwave: "Хвиля спеки", fire_nearby: "Пожежа поруч" },
    collecting: "Збір даних…", collected: (n, a, e) => `Нових вимірювань: ${n}, сповіщень: ${a}${e ? `, помилок: ${e}` : ""}`,
    added: (n) => `Станцію «${n}» додано`, loadingHistory: (n) => `Станцію «${n}» додано, завантаження історії…`,
    confirmDelete: (n) => `Видалити станцію «${n}» разом з усіма даними?`, error: "Помилка", loading: "Завантаження…",
    window: (h) => `середнє ${h} год`, limit: "поріг", firePopup: "Осередок пожежі", power: "Потужність", satellite: "Супутник",
    hotspots: (n) => `${n} осередків`,
  },
};

const state = {
  lang: localStorage.getItem("lang") || "en",
  parameters: {},
  stations: [],
  markers: {},
  fireLayer: null,
  selectedStation: null,
  selectedParam: "temperature",
  chart: null,
  riskChart: null,
};

const t = (key) => I18N[state.lang][key] ?? I18N.en[key] ?? key;
const locale = () => (state.lang === "uk" ? "uk-UA" : "en-GB");
const ROMAN = ["", "I", "II", "III", "IV", "V"];
const CLASS_COLORS = ["", "#2e9d5b", "#9bbf3a", "#e0b100", "#e06c00", "#c9362c"];
const STATUS_COLORS = { good: "#2e9d5b", warning: "#d98e04", critical: "#c9362c", unknown: "#8c9a93" };
const STATUS_RANK = { unknown: 0, good: 1, warning: 2, critical: 3 };

const $ = (sel) => document.querySelector(sel);

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function fmtNum(v, digits = 1) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  const abs = Math.abs(v);
  const d = abs >= 100 ? 0 : abs < 1 ? 3 : digits;
  return v.toLocaleString(locale(), { maximumFractionDigits: d, minimumFractionDigits: 0 });
}

function fmtTime(iso) {
  return new Date(iso).toLocaleString(locale(), { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

function fmtDay(isoDate) {
  return new Date(isoDate + "T00:00:00").toLocaleDateString(locale(), { day: "2-digit", month: "short" });
}

function fmtPct(v) {
  if (v === null || v === undefined) return "—";
  return `${v > 0 ? "+" : ""}${v.toFixed(1)}%`;
}

const paramLabel = (p) => (state.lang === "uk" ? p.label : p.label_en);
const paramUnit = (p) => (state.lang === "uk" ? p.unit : p.unit_en);

async function api(path, options = {}) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
  if (res.status === 204) return null;
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new Error(body?.detail ? JSON.stringify(body.detail) : `HTTP ${res.status}`);
  return body;
}

function setStatus(text) {
  $("#status").textContent = text;
}

function applyI18n() {
  document.documentElement.lang = state.lang === "uk" ? "uk" : "en";
  document.querySelectorAll("[data-i18n]").forEach((el) => (el.textContent = t(el.dataset.i18n)));
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => (el.placeholder = t(el.dataset.i18nPlaceholder)));
  document.querySelectorAll("[data-lang]").forEach((b) => b.classList.toggle("active", b.dataset.lang === state.lang));
  if (!state.selectedStation) $("#stationTitle").textContent = t("selectStation");
  const params = Object.values(state.parameters);
  if (params.length) {
    $("#paramSelect").innerHTML = params.map((p) => `<option value="${esc(p.code)}">${esc(paramLabel(p))}</option>`).join("");
    $("#paramSelect").value = state.selectedParam;
  }
}

// ------------------------------------------------------------------ карта

const map = L.map("map").setView([48.8, 31.2], 5);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 18,
  attribution: "&copy; OpenStreetMap",
}).addTo(map);

map.on("click", (e) => {
  const form = $("#stationForm");
  form.latitude.value = e.latlng.lat.toFixed(4);
  form.longitude.value = e.latlng.lng.toFixed(4);
});

function worstStatus(summary) {
  return summary.reduce((worst, item) => (STATUS_RANK[item.status] > STATUS_RANK[worst] ? item.status : worst), "unknown");
}

async function loadFires() {
  if (state.fireLayer) state.fireLayer.remove();
  const hours = Number($("#firesPeriod").value);
  $("#firesCount").textContent = "";
  if (!hours) return;
  const fires = await api(`/api/fires?hours=${hours}`);
  state.fireLayer = L.layerGroup(
    fires.map((f) =>
      L.circleMarker([f.latitude, f.longitude], {
        radius: Math.min(3 + Math.sqrt(f.frp || 1) * 1.5, 14),
        color: "#7a1a12",
        weight: 1,
        fillColor: "#ff3b1f",
        fillOpacity: 0.75,
      }).bindPopup(
        `<b>${esc(t("firePopup"))}</b><br>${esc(fmtTime(f.detected_at))}<br>` +
          `${esc(t("power"))}: ${f.frp !== null ? esc(fmtNum(f.frp)) + " MW" : "—"}<br>` +
          `${esc(t("satellite"))}: ${esc(f.satellite)} · ${esc(f.confidence)}`
      )
    )
  ).addTo(map);
  $("#firesCount").textContent = t("hotspots")(fires.length);
}

async function loadStations() {
  state.stations = await api("/api/stations");
  Object.values(state.markers).forEach((m) => m.remove());
  state.markers = {};

  const summaries = await Promise.all(state.stations.map((s) => api(`/api/stations/${s.id}/summary`).catch(() => [])));
  state.stations.forEach((s, i) => {
    const marker = L.circleMarker([s.latitude, s.longitude], {
      radius: 9,
      color: "#fff",
      weight: 2,
      fillColor: STATUS_COLORS[worstStatus(summaries[i])],
      fillOpacity: 0.95,
    })
      .addTo(map)
      .bindTooltip(s.name);
    marker.on("click", () => selectStation(s.id));
    state.markers[s.id] = marker;
  });

  const keep = state.selectedStation && state.stations.find((s) => s.id === state.selectedStation.id);
  if (keep) await selectStation(keep.id);
  else if (state.stations.length) await selectStation(state.stations[0].id);
}

// ------------------------------------------------------------------ станція

async function selectStation(id) {
  const station = state.stations.find((s) => s.id === id);
  if (!station) return;
  state.selectedStation = station;
  $("#stationTitle").textContent = station.name;
  $("#deleteStationBtn").hidden = false;

  const summary = await api(`/api/stations/${id}/summary`);
  const tiles = $("#tiles");
  if (!summary.length) {
    tiles.innerHTML = `<p class="muted">${esc(t("noData"))}</p>`;
  } else {
    tiles.innerHTML = summary
      .map((item) => {
        const p = state.parameters[item.parameter];
        const meta =
          item.window_mean !== null && item.limit !== null
            ? `${t("window")(item.window_hours)}: ${fmtNum(item.window_mean)} · ${t("limit")} ${fmtNum(item.limit)}`
            : fmtTime(item.measured_at);
        return `<div class="tile status-${esc(item.status)} ${item.parameter === state.selectedParam ? "selected" : ""}"
                     data-param="${esc(item.parameter)}">
                  <div class="name">${esc(paramLabel(p))}</div>
                  <div class="value">${fmtNum(item.value)} <small>${esc(paramUnit(p))}</small></div>
                  <div class="meta">${esc(meta)}</div>
                </div>`;
      })
      .join("");
    tiles.querySelectorAll(".tile").forEach((el) =>
      el.addEventListener("click", () => {
        state.selectedParam = el.dataset.param;
        $("#paramSelect").value = state.selectedParam;
        tiles.querySelectorAll(".tile").forEach((x) => x.classList.toggle("selected", x === el));
        loadChart();
      })
    );
  }
  loadChart();
  loadRisk();
}

// ------------------------------------------------------------------ спека й пожежна небезпека

const iso = (d) => d.toISOString().slice(0, 10);

function applyPreset() {
  const preset = $("#riskPreset").value;
  const today = new Date();
  const ranges = {
    recent: [iso(new Date(today - 30 * 864e5)), iso(new Date(+today + 7 * 864e5))],
    summer2025: ["2025-06-01", "2025-08-31"],
    summer2024: ["2024-06-01", "2024-08-31"],
  };
  if (ranges[preset]) [$("#riskStart").value, $("#riskEnd").value] = ranges[preset];
}

function chip(key, value) {
  return `<div class="chip"><div class="k">${esc(t(key))}</div><div class="v">${value}</div></div>`;
}

async function loadRisk() {
  if (!state.selectedStation) return;
  const box = $("#riskSummary");
  box.innerHTML = `<span class="muted">${esc(t("loading"))}</span>`;
  const params = new URLSearchParams({ start: $("#riskStart").value, end: $("#riskEnd").value });
  let report;
  try {
    report = await api(`/api/stations/${state.selectedStation.id}/heat-fire?${params}`);
  } catch (err) {
    box.innerHTML = `<span class="muted">${esc(t("error"))}: ${esc(err.message)}</span>`;
    return;
  }
  const s = report.summary;
  const badge = (c) => `<span class="fire-badge c${c}">${ROMAN[c]}</span>`;
  const todayIso = iso(new Date());
  const todayRow = report.days.find((d) => d.day === todayIso);
  box.innerHTML = [
    todayRow ? chip("fireToday", badge(todayRow.fire_class)) : "",
    chip("maxClass", badge(s.max_fire_class)),
    chip("daysClass4", s.days_class_4_plus),
    chip("hotDays", s.hot_days),
    chip("extremeDays", s.extreme_days),
    chip("heatwaves", s.heatwaves),
    chip("longest", `${s.longest_heatwave} ${esc(t("days"))}`),
    chip("tropical", s.tropical_nights),
    chip("maxT", `${fmtNum(s.max_temperature)} °C`),
    chip("maxApparent", `${fmtNum(s.max_apparent)} °C`),
    s.forecast_max_fire_class ? chip("forecastClass", badge(s.forecast_max_fire_class)) : "",
  ].join("");

  const days = report.days;
  if (state.riskChart) state.riskChart.destroy();
  state.riskChart = new Chart($("#riskChart"), {
    data: {
      labels: days.map((d) => fmtDay(d.day)),
      datasets: [
        {
          type: "bar",
          label: t("nesterov"),
          data: days.map((d) => d.nesterov),
          backgroundColor: days.map((d) => CLASS_COLORS[d.fire_class] + (d.forecast ? "66" : "")),
          yAxisID: "y",
          order: 2,
        },
        {
          type: "line",
          label: t("tmax"),
          data: days.map((d) => d.t_max),
          borderColor: "#1d2b24",
          borderWidth: 1.5,
          pointRadius: 0,
          tension: 0.25,
          yAxisID: "y2",
          order: 1,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      scales: {
        x: { ticks: { maxTicksLimit: 14 } },
        y: { position: "left", title: { display: true, text: t("nesterov") }, beginAtZero: true },
        y2: { position: "right", title: { display: true, text: "°C" }, grid: { drawOnChartArea: false } },
      },
      plugins: {
        legend: { position: "bottom" },
        tooltip: {
          callbacks: {
            afterBody: (items) => {
              const d = days[items[0].dataIndex];
              return `${t("fireClass")}: ${ROMAN[d.fire_class]}${d.heatwave ? " · " + t("kinds").heatwave : ""}${d.forecast ? " · " + t("forecast") : ""}`;
            },
          },
        },
      },
    },
  });
}

// ------------------------------------------------------------------ графік вимірювань і тренд

async function loadChart() {
  if (!state.selectedStation) return;
  const id = state.selectedStation.id;
  const param = state.selectedParam;
  const hours = Number($("#periodSelect").value);
  const meta = state.parameters[param];

  const series = await api(`/api/stations/${id}/measurements?parameter=${param}&hours=${hours}`);
  const unit = paramUnit(meta);
  const datasets = [
    {
      label: `${paramLabel(meta)}${unit ? ", " + unit : ""}`,
      data: series.points.map((p) => p.v),
      borderColor: "#1f7a55",
      backgroundColor: "rgba(31,122,85,.12)",
      fill: true,
      tension: 0.25,
      pointRadius: 0,
      borderWidth: 2,
    },
  ];
  if (meta.limit !== null) {
    datasets.push({
      label: `${t("limit")}: ${state.lang === "uk" ? meta.limit_note : meta.limit_note_en}`,
      data: series.points.map(() => meta.limit),
      borderColor: "#c9362c",
      borderDash: [6, 4],
      pointRadius: 0,
      borderWidth: 1.5,
      fill: false,
    });
  }

  if (state.chart) state.chart.destroy();
  state.chart = new Chart($("#chart"), {
    type: "line",
    data: { labels: series.points.map((p) => fmtTime(p.t)), datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      scales: { x: { ticks: { maxTicksLimit: 10 } } },
      plugins: { legend: { position: "bottom" } },
    },
  });

  loadTrend(id, param, Math.max(1, Math.round(hours / 24)));
}

async function loadTrend(id, param, days) {
  const box = $("#trend");
  const meta = state.parameters[param];
  try {
    const tr = await api(`/api/stations/${id}/trend?parameter=${param}&days=${days}`);
    const cls = meta.limit !== null ? (tr.direction === "rising" ? "up" : tr.direction === "falling" ? "down" : "") : "";
    box.innerHTML = `
      <span>${esc(t("trend"))} ${tr.days} ${esc(t("d"))}: <b class="${cls}">${esc(t(tr.direction))}</b></span>
      <span>${esc(t("slope"))}: <b>${fmtNum(tr.slope_per_day, 2)} ${esc(paramUnit(meta))}${esc(t("perDay"))}</b></span>
      <span>R²: <b>${tr.r2.toFixed(2)}</b></span>
      <span>${esc(t("mean"))}: <b>${fmtNum(tr.recent_mean)}</b> (${esc(t("prev"))} ${fmtNum(tr.previous_mean)})</span>
      <span>${esc(t("change"))}: <b>${fmtPct(tr.change_pct)}</b></span>`;
  } catch {
    box.innerHTML = `<span class="muted">${esc(t("noTrend"))}</span>`;
  }
}

// ------------------------------------------------------------------ сповіщення

async function loadAlerts() {
  const params = new URLSearchParams({ limit: "200" });
  if (!$("#showAck").checked) params.set("acknowledged", "false");
  const alerts = await api(`/api/alerts?${params}`);
  const names = Object.fromEntries(state.stations.map((s) => [s.id, s.name]));
  const table = $("#alertsTable");
  if (!alerts.length) {
    table.innerHTML = `<tr><td class="muted">${esc(t("noAlerts"))}</td></tr>`;
    return;
  }
  const kinds = t("kinds");
  table.innerHTML =
    `<tr><th>${esc(t("thTime"))}</th><th>${esc(t("thStation"))}</th><th>${esc(t("thType"))}</th><th>${esc(t("thDescr"))}</th><th></th></tr>` +
    alerts
      .map(
        (a) => `<tr>
          <td class="num">${fmtTime(a.measured_at)}</td>
          <td>${esc(names[a.station_id] ?? a.station_id)}</td>
          <td><span class="badge ${esc(a.severity)}">${esc(kinds[a.kind] ?? a.kind)}</span></td>
          <td>${esc(state.lang === "uk" || !a.message_en ? a.message : a.message_en)}</td>
          <td>${a.acknowledged ? "✓" : `<button class="ghost" data-ack="${a.id}">OK</button>`}</td>
        </tr>`
      )
      .join("");
  table.querySelectorAll("[data-ack]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      await api(`/api/alerts/${btn.dataset.ack}/ack`, { method: "POST" });
      loadAlerts();
    })
  );
}

// ------------------------------------------------------------------ зміни за тиждень

async function loadChanges() {
  const rows = await api("/api/changes?days=7");
  const table = $("#changesTable");
  const tracked = rows.filter((r) => state.parameters[r.parameter]?.limit !== null && r.change_pct !== null);
  if (!tracked.length) {
    table.innerHTML = `<tr><td class="muted">${esc(t("needMoreData"))}</td></tr>`;
    return;
  }
  tracked.sort((a, b) => Math.abs(b.change_pct) - Math.abs(a.change_pct));
  table.innerHTML =
    `<tr><th>${esc(t("thStation"))}</th><th>${esc(t("thParam"))}</th><th class="num">${esc(t("thWeek"))}</th>` +
    `<th class="num">${esc(t("thPrev"))}</th><th class="num">${esc(t("thChange"))}</th></tr>` +
    tracked
      .map((r) => {
        const meta = state.parameters[r.parameter];
        const cls = r.change_pct > 10 ? "up" : r.change_pct < -10 ? "down" : "";
        return `<tr>
          <td>${esc(r.station_name)}</td>
          <td>${esc(paramLabel(meta))}</td>
          <td class="num">${fmtNum(r.recent_mean)}</td>
          <td class="num">${fmtNum(r.previous_mean)}</td>
          <td class="num ${cls}">${fmtPct(r.change_pct)}</td>
        </tr>`;
      })
      .join("");
}

// ------------------------------------------------------------------ дії

$("#paramSelect").addEventListener("change", (e) => {
  state.selectedParam = e.target.value;
  document.querySelectorAll(".tile").forEach((x) => x.classList.toggle("selected", x.dataset.param === state.selectedParam));
  loadChart();
});
$("#periodSelect").addEventListener("change", loadChart);
$("#showAck").addEventListener("change", loadAlerts);
$("#firesPeriod").addEventListener("change", loadFires);
$("#riskPreset").addEventListener("change", () => {
  applyPreset();
  if ($("#riskPreset").value !== "custom") loadRisk();
});
["#riskStart", "#riskEnd"].forEach((sel) => $(sel).addEventListener("change", () => ($("#riskPreset").value = "custom")));
$("#riskBtn").addEventListener("click", loadRisk);

document.querySelectorAll("[data-lang]").forEach((btn) =>
  btn.addEventListener("click", () => {
    state.lang = btn.dataset.lang;
    localStorage.setItem("lang", state.lang);
    applyI18n();
    refreshAll();
  })
);

$("#collectBtn").addEventListener("click", async () => {
  const btn = $("#collectBtn");
  btn.disabled = true;
  setStatus(t("collecting"));
  try {
    const results = await api("/api/collect", { method: "POST" });
    const inserted = results.reduce((s, r) => s + r.inserted, 0);
    const alerts = results.reduce((s, r) => s + r.alerts, 0);
    const errors = results.filter((r) => r.error).length;
    setStatus(t("collected")(inserted, alerts, errors));
    await refreshAll();
  } catch (err) {
    setStatus(`${t("error")}: ${err.message}`);
  } finally {
    btn.disabled = false;
  }
});

$("#stationForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  try {
    const station = await api("/api/stations", {
      method: "POST",
      body: JSON.stringify({
        name: form.name.value,
        latitude: Number(form.latitude.value),
        longitude: Number(form.longitude.value),
      }),
    });
    form.reset();
    setStatus(t("loadingHistory")(station.name));
    await api(`/api/collect?station_id=${station.id}`, { method: "POST" });
    state.selectedStation = station;
    await refreshAll();
    setStatus(t("added")(station.name));
  } catch (err) {
    setStatus(`${t("error")}: ${err.message}`);
  }
});

$("#deleteStationBtn").addEventListener("click", async () => {
  const s = state.selectedStation;
  if (!s || !confirm(t("confirmDelete")(s.name))) return;
  await api(`/api/stations/${s.id}`, { method: "DELETE" });
  state.selectedStation = null;
  $("#deleteStationBtn").hidden = true;
  $("#stationTitle").textContent = t("selectStation");
  $("#tiles").innerHTML = "";
  await refreshAll();
});

async function refreshAll() {
  await loadStations();
  await Promise.all([loadAlerts(), loadChanges(), loadFires()]);
}

async function init() {
  const params = await api("/api/parameters");
  state.parameters = Object.fromEntries(params.map((p) => [p.code, p]));
  applyI18n();
  applyPreset();
  await refreshAll();
  setInterval(refreshAll, 10 * 60 * 1000);
}

init().catch((err) => setStatus(`${t("error")}: ${err.message}`));
