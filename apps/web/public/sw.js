// SkillBridge AI Service Worker (Workbox-compatible caching strategies)
// Strategies:
// - App Shell / Static assets: Cache-First with versioned cache eviction
// - Downloadable Lesson Packs: Dedicated PACK_CACHE (explicitly saved/deleted)
// - Read API (/lessons): Stale-While-Revalidate
// - Navigation HTML: Network-First with cached route / offline fallback page

const VERSION = "sb-v1";
const STATIC_CACHE = `skillbridge-static-${VERSION}`;
const RUNTIME_CACHE = `skillbridge-runtime-${VERSION}`;
const PACK_CACHE = "skillbridge-packs-v1";

const PRECACHE_URLS = [
  "/en",
  "/en/learn",
  "/en/offline",
  "/manifest.webmanifest",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(STATIC_CACHE).then((cache) =>
      Promise.allSettled(
        PRECACHE_URLS.map((url) => cache.add(url).catch(() => null))
      )
    )
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter(
            (key) =>
              key !== STATIC_CACHE &&
              key !== RUNTIME_CACHE &&
              key !== PACK_CACHE
          )
          .map((key) => caches.delete(key))
      )
    )
  );
  self.clients.claim();
});

self.addEventListener("message", (event) => {
  if (!event.data) return;
  if (event.data.type === "SKIP_WAITING") {
    self.skipWaiting();
  }
  if (event.data.type === "CACHE_PACK_URLS" && Array.isArray(event.data.urls)) {
    event.waitUntil(
      caches.open(PACK_CACHE).then(async (cache) => {
        for (const url of event.data.urls) {
          try {
            const resp = await fetch(url);
            if (resp.ok) await cache.put(url, resp.clone());
          } catch {
            // Keep existing cached copy if network fails
          }
        }
      })
    );
  }
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (!url.protocol.startsWith("http")) return;

  // Lesson pack downloads -> Cache-First in dedicated PACK_CACHE
  if (url.pathname.includes("/api/v1/lessons/packs/") && url.pathname.endsWith("/download")) {
    event.respondWith(
      caches.open(PACK_CACHE).then(async (cache) => {
        const cached = await cache.match(request);
        if (cached) return cached;
        const fresh = await fetch(request);
        if (fresh.ok) cache.put(request, fresh.clone());
        return fresh;
      })
    );
    return;
  }

  // Static Next.js assets & icons -> Cache-First
  if (
    url.pathname.startsWith("/_next/static/") ||
    url.pathname.startsWith("/icons/") ||
    url.pathname.startsWith("/audio/") ||
    url.pathname === "/manifest.webmanifest"
  ) {
    event.respondWith(
      caches.open(STATIC_CACHE).then(async (cache) => {
        const cached = await cache.match(request);
        if (cached) return cached;
        const fresh = await fetch(request);
        if (fresh.ok) cache.put(request, fresh.clone());
        return fresh;
      })
    );
    return;
  }

  // Navigation requests -> Network-First with cache & /en/offline fallback
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request)
        .then((response) => {
          const clone = response.clone();
          caches.open(RUNTIME_CACHE).then((cache) => cache.put(request, clone));
          return response;
        })
        .catch(async () => {
          const cached = await caches.match(request);
          if (cached) return cached;
          const offlinePage = await caches.match("/en/offline");
          return (
            offlinePage ||
            new Response("Offline — SkillBridge AI saved lessons remain available.", {
              status: 503,
              headers: { "Content-Type": "text/plain; charset=utf-8" },
            })
          );
        })
    );
    return;
  }

  // Public lesson metadata API -> Stale-While-Revalidate
  if (url.pathname.startsWith("/api/v1/lessons")) {
    event.respondWith(
      caches.open(RUNTIME_CACHE).then(async (cache) => {
        const cached = await cache.match(request);
        const networkPromise = fetch(request)
          .then((fresh) => {
            if (fresh.ok) cache.put(request, fresh.clone());
            return fresh;
          })
          .catch(() => cached);
        return cached || networkPromise;
      })
    );
  }
});
