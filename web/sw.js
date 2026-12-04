"use strict";
// Service worker de DRAX: guarda la "cáscara" de la app para que abra rápido y se pueda instalar.
// Regla de oro: NUNCA se guardan en caché las rutas /api/ ni /verify/ (son datos del usuario y respuestas).
const CACHE = "drax-shell-v1";
const SHELL = ["/", "/manifest.json", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/favicon.png"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("drax-") && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;                                      // fuentes de Google, etc.
  if (url.pathname.startsWith("/api/") || url.pathname.startsWith("/verify/")) return;  // siempre directo a la red

  if (req.mode === "navigate") {                    // la página: primero red (para recibir actualizaciones), si no hay red, la guardada
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (url.pathname === "/" && res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put("/", copy)); }
          return res;
        })
        .catch(() => caches.match("/")));
    return;
  }
  event.respondWith(                                // archivos estáticos: primero la copia guardada
    caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(req, copy)); }
      return res;
    })));
});
