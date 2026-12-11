"use strict";
// Мобільний додаток: service worker, кнопка «Встановити», push-сповіщення про ризик пожежі поруч.
// Потребує common.js (t, addI18n, api, esc). Підключати після скрипта сторінки.

addI18n({
  en: {
    pwaInstall: "Install app", pwaBell: "Notifications", pushMissions: "Notify me about missions nearby",
    pushTitle: "Wildfire alerts on this phone",
    pushIntro: "We will notify you when the wildfire risk becomes high near the chosen place. Drone owners registered on this device also get new missions nearby and coordinator decisions.",
    pushWhere: "Where", pushMyPlace: "Near my location (GPS)", pushEverywhere: "Whole monitored area",
    pushRadius: "Radius", pushLevel: "Notify from level", pushLevel4: "IV high and V extreme", pushLevel5: "V extreme only",
    pushOn: "Turn on", pushSave: "Save", pushOff: "Turn off", pushTest: "Send test", pushClose: "Close",
    pushStateOn: "Notifications are ON", pushStateOff: "Notifications are off",
    pushVolunteer: "Linked to your drone-volunteer profile: you will also get missions nearby.",
    pushDenied: "Notifications are blocked in the browser/phone settings for this site. Allow them and try again.",
    pushUnsupported: "This browser does not support push notifications. On Android use Chrome or install the app.",
    pushServerOff: "Notifications are not configured on the server yet.",
    pushGpsFail: "Could not get your location. Allow location access or choose «Whole monitored area».",
    pushTestSent: "Test sent — it should arrive within a few seconds.",
  },
  uk: {
    pwaInstall: "Встановити додаток", pwaBell: "Сповіщення", pushMissions: "Сповіщати про місії поруч",
    pushTitle: "Сповіщення про пожежі на цей телефон",
    pushIntro: "Ми повідомимо, коли ризик пожежі поруч з обраним місцем стане високим. Власники дронів, зареєстровані на цьому пристрої, також отримують нові місії поруч і рішення координатора.",
    pushWhere: "Де", pushMyPlace: "Біля мого місця (GPS)", pushEverywhere: "Уся зона моніторингу",
    pushRadius: "Радіус", pushLevel: "Сповіщати з рівня", pushLevel4: "IV високий і V надзвичайний", pushLevel5: "Лише V надзвичайний",
    pushOn: "Увімкнути", pushSave: "Зберегти", pushOff: "Вимкнути", pushTest: "Пробне сповіщення", pushClose: "Закрити",
    pushStateOn: "Сповіщення УВІМКНЕНО", pushStateOff: "Сповіщення вимкнено",
    pushVolunteer: "Прив'язано до вашого профілю дрона-волонтера: надходитимуть і місії поруч.",
    pushDenied: "Сповіщення для цього сайту заблоковані в налаштуваннях браузера чи телефона. Дозвольте їх і спробуйте ще раз.",
    pushUnsupported: "Цей браузер не підтримує push-сповіщення. На Android відкрийте в Chrome або встановіть додаток.",
    pushServerOff: "Сповіщення на сервері ще не налаштовані.",
    pushGpsFail: "Не вдалося визначити місце. Дозвольте доступ до геолокації або оберіть «Уся зона моніторингу».",
    pushTestSent: "Пробне сповіщення надіслано — воно прийде за кілька секунд.",
  },
});

const Pwa = {
  reg: null,
  installEvent: null,
  supported: "serviceWorker" in navigator && "PushManager" in window && "Notification" in window,

  async register() {
    if (!("serviceWorker" in navigator)) return;
    try {
      this.reg = await navigator.serviceWorker.register("/sw.js", { scope: "/" });
    } catch (err) {
      console.warn("Service worker:", err);
    }
  },

  b64ToBytes(b64) {
    const pad = "=".repeat((4 - (b64.length % 4)) % 4);
    const raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
    return Uint8Array.from(raw, (c) => c.charCodeAt(0));
  },

  async currentSub() {
    if (!this.supported) return null;
    const reg = this.reg || (await navigator.serviceWorker.ready);
    return reg.pushManager.getSubscription();
  },

  volunteerHeaders() {
    const token = localStorage.getItem("volunteerToken");
    return token ? { "X-Volunteer-Token": token } : {};
  },

  async status() {
    const sub = await this.currentSub();
    if (!sub) return { subscribed: false };
    return api("/api/push/status", { method: "POST", body: JSON.stringify({ endpoint: sub.endpoint }) });
  },

  async subscribe(opts) {
    const key = await api("/api/push/key");
    if (!key.enabled) throw new Error(t("pushServerOff"));
    const perm = await Notification.requestPermission();
    if (perm !== "granted") throw new Error(t("pushDenied"));
    const reg = this.reg || (await navigator.serviceWorker.ready);
    let sub = await reg.pushManager.getSubscription();
    if (!sub) {
      sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: this.b64ToBytes(key.public_key) });
    }
    return api("/api/push/subscribe", {
      method: "POST",
      headers: this.volunteerHeaders(),
      body: JSON.stringify({ subscription: sub.toJSON(), lang: Common.lang === "uk" ? "uk" : "en", ...opts }),
    });
  },

  async unsubscribe() {
    const sub = await this.currentSub();
    if (!sub) return;
    await api("/api/push/unsubscribe", { method: "POST", body: JSON.stringify({ endpoint: sub.endpoint }) }).catch(() => {});
    await sub.unsubscribe();
  },

  /** Після входу волонтера: якщо телефон уже підписаний — прив'язати підписку до профілю дрона. */
  async resync() {
    try {
      const st = await this.status();
      if (!st.subscribed) return;
      const { lat, lon, radius_km, min_level } = st;
      await this.subscribe({ lat, lon, radius_km, min_level });
    } catch (err) {
      console.warn("Push resync:", err);
    }
  },

  gps() {
    return new Promise((resolve, reject) => {
      if (!navigator.geolocation) return reject(new Error(t("pushGpsFail")));
      navigator.geolocation.getCurrentPosition(
        (p) => resolve({ lat: +p.coords.latitude.toFixed(3), lon: +p.coords.longitude.toFixed(3) }),
        () => reject(new Error(t("pushGpsFail"))),
        { enableHighAccuracy: false, timeout: 15000, maximumAge: 600000 }
      );
    });
  },

  // ---------------------------------------------------------------- інтерфейс

  mountButtons() {
    const bar = document.querySelector(".topbar") || document.querySelector("header");
    if (!bar || bar.querySelector(".pwa-actions")) return;
    const box = document.createElement("div");
    box.className = "pwa-actions";
    box.innerHTML = `
      <button type="button" class="ghost" id="pwaInstallBtn" hidden>📲 <span data-i18n="pwaInstall">${esc(t("pwaInstall"))}</span></button>
      <button type="button" class="ghost" id="pwaBellBtn" title="${esc(t("pwaBell"))}" aria-label="${esc(t("pwaBell"))}">🔔</button>`;
    const lang = bar.querySelector(".lang");
    lang ? bar.insertBefore(box, lang) : bar.appendChild(box);
    box.querySelector("#pwaBellBtn").addEventListener("click", () => this.openDialog());
    box.querySelector("#pwaInstallBtn").addEventListener("click", async () => {
      if (!this.installEvent) return;
      this.installEvent.prompt();
      await this.installEvent.userChoice.catch(() => null);
      this.installEvent = null;
      box.querySelector("#pwaInstallBtn").hidden = true;
    });
    this.refreshBell();
  },

  async refreshBell() {
    const btn = document.getElementById("pwaBellBtn");
    if (!btn) return;
    try {
      const st = await this.status();
      btn.classList.toggle("on", !!st.subscribed);
    } catch {
      /* офлайн або сервер без push */
    }
  },

  async openDialog() {
    let dlg = document.getElementById("pushDialog");
    if (!dlg) {
      dlg = document.createElement("dialog");
      dlg.id = "pushDialog";
      dlg.className = "push-dialog";
      document.body.appendChild(dlg);
    }
    const st = await this.status().catch(() => ({ subscribed: false }));
    const near = !st.subscribed || st.lat !== null;
    const radius = st.radius_km || 50;
    const level = st.min_level || 4;
    const radiusOpts = [10, 25, 50, 100, 200].map((r) => `<option value="${r}" ${r === radius ? "selected" : ""}>${r} км</option>`).join("");
    dlg.innerHTML = `
      <form method="dialog" class="form">
        <h2>🔔 ${esc(t("pushTitle"))}</h2>
        <p class="small muted">${esc(t("pushIntro"))}</p>
        <p class="push-state ${st.subscribed ? "on" : ""}"><b>${esc(t(st.subscribed ? "pushStateOn" : "pushStateOff"))}</b></p>
        ${st.volunteer ? `<p class="small">🚁 ${esc(t("pushVolunteer"))}</p>` : ""}
        <fieldset><legend>${esc(t("pushWhere"))}</legend>
          <label class="inline"><input type="radio" name="where" value="near" ${near ? "checked" : ""}> ${esc(t("pushMyPlace"))}</label>
          <label class="inline"><input type="radio" name="where" value="all" ${near ? "" : "checked"}> ${esc(t("pushEverywhere"))}</label>
        </fieldset>
        <label><span>${esc(t("pushRadius"))}</span><select name="radius">${radiusOpts}</select></label>
        <label><span>${esc(t("pushLevel"))}</span><select name="level">
          <option value="4" ${level === 4 ? "selected" : ""}>${esc(t("pushLevel4"))}</option>
          <option value="5" ${level === 5 ? "selected" : ""}>${esc(t("pushLevel5"))}</option></select></label>
        <p class="push-msg small" role="status"></p>
        <div class="push-buttons">
          <button type="button" data-act="on">${esc(t(st.subscribed ? "pushSave" : "pushOn"))}</button>
          ${st.subscribed ? `<button type="button" class="ghost" data-act="test">${esc(t("pushTest"))}</button>
          <button type="button" class="ghost danger" data-act="off">${esc(t("pushOff"))}</button>` : ""}
          <button type="submit" class="ghost">${esc(t("pushClose"))}</button>
        </div>
      </form>`;
    const f = dlg.querySelector("form");
    const msg = dlg.querySelector(".push-msg");
    const radiusRow = f.radius.closest("label");
    const syncRadius = () => (radiusRow.hidden = f.where.value !== "near");
    f.querySelectorAll("[name=where]").forEach((r) => r.addEventListener("change", syncRadius));
    syncRadius();
    if (!this.supported) {
      msg.textContent = t("pushUnsupported");
      f.querySelector("[data-act=on]").disabled = true;
    }
    f.addEventListener("click", async (e) => {
      const act = e.target.dataset?.act;
      if (!act) return;
      e.target.disabled = true;
      msg.textContent = t("loading");
      try {
        if (act === "on") {
          const opts = { radius_km: Number(f.radius.value), min_level: Number(f.level.value), lat: null, lon: null };
          if (f.where.value === "near") Object.assign(opts, await this.gps());
          await this.subscribe(opts);
        } else if (act === "off") {
          await this.unsubscribe();
        } else if (act === "test") {
          const sub = await this.currentSub();
          await api("/api/push/test", { method: "POST", body: JSON.stringify({ endpoint: sub.endpoint }) });
          msg.textContent = t("pushTestSent");
          e.target.disabled = false;
          return;
        }
        await this.refreshBell();
        await this.openDialog();
      } catch (err) {
        msg.textContent = err.message;
        e.target.disabled = false;
      }
    });
    if (!dlg.open) dlg.showModal();
  },
};

window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  Pwa.installEvent = e;
  const btn = document.getElementById("pwaInstallBtn");
  if (btn) btn.hidden = false;
});
window.addEventListener("appinstalled", () => {
  const btn = document.getElementById("pwaInstallBtn");
  if (btn) btn.hidden = true;
});

Pwa.register();
Pwa.mountButtons();
document.getElementById("pushMeBtn")?.addEventListener("click", () => Pwa.openDialog());
applyI18n();
Common.onLangChange.push(() => {
  const label = document.querySelector("#pwaInstallBtn [data-i18n]");
  if (label) label.textContent = t("pwaInstall");
});
