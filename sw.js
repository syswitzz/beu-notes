/* Minimal offline cache: page shell + PDFs you've opened. */
const CACHE = "beu-notes-v6";
const SHELL = ["./", "./styles.css", "./app.js", "./assets/icon.svg", "./assets/icon-dark.svg",
               "./assets/apple-touch-icon.png", "./assets/apple-touch-icon-dark.png"];
const DOC_PATH = /^\/?(notes|midsem|pyqs)\//;

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin || req.headers.has("range")) return;
  const isDoc = DOC_PATH.test(url.pathname);
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const cached = await cache.match(req);
    if (isDoc && cached) return cached; // PDFs: serve cached copy immediately
    try {
      const res = await fetch(req); // shell: always fresh when online
      if (res.ok) cache.put(req, res.clone());
      return res;
    } catch {
      return cached || (req.mode === "navigate" ? (await cache.match("./")) || Response.error() : Response.error());
    }
  })());
});
