// Service worker: lets the app open even with a weak network.
// Bus data (/api) is NEVER cached, so passengers never see stale positions as live.
const CACHE = "bus-v3";

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.add("/")));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin ||
      url.pathname.startsWith("/api") || url.pathname.startsWith("/videos")) return;
  // Network first; fall back to the saved copy when offline.
  event.respondWith(
    fetch(request).then((response) => {
      if (response.ok) {
        const copy = response.clone();
        caches.open(CACHE).then((c) => c.put(request, copy));
      }
      return response;
    }).catch(() => caches.match(request).then((hit) =>
      hit || (request.mode === "navigate" ? caches.match("/") : Response.error()))));
});
