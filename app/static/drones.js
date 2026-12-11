"use strict";

addI18n({
  en: {
    title: "Drone volunteers: help monitor and fight wildfires near you",
    intro: "If you own a drone and want to help, register here. The system shows you satellite fire hotspots, high-risk zones and fire reports in your area. Offer help with one click; once a coordinator confirms, everyone in the mission sees each drone's status, battery, position and the wind on site in real time.",
    safety: "<b>⚠ Safety and law first.</b> Under martial law, civilian drone flights in Ukraine are restricted. Fly <b>only</b> after the mission coordinator confirms your flight, in coordination with the State Emergency Service (call <b>101</b>), and only if you are legally allowed to fly. Never fly over an active fire without confirmation, keep away from firefighting aircraft, and never put yourself in danger.",
    regTitle: "Register your drone",
    fName: "Name or call sign (visible to mission members)", fContact: "Phone or Telegram (visible only to coordinators)", fModel: "Drone model",
    fCaps: "What can your drone do?", cap_video: "video monitoring", cap_thermal: "thermal camera", cap_extinguish: "firefighting (water/extinguishing agent)", cap_delivery: "cargo delivery", cap_lighting: "night lighting",
    fFlight: "Flight time, min", fWind: "Max wind, m/s", fRadius: "Help radius, km", fLat: "Latitude", fLon: "Longitude",
    useGps: "📍 Use my location", fPermit: "I have the registration/permission required to fly",
    fConsent: "I agree to the safety rules above and to my data being stored for coordinating help",
    register: "Register", privacy: "Your exact location and contacts are never shown publicly: others see only your call sign and an approximate location (≈5 km).",
    regMapHint: "Click the map to set your base location. The circle shows your help radius.",
    tokenTitle: "✅ Registered! Save your access key", tokenText: "This key is your login. It is saved in this browser; copy it to use on another device. It will not be shown again.",
    profileTitle: "My drone", available: "available to help", useOtherToken: "Use another key", deleteMe: "Delete my data",
    loginTitle: "Already registered?", tokenPh: "Access key", login: "Log in",
    eventsTitle: "What is happening within my radius",
    noEvents: "Nothing in your radius right now. We'll show fires, high-risk zones and fire news here.",
    ev_hotspot: "Satellite fire hotspot", ev_zone: "High wildfire risk zone", ev_news: "Fire reported in the media", ev_mission: "Drone mission",
    hotspots: "hotspots", power: "power", level: "level", km: "km", offer: "I can help", offered: "Offer sent", joinMission: "Open mission",
    kind_monitoring: "monitoring", kind_extinguish: "firefighting",
    myMissions: "My missions", noMissions: "You have not joined any missions yet.",
    participants: "Drones in the mission", myStatus: "My drone status", battery: "Battery, %", altitude: "Altitude, m", sendGps: "send my GPS position",
    notePh: "Observation: fire front, direction, smoke, people…", sendNote: "Send note", withdraw: "Withdraw",
    timeline: "Mission log", waitApproval: "⏳ Waiting for coordinator approval — do not fly yet.", approvedHint: "✅ Flight approved by the coordinator. Report every change of state.",
    st_en_route: "en route", st_in_flight: "in flight", st_on_site: "on site", st_returning: "returning", st_landed: "landed", st_finished: "finished", st_aborted: "aborted", st_note: "note",
    as_offered: "offered", as_approved: "approved", as_declined: "declined", as_withdrawn: "withdrawn",
    ms_open: "open", ms_active: "active", ms_completed: "completed", ms_cancelled: "cancelled",
    thName: "Call sign", thDrone: "Drone", thStatus: "Approval", thState: "State", thBattery: "Battery", thUpdated: "Updated", thDist: "Distance", thContact: "Contact",
    wind: "Wind", gusts: "Gusts", temp: "Temp.", humidity: "Humidity", safety_ok: "flight conditions OK", safety_caution: "caution: strong wind / rain", safety_no_fly: "NO FLY: wind above limit",
    coordTitle: "Coordinator panel", coordHint: "(for State Emergency Service / community coordinators)", adminKeyPh: "Coordinator key",
    coordMissions: "Missions", coordNew: "New mission", missionTitlePh: "Title", create: "Create", coordVolunteers: "All volunteers",
    approve: "Approve flight", decline: "Decline", setStatus: "Set status", saveNote: "Save instructions", instructionsPh: "Instructions for pilots",
    deleteConfirm: "Delete your registration and all your data?", coordinatorTag: "coordinator",
  },
  uk: {
    title: "Дрони-волонтери: допомога в моніторингу та гасінні пожеж поруч із вами",
    intro: "Якщо у вас є дрон і ви хочете допомогти — зареєструйтеся. Система покаже супутникові осередки пожеж, зони високого ризику та повідомлення про пожежі поблизу. Запропонуйте допомогу одним натисканням; після підтвердження координатором усі учасники місії в реальному часі бачать стан кожного дрона, заряд, позицію та вітер на місці.",
    safety: "<b>⚠ Безпека й закон — понад усе.</b> В умовах воєнного стану польоти цивільних дронів в Україні обмежені. Літайте <b>лише</b> після підтвердження координатора місії, у взаємодії з ДСНС (телефон <b>101</b>) і за наявності законного права на політ. Не літайте над активною пожежею без підтвердження, тримайтеся подалі від пожежної авіації й не наражайте себе на небезпеку.",
    regTitle: "Зареєструвати дрон",
    fName: "Ім'я або позивний (бачать учасники місії)", fContact: "Телефон або Telegram (бачать лише координатори)", fModel: "Модель дрона",
    fCaps: "Що вміє ваш дрон?", cap_video: "відеомоніторинг", cap_thermal: "тепловізор", cap_extinguish: "гасіння (вода/вогнегасна речовина)", cap_delivery: "доставка вантажу", cap_lighting: "нічне освітлення",
    fFlight: "Час польоту, хв", fWind: "Макс. вітер, м/с", fRadius: "Радіус допомоги, км", fLat: "Широта", fLon: "Довгота",
    useGps: "📍 Моє місцезнаходження", fPermit: "Маю реєстрацію/дозвіл, потрібні для польотів",
    fConsent: "Погоджуюся з правилами безпеки та зберіганням моїх даних для координації допомоги",
    register: "Зареєструватися", privacy: "Точне місце й контакти ніколи не показуються публічно: інші бачать лише позивний і приблизне місце (≈5 км).",
    regMapHint: "Клацніть на карті, щоб задати базове місце. Коло — ваш радіус допомоги.",
    tokenTitle: "✅ Зареєстровано! Збережіть ключ доступу", tokenText: "Цей ключ — ваш вхід. Він збережений у цьому браузері; скопіюйте його для іншого пристрою. Більше він не показуватиметься.",
    profileTitle: "Мій дрон", available: "готовий допомагати", useOtherToken: "Інший ключ", deleteMe: "Видалити мої дані",
    loginTitle: "Вже зареєстровані?", tokenPh: "Ключ доступу", login: "Увійти",
    eventsTitle: "Що відбувається в моєму радіусі",
    noEvents: "Зараз у вашому радіусі нічого немає. Тут з'являтимуться пожежі, зони високого ризику та новини.",
    ev_hotspot: "Осередок пожежі (супутник)", ev_zone: "Зона високого ризику пожеж", ev_news: "Пожежа за повідомленням ЗМІ", ev_mission: "Місія дронів",
    hotspots: "осередків", power: "потужність", level: "рівень", km: "км", offer: "Можу допомогти", offered: "Пропозицію надіслано", joinMission: "Відкрити місію",
    kind_monitoring: "моніторинг", kind_extinguish: "гасіння",
    myMissions: "Мої місії", noMissions: "Ви ще не долучилися до жодної місії.",
    participants: "Дрони в місії", myStatus: "Стан мого дрона", battery: "Заряд, %", altitude: "Висота, м", sendGps: "надсилати мою GPS-позицію",
    notePh: "Спостереження: фронт вогню, напрямок, дим, люди…", sendNote: "Надіслати", withdraw: "Вийти з місії",
    timeline: "Журнал місії", waitApproval: "⏳ Очікуємо підтвердження координатора — поки не злітайте.", approvedHint: "✅ Виліт підтверджено координатором. Повідомляйте про кожну зміну стану.",
    st_en_route: "в дорозі", st_in_flight: "у польоті", st_on_site: "на місці", st_returning: "повертаюсь", st_landed: "приземлився", st_finished: "завершено", st_aborted: "перервано", st_note: "нотатка",
    as_offered: "запропоновано", as_approved: "підтверджено", as_declined: "відхилено", as_withdrawn: "вийшов",
    ms_open: "відкрита", ms_active: "активна", ms_completed: "завершена", ms_cancelled: "скасована",
    thName: "Позивний", thDrone: "Дрон", thStatus: "Допуск", thState: "Стан", thBattery: "Заряд", thUpdated: "Оновлено", thDist: "Відстань", thContact: "Контакт",
    wind: "Вітер", gusts: "Пориви", temp: "Темп.", humidity: "Вологість", safety_ok: "умови для польоту нормальні", safety_caution: "обережно: сильний вітер / опади", safety_no_fly: "ПОЛІТ ЗАБОРОНЕНО: вітер понад ліміт",
    coordTitle: "Панель координатора", coordHint: "(для ДСНС / координаторів громади)", adminKeyPh: "Ключ координатора",
    coordMissions: "Місії", coordNew: "Нова місія", missionTitlePh: "Назва", create: "Створити", coordVolunteers: "Усі волонтери",
    approve: "Дозволити виліт", decline: "Відхилити", setStatus: "Статус", saveNote: "Зберегти вказівки", instructionsPh: "Вказівки для пілотів",
    deleteConfirm: "Видалити вашу реєстрацію та всі дані?", coordinatorTag: "координатор",
  },
});

const TOKEN_KEY = "volunteerToken";
const ADMIN_KEY = "coordinatorKey";
const S = {
  token: localStorage.getItem(TOKEN_KEY),
  adminKey: sessionStorage.getItem(ADMIN_KEY),
  me: null,
  missionId: null,
  boardTimer: null,
};
const params = new URLSearchParams(location.search);

const authHeaders = () => ({ "X-Volunteer-Token": S.token });
const adminHeaders = () => ({ "X-Admin-Key": S.adminKey });

function osm(mapObj) {
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 18, attribution: "&copy; OpenStreetMap" }).addTo(mapObj);
  return mapObj;
}

// ------------------------------------------------------------------ реєстрація

let regMap, regMarker, regCircle;
function setupRegisterMap() {
  if (regMap) return;
  regMap = osm(L.map("regMap").setView([48.6, 31.5], 6));
  regMap.on("click", (e) => setRegPoint(e.latlng.lat, e.latlng.lng));
  const lat = Number(params.get("lat")), lon = Number(params.get("lon"));
  if (lat && lon) setRegPoint(lat, lon, 9);
}

function setRegPoint(lat, lon, zoom) {
  const f = $("#regForm");
  f.latitude.value = lat.toFixed(4);
  f.longitude.value = lon.toFixed(4);
  const r = Number(f.radius_km.value || 25) * 1000;
  if (regMarker) regMarker.setLatLng([lat, lon]); else regMarker = L.marker([lat, lon]).addTo(regMap);
  if (regCircle) regCircle.setLatLng([lat, lon]).setRadius(r); else regCircle = L.circle([lat, lon], { radius: r, color: "#2563eb", weight: 1 }).addTo(regMap);
  if (zoom) regMap.setView([lat, lon], zoom);
}

function formPayload(f) {
  return {
    name: f.name.value, contact: f.contact.value, drone_model: f.drone_model.value,
    capabilities: [...f.querySelectorAll("input[name=cap]:checked")].map((c) => c.value),
    flight_time_min: Number(f.flight_time_min.value), max_wind_ms: Number(f.max_wind_ms.value),
    latitude: Number(f.latitude.value), longitude: Number(f.longitude.value), radius_km: Number(f.radius_km.value),
    available: true, has_permit: f.has_permit.checked, consent: f.consent.checked,
  };
}

$("#regForm").radius_km.addEventListener("input", () => {
  const f = $("#regForm");
  if (regCircle) regCircle.setRadius(Number(f.radius_km.value || 1) * 1000);
});

$("#geoBtn").addEventListener("click", () => {
  navigator.geolocation?.getCurrentPosition((p) => setRegPoint(p.coords.latitude, p.coords.longitude, 10));
});

$("#regForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const res = await api("/api/volunteers", { method: "POST", body: JSON.stringify(formPayload(e.target)) });
    S.token = res.token;
    localStorage.setItem(TOKEN_KEY, res.token);
    $("#tokenValue").textContent = res.token;
    $("#tokenCard").hidden = false;
    await loadMe();
  } catch (err) {
    alert(`${t("error")}: ${err.message}`);
  }
});

$("#loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  S.token = e.target.token.value.trim();
  localStorage.setItem(TOKEN_KEY, S.token);
  await loadMe();
});

$("#loginOtherBtn").addEventListener("click", () => {
  localStorage.removeItem(TOKEN_KEY);
  S.token = null;
  S.me = null;
  showLoggedOut();
});

$("#deleteMeBtn").addEventListener("click", async () => {
  if (!confirm(t("deleteConfirm"))) return;
  await api("/api/volunteers/me", { method: "DELETE", headers: authHeaders() });
  localStorage.removeItem(TOKEN_KEY);
  S.token = null;
  S.me = null;
  showLoggedOut();
});

$("#availableToggle").addEventListener("change", async (e) => {
  const me = S.me;
  const payload = { name: me.name, contact: me.contact, drone_model: me.drone_model, capabilities: me.capabilities,
    flight_time_min: me.flight_time_min, max_wind_ms: me.max_wind_ms, latitude: me.latitude, longitude: me.longitude,
    radius_km: me.radius_km, available: e.target.checked, has_permit: me.has_permit, consent: true };
  S.me = await api("/api/volunteers/me", { method: "PUT", headers: authHeaders(), body: JSON.stringify(payload) });
});

function showLoggedOut() {
  ["profileCard", "eventsCard", "myMissionsCard"].forEach((id) => ($(`#${id}`).hidden = true));
  $("#registerCard").hidden = false;
  $("#loginCard").hidden = false;
  setupRegisterMap();
  setTimeout(() => regMap.invalidateSize(), 50);
}

// ------------------------------------------------------------------ кабінет

async function loadMe() {
  if (!S.token) return showLoggedOut();
  try {
    S.me = await api("/api/volunteers/me", { headers: authHeaders() });
  } catch {
    localStorage.removeItem(TOKEN_KEY);
    S.token = null;
    return showLoggedOut();
  }
  $("#registerCard").hidden = true;
  $("#loginCard").hidden = true;
  ["profileCard", "eventsCard", "myMissionsCard"].forEach((id) => ($(`#${id}`).hidden = false));
  const m = S.me;
  $("#availableToggle").checked = m.available;
  $("#profileInfo").innerHTML = `<b>${esc(m.name)}</b> · ${esc(m.drone_model)}<br>
    ${m.capabilities.map((c) => esc(t("cap_" + c))).join(", ")}<br>
    ${esc(t("fFlight"))}: ${m.flight_time_min} · ${esc(t("fWind"))}: ${m.max_wind_ms} · ${esc(t("fRadius"))}: ${m.radius_km}`;
  // Телефон уже підписаний на сповіщення → прив'язати до профілю, щоб приходили місії поруч
  if (typeof Pwa !== "undefined") Pwa.resync();
  await loadEvents();
}

let evMap, evLayer;
async function loadEvents() {
  if (!evMap) {
    evMap = osm(L.map("eventsMap"));
    evLayer = L.layerGroup().addTo(evMap);
  }
  const me = S.me;
  evLayer.clearLayers();
  const radiusCircle = L.circle([me.latitude, me.longitude], { radius: me.radius_km * 1000, color: "#2563eb", weight: 1, fillOpacity: 0.05 }).addTo(evLayer);
  L.marker([me.latitude, me.longitude]).bindTooltip(me.name).addTo(evLayer);
  evMap.fitBounds(radiusCircle.getBounds());
  setTimeout(() => evMap.invalidateSize(), 50);

  const data = await api("/api/volunteers/me/events", { headers: authHeaders() });
  const icons = { hotspot: "🔥", zone: "⚠️", news: "📰", mission: "🚁" };
  for (const e of data.events) {
    L.marker([e.lat, e.lon], { icon: L.divIcon({ className: "news-pin", html: icons[e.source], iconSize: [22, 22] }) })
      .bindTooltip(t("ev_" + e.source)).addTo(evLayer);
  }
  $("#eventsList").innerHTML = data.events.length
    ? data.events.map((e, i) => {
        const details = {
          hotspot: `${e.count} ${t("hotspots")} · ${t("power")} ${fmtNum(e.frp)} MW · ${fmtAgo(e.last_seen)}`,
          zone: `${t("level")} ${ROMAN[e.level]} · ${t("levels")[e.level]}`,
          news: `${esc(e.title || "")} · ${fmtAgo(e.last_seen)}${e.approximate ? " (≈)" : ""}`,
          mission: `${esc(e.title || "")} · ${t("ms_" + e.status)} · ${t("kind_" + e.kind)}`,
        }[e.source];
        const action = e.mission_id
          ? `<button class="ghost" data-open="${e.mission_id}">${esc(t("joinMission"))}</button>
             <button data-offer="${i}">${esc(t("offer"))}</button>`
          : `<select data-kind="${i}"><option value="monitoring">${esc(t("kind_monitoring"))}</option><option value="extinguish">${esc(t("kind_extinguish"))}</option></select>
             <button data-offer="${i}">${esc(t("offer"))}</button>`;
        return `<div class="feed-item"><b>${icons[e.source]} ${esc(t("ev_" + e.source))}</b> · ${e.distance_km} ${esc(t("km"))}
          <div class="small">${details}</div><div class="row-actions">${action}</div></div>`;
      }).join("")
    : `<p class="muted">${esc(t("noEvents"))}</p>`;

  $("#eventsList").querySelectorAll("[data-offer]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      const e = data.events[Number(btn.dataset.offer)];
      const kindSel = $(`#eventsList [data-kind="${btn.dataset.offer}"]`);
      const body = e.mission_id
        ? { source: "mission", ref: `mission:${e.mission_id}`, lat: e.lat, lon: e.lon }
        : { source: e.source, ref: e.ref, lat: e.lat, lon: e.lon, title: e.title ? e.title.slice(0, 200) : "", kind: kindSel ? kindSel.value : "monitoring" };
      try {
        const res = await api("/api/volunteers/me/offer", { method: "POST", headers: authHeaders(), body: JSON.stringify(body) });
        btn.textContent = t("offered");
        btn.disabled = true;
        await loadMyMissions(data.missions);
        openMission(res.mission_id);
      } catch (err) {
        alert(`${t("error")}: ${err.message}`);
      }
    })
  );
  $("#eventsList").querySelectorAll("[data-open]").forEach((b) => b.addEventListener("click", () => openMission(Number(b.dataset.open))));
  await loadMyMissions();
}

async function loadMyMissions() {
  const data = await api("/api/volunteers/me/events", { headers: authHeaders() });
  $("#myMissions").innerHTML = data.missions.length
    ? data.missions.map((m) => `<div class="feed-item">🚁 <a href="#mission-${m.mission_id}" data-open="${m.mission_id}">#${m.mission_id} ${esc(m.title)}</a>
        <div class="small muted">${esc(t("ms_" + m.status))} · ${esc(t("kind_" + m.kind))} · ${esc(t("as_" + m.assignment_status))} · ${m.distance_km} ${esc(t("km"))}</div></div>`).join("")
    : `<p class="muted">${esc(t("noMissions"))}</p>`;
  $("#myMissions").querySelectorAll("[data-open]").forEach((a) => a.addEventListener("click", (ev) => { ev.preventDefault(); openMission(Number(a.dataset.open)); }));
}

// ------------------------------------------------------------------ дошка місії (моніторинг роботи дронів)

let boardMap, boardLayer;
function openMission(id) {
  S.missionId = id;
  history.replaceState(null, "", `#mission-${id}`);
  $("#boardCard").hidden = false;
  loadBoard().then(() => $("#boardCard").scrollIntoView({ behavior: "smooth" }));
  clearInterval(S.boardTimer);
  S.boardTimer = setInterval(loadBoard, 30000);
}

function compass(deg) {
  if (deg === null || deg === undefined) return "";
  const dirs = Common.lang === "uk" ? ["Пн", "ПнСх", "Сх", "ПдСх", "Пд", "ПдЗх", "Зх", "ПнЗх"] : ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
  return dirs[Math.round(deg / 45) % 8];
}

async function loadBoard() {
  if (!S.missionId) return;
  const b = await api(`/api/missions/${S.missionId}`);
  const m = b.mission;
  $("#boardTitle").textContent = `🚁 #${m.id} ${m.title}`;
  $("#boardStatus").innerHTML = `<span class="badge ${m.status === "active" ? "critical" : "warning"}">${esc(t("ms_" + m.status))}</span> <span class="muted small">${esc(t("kind_" + m.kind))}</span>`;
  $("#boardNote").hidden = !m.note;
  $("#boardNote").textContent = m.note ? `📋 ${m.note}` : "";

  const w = b.weather || {};
  const safety = b.safety?.level;
  $("#boardWeather").innerHTML = b.weather
    ? [
        `<div class="chip"><div class="k">${esc(t("wind"))}</div><div class="v">${fmtNum(w.wind_speed_10m)} m/s ${esc(compass(w.wind_direction_10m))} <span class="arrow" style="transform: rotate(${(w.wind_direction_10m || 0) + 180}deg)">↑</span></div></div>`,
        `<div class="chip"><div class="k">${esc(t("gusts"))}</div><div class="v">${fmtNum(w.wind_gusts_10m)} m/s</div></div>`,
        `<div class="chip"><div class="k">${esc(t("temp"))}</div><div class="v">${fmtNum(w.temperature_2m)} °C</div></div>`,
        `<div class="chip"><div class="k">${esc(t("humidity"))}</div><div class="v">${fmtNum(w.relative_humidity_2m)}%</div></div>`,
        safety ? `<div class="chip safety-${safety}"><div class="v">${esc(t("safety_" + safety))}</div></div>` : "",
      ].join("")
    : "";

  if (!boardMap) {
    boardMap = osm(L.map("boardMap"));
    boardLayer = L.layerGroup().addTo(boardMap);
  }
  boardLayer.clearLayers();
  const pts = [[m.lat, m.lon]];
  L.marker([m.lat, m.lon], { icon: L.divIcon({ className: "mission-pin", html: "🎯", iconSize: [24, 24] }) }).addTo(boardLayer);
  L.circle([m.lat, m.lon], { radius: 10000, color: "#c9362c", weight: 1, fill: false, dashArray: "4 4" }).addTo(boardLayer);
  for (const h of b.hotspots_10km) {
    L.circleMarker([h.lat, h.lon], { radius: 6, color: "#7a1a12", fillColor: "#ff3b1f", fillOpacity: 0.85, weight: 1 }).bindTooltip(fmtTime(h.detected_at)).addTo(boardLayer);
  }
  for (const p of b.participants) {
    if (p.lat !== null && p.lon !== null) {
      pts.push([p.lat, p.lon]);
      L.marker([p.lat, p.lon], { icon: L.divIcon({ className: "drone-pin", html: "🛸", iconSize: [22, 22] }) })
        .bindTooltip(`${p.name}: ${t("st_" + p.state)}${p.battery_pct !== null ? ` · 🔋${p.battery_pct}%` : ""}`, { permanent: true, direction: "right", className: "drone-label" })
        .addTo(boardLayer);
    }
  }
  boardMap.fitBounds(L.latLngBounds(pts).pad(0.5), { maxZoom: 12 });
  setTimeout(() => boardMap.invalidateSize(), 50);

  $("#participants").innerHTML =
    `<tr><th>${esc(t("thName"))}</th><th>${esc(t("thDrone"))}</th><th>${esc(t("thStatus"))}</th><th>${esc(t("thState"))}</th><th class="num">${esc(t("thBattery"))}</th><th>${esc(t("thUpdated"))}</th></tr>` +
    b.participants.map((p) => `<tr>
      <td>${esc(p.name)}${p.safety && p.safety.level !== "ok" ? ` <span title="${esc(t("safety_" + p.safety.level))}">⚠</span>` : ""}</td>
      <td>${esc(p.drone_model)}<div class="muted small">${p.capabilities.map((c) => esc(t("cap_" + c))).join(", ")}</div></td>
      <td><span class="badge ${p.status === "approved" ? "ok" : "warning"}">${esc(t("as_" + p.status))}</span></td>
      <td>${p.state ? esc(t("st_" + p.state)) : "—"}</td>
      <td class="num">${p.battery_pct !== null ? p.battery_pct + "%" : "—"}</td>
      <td class="small">${esc(fmtAgo(p.updated_at))}</td></tr>`).join("");

  $("#timeline").innerHTML = b.timeline.map((u) => `<div class="feed-item small">
      <b>${esc(u.volunteer === "—" ? t("coordinatorTag") : u.volunteer)}</b> · ${esc(t("st_" + u.state))}
      ${u.battery_pct !== null ? ` · 🔋${u.battery_pct}%` : ""}${u.altitude_m !== null ? ` · ${u.altitude_m} m` : ""}
      ${u.note ? `<div>${esc(u.note)}</div>` : ""}<span class="muted">${esc(fmtTime(u.created_at))}</span></div>`).join("") || "<p class='muted small'>—</p>";

  const mine = S.me && b.participants.find((p) => p.volunteer_id === S.me.id);
  $("#myControls").hidden = !mine || !["open", "active"].includes(m.status);
  if (mine) {
    $("#approvalHint").textContent = mine.status === "approved" ? t("approvedHint") : t("waitApproval");
    $("#stateButtons").innerHTML = ["en_route", "in_flight", "on_site", "returning", "landed", "finished", "aborted"]
      .map((s) => `<button class="${mine.state === s ? "" : "ghost"}" data-state="${s}" ${mine.status !== "approved" ? "disabled" : ""}>${esc(t("st_" + s))}</button>`).join("");
    $("#stateButtons").querySelectorAll("[data-state]").forEach((btn) => btn.addEventListener("click", () => sendUpdate(btn.dataset.state)));
  }
  if (S.adminKey) loadCoordinator();
}

function currentPosition() {
  return new Promise((resolve) => {
    if (!$("#sendGps").checked || !navigator.geolocation) return resolve(null);
    navigator.geolocation.getCurrentPosition((p) => resolve(p.coords), () => resolve(null), { timeout: 8000, enableHighAccuracy: true });
  });
}

async function sendUpdate(state) {
  const pos = await currentPosition();
  const body = {
    state,
    lat: pos ? pos.latitude : null,
    lon: pos ? pos.longitude : null,
    battery_pct: $("#battery").value === "" ? null : Number($("#battery").value),
    altitude_m: $("#altitude").value === "" ? null : Number($("#altitude").value),
    note: $("#noteText").value,
  };
  try {
    await api(`/api/missions/${S.missionId}/updates`, { method: "POST", headers: authHeaders(), body: JSON.stringify(body) });
    $("#noteText").value = "";
    await loadBoard();
  } catch (err) {
    alert(`${t("error")}: ${err.message}`);
  }
}

$("#sendNote").addEventListener("click", () => sendUpdate("note"));
$("#withdrawBtn").addEventListener("click", async () => {
  await api(`/api/missions/${S.missionId}/withdraw`, { method: "POST", headers: authHeaders() });
  await loadBoard();
  await loadMyMissions();
});

// ------------------------------------------------------------------ координатор

$("#coordLogin").addEventListener("submit", async (e) => {
  e.preventDefault();
  S.adminKey = e.target.key.value;
  sessionStorage.setItem(ADMIN_KEY, S.adminKey);
  await loadCoordinator();
});

async function loadCoordinator() {
  try {
    const [missions, vols] = await Promise.all([
      api("/api/coordinator/missions", { headers: adminHeaders() }),
      api("/api/coordinator/volunteers", { headers: adminHeaders() }),
    ]);
    $("#coordPanel").hidden = false;
    $("#coordLogin").hidden = true;
    $("#coordMissions").innerHTML = missions.map((b) => {
      const m = b.mission;
      return `<div class="feed-item">
        <a href="#mission-${m.id}" data-open="${m.id}"><b>#${m.id} ${esc(m.title)}</b></a> · ${esc(t("ms_" + m.status))} · ${esc(t("kind_" + m.kind))}
        <div class="row-actions">
          <select data-mstatus="${m.id}">${["open", "active", "completed", "cancelled"].map((s) => `<option value="${s}" ${s === m.status ? "selected" : ""}>${esc(t("ms_" + s))}</option>`).join("")}</select>
          <input data-mnote="${m.id}" value="${esc(m.note)}" placeholder="${esc(t("instructionsPh"))}">
          <button class="ghost" data-msave="${m.id}">${esc(t("saveNote"))}</button>
        </div>
        <table class="small">${b.participants.map((p) => `<tr>
          <td>${esc(p.name)}</td><td>${esc(p.contact)}</td><td>${esc(p.drone_model)}</td><td>${p.distance_km} km</td>
          <td>${p.has_permit ? "📄" : "—"}</td><td>${esc(t("as_" + p.status))}</td><td>${p.state ? esc(t("st_" + p.state)) : ""}</td>
          <td>${p.status !== "approved" ? `<button data-approve="${p.assignment_id}">${esc(t("approve"))}</button>` : ""}
              ${p.status !== "declined" ? `<button class="ghost danger" data-decline="${p.assignment_id}">${esc(t("decline"))}</button>` : ""}</td>
        </tr>`).join("")}</table></div>`;
    }).join("") || "<p class='muted'>—</p>";
    const panel = $("#coordMissions");
    panel.querySelectorAll("[data-open]").forEach((a) => a.addEventListener("click", (ev) => { ev.preventDefault(); openMission(Number(a.dataset.open)); }));
    panel.querySelectorAll("[data-approve]").forEach((b) => b.addEventListener("click", () => setAssignment(b.dataset.approve, "approved")));
    panel.querySelectorAll("[data-decline]").forEach((b) => b.addEventListener("click", () => setAssignment(b.dataset.decline, "declined")));
    panel.querySelectorAll("[data-msave]").forEach((b) => b.addEventListener("click", async () => {
      const id = b.dataset.msave;
      await api(`/api/coordinator/missions/${id}`, { method: "PATCH", headers: adminHeaders(),
        body: JSON.stringify({ status: panel.querySelector(`[data-mstatus="${id}"]`).value, note: panel.querySelector(`[data-mnote="${id}"]`).value }) });
      await loadCoordinator();
      if (S.missionId === Number(id)) loadBoard();
    }));
    $("#coordVolunteers").innerHTML =
      `<tr><th>${esc(t("thName"))}</th><th>${esc(t("thContact"))}</th><th>${esc(t("thDrone"))}</th><th>${esc(t("fRadius"))}</th><th>${esc(t("available"))}</th></tr>` +
      vols.map((v) => `<tr><td>${esc(v.name)}</td><td>${esc(v.contact)}</td><td>${esc(v.drone_model)} <span class="muted small">${v.capabilities.map((c) => esc(t("cap_" + c))).join(", ")}</span></td>
        <td>${v.radius_km}</td><td>${v.available ? "✓" : "—"}</td></tr>`).join("");
  } catch (err) {
    sessionStorage.removeItem(ADMIN_KEY);
    S.adminKey = null;
    $("#coordLogin").hidden = false;
    $("#coordPanel").hidden = true;
    alert(`${t("error")}: ${err.message}`);
  }
}

async function setAssignment(id, status) {
  await api(`/api/coordinator/assignments/${id}`, { method: "POST", headers: adminHeaders(), body: JSON.stringify({ status }) });
  await loadCoordinator();
  if (S.missionId) loadBoard();
}

$("#coordNewMission").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  const res = await api("/api/coordinator/missions", { method: "POST", headers: adminHeaders(),
    body: JSON.stringify({ title: f.title.value, lat: Number(f.lat.value), lon: Number(f.lon.value), kind: f.kind.value }) });
  f.reset();
  await loadCoordinator();
  openMission(res.id);
});

// ------------------------------------------------------------------ старт

renderNav("drones");
applyI18n();
Common.onLangChange.push(() => { loadMe(); if (S.missionId) loadBoard(); if (S.adminKey) loadCoordinator(); });
loadMe();
if (S.adminKey) { $("#coordDetails").open = true; loadCoordinator(); }
const hashMission = location.hash.match(/^#mission-(\d+)/);
if (hashMission) openMission(Number(hashMission[1]));
