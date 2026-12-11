"use strict";
// Спільне для всіх сторінок: мова, навігація, запити до API, форматування.

const LANG_KEY = "lang";
const Common = {
  lang: localStorage.getItem(LANG_KEY) || "en",
  dict: { en: {}, uk: {} },
  onLangChange: [],
};

const COMMON_I18N = {
  en: {
    brand: "EcoWatch UA",
    navMap: "Risk map", navDrones: "Drone volunteers", navStations: "Stations", navAbout: "How it works",
    error: "Error", loading: "Loading…",
    levels: ["", "Low", "Moderate", "Elevated", "High", "Extreme"],
    countries: { UKR: "Ukraine", POL: "Poland", SVK: "Slovakia", HUN: "Hungary", ROU: "Romania", MDA: "Moldova", BLR: "Belarus", RUS: "Russia" },
  },
  uk: {
    brand: "EcoWatch UA",
    navMap: "Карта ризиків", navDrones: "Дрони-волонтери", navStations: "Станції", navAbout: "Як це працює",
    error: "Помилка", loading: "Завантаження…",
    levels: ["", "Низький", "Помірний", "Підвищений", "Високий", "Надзвичайний"],
    countries: { UKR: "Україна", POL: "Польща", SVK: "Словаччина", HUN: "Угорщина", ROU: "Румунія", MDA: "Молдова", BLR: "Білорусь", RUS: "Росія" },
  },
};

function t(key) {
  const d = Common.dict[Common.lang] || {};
  const c = COMMON_I18N[Common.lang] || {};
  return d[key] ?? c[key] ?? Common.dict.en[key] ?? COMMON_I18N.en[key] ?? key;
}

function addI18n(dict) {
  for (const lang of Object.keys(dict)) Common.dict[lang] = { ...(Common.dict[lang] || {}), ...dict[lang] };
}

const $ = (sel) => document.querySelector(sel);
const locale = () => (Common.lang === "uk" ? "uk-UA" : "en-GB");
const ROMAN = ["", "I", "II", "III", "IV", "V"];
const LEVEL_COLORS = ["", "#2e9d5b", "#9bbf3a", "#e0b100", "#e06c00", "#c9362c"];

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function fmtNum(v, digits = 1) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  const abs = Math.abs(v);
  const d = abs >= 100 ? 0 : abs < 1 ? 3 : digits;
  return Number(v).toLocaleString(locale(), { maximumFractionDigits: d, minimumFractionDigits: 0 });
}

function fmtTime(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString(locale(), { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

function fmtAgo(iso) {
  if (!iso) return "—";
  const min = Math.round((Date.now() - new Date(iso)) / 60000);
  if (Common.lang === "uk") return min < 60 ? `${min} хв тому` : min < 2880 ? `${Math.round(min / 60)} год тому` : `${Math.round(min / 1440)} дн. тому`;
  return min < 60 ? `${min} min ago` : min < 2880 ? `${Math.round(min / 60)} h ago` : `${Math.round(min / 1440)} d ago`;
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  const res = await fetch(path, { ...options, headers });
  if (res.status === 204) return null;
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = body?.detail;
    const msg = Array.isArray(detail) ? detail.map((d) => d.msg).join("; ") : detail || `HTTP ${res.status}`;
    throw new Error(msg);
  }
  return body;
}

function renderNav(active) {
  const items = [
    ["/", "navMap", "map"],
    ["/drones", "navDrones", "drones"],
    ["/stations", "navStations", "stations"],
    ["/about", "navAbout", "about"],
  ];
  const nav = document.createElement("header");
  nav.className = "topbar";
  nav.innerHTML = `
    <a class="brand" href="/">🔥 <span>${esc(t("brand"))}</span></a>
    <nav>${items.map(([href, key, id]) => `<a href="${href}" class="${id === active ? "active" : ""}" data-i18n="${key}">${esc(t(key))}</a>`).join("")}</nav>
    <div class="lang" role="group" aria-label="Language">
      <button type="button" class="ghost" data-lang="en">EN</button>
      <button type="button" class="ghost" data-lang="uk">UA</button>
    </div>`;
  document.body.prepend(nav);
  nav.querySelectorAll("[data-lang]").forEach((btn) =>
    btn.addEventListener("click", () => setLang(btn.dataset.lang))
  );
}

function applyI18n() {
  document.documentElement.lang = Common.lang === "uk" ? "uk" : "en";
  document.querySelectorAll("[data-i18n]").forEach((el) => (el.textContent = t(el.dataset.i18n)));
  document.querySelectorAll("[data-i18n-html]").forEach((el) => (el.innerHTML = t(el.dataset.i18nHtml)));
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => (el.placeholder = t(el.dataset.i18nPlaceholder)));
  document.querySelectorAll("[data-lang]").forEach((b) => b.classList.toggle("active", b.dataset.lang === Common.lang));
}

function setLang(lang) {
  Common.lang = lang;
  localStorage.setItem(LANG_KEY, lang);
  applyI18n();
  Common.onLangChange.forEach((fn) => fn());
}
