"use strict";
// Service worker EcoWatch UA: робота без мережі (остання збережена версія) і push-сповіщення.

const VERSION = "ecowatch-v1";
const SHELL = [
  "/", "/drones", "/about", "/offline",
  "/static/style.css", "/static/common.js", "/static/pwa.js", "/static/map.js", "/static/drones.js",
  "/static/icons/icon-192.png", "/static/icons/badge-96.png",
  "/manifest.webmanifest",
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Спершу мережа (дані мають бути свіжими), без мережі — збережена копія.
self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const sameOrigin = url.origin === self.location.origin;
  // Сторонні ресурси: кешуємо лише бібліотеку карти (Leaflet), не тайли карт і знімки.
  if (!sameOrigin && !url.hostname.endsWith("unpkg.com")) return;

  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res.ok && (sameOrigin || res.type === "cors" || res.type === "opaque")) {
          const copy = res.clone();
          caches.open(VERSION).then((c) => c.put(req, copy));
        }
        return res;
      })
      .catch(async () => {
        const cached = await caches.match(req, { ignoreSearch: req.mode === "navigate" });
        if (cached) return cached;
        if (req.mode === "navigate") return caches.match("/offline");
        if (url.pathname.startsWith("/api/")) {
          return new Response(JSON.stringify({ detail: "offline" }), { status: 503, headers: { "Content-Type": "application/json" } });
        }
        return Response.error();
      })
  );
});

self.addEventListener("push", (event) => {
  let data = {};
  try { data = event.data ? event.data.json() : {}; } catch { data = { body: event.data && event.data.text() }; }
  event.waitUntil(
    self.registration.showNotification(data.title || "EcoWatch UA", {
      body: data.body || "",
      icon: "/static/icons/icon-192.png",
      badge: "/static/icons/badge-96.png",
      tag: data.tag || "ecowatch",
      renotify: true,
      data: { url: data.url || "/" },
      vibrate: [200, 100, 200],
    })
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const target = new URL(event.notification.data?.url || "/", self.location.origin).href;
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((wins) => {
      for (const w of wins) {
        if (new URL(w.url).origin === self.location.origin && "navigate" in w) {
          return w.focus().then(() => w.navigate(target));
        }
      }
      return self.clients.openWindow(target);
    })
  );
});
