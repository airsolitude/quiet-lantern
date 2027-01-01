/* Quiet Lantern offline copy. The page, its scripts and its latest data stay in this browser, so the page opens
   with no internet or on a filtered connection. Page and data: network first, and the saved copy when the network
   fails or takes longer than 6 s. The Stay safe guide and the safe-places index: the same, and saved at install.
   Self-hosted libraries, the font and each province's safe places once opened: saved copy first. Nothing from other sites
   (map tiles, sources) is stored, and nothing leaves the device. */
const V = "ql-2";
const WAIT = 6000;

self.addEventListener("install", e => {
  self.skipWaiting();
  e.waitUntil(caches.open(V).then(c => c.addAll(["./", "safe/guide.json", "safe/index.json"])).catch(() => {}));
});
self.addEventListener("activate", e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim())));

function save(key, res) {
  if (res && res.ok) { const c = res.clone(); caches.open(V).then(x => x.put(key, c)); }
  return res;
}
/* Network first; the saved copy if the network fails, or is slower than WAIT and a copy exists */
function networkFirst(req, key) {
  /* no-cache: always ask the server (a cheap 304 when unchanged), never a stale HTTP-cache copy */
  return new Promise(resolve => {
    let done = false;
    const finish = r => { if (!done && r) { done = true; resolve(r); } };
    const timer = setTimeout(() => caches.match(key).then(finish), WAIT);
    fetch(req, { cache: "no-cache" }).then(r => { clearTimeout(timer); finish(save(key, r)); })
      .catch(() => caches.match(key).then(m => { clearTimeout(timer); if (!done) { done = true; resolve(m || Response.error()); } }));
  });
}
self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin || req.cache === "no-store") return;
  const path = url.pathname.slice(new URL(self.registration.scope).pathname.length);
  if (req.mode === "navigate" || path === "" || path === "index.html") {
    e.respondWith(networkFirst(req, "./"));
  } else if (path.startsWith("data/") && path.endsWith(".json")) {
    e.respondWith(networkFirst(req, url.origin + url.pathname));
  } else if (path === "safe/guide.json" || path === "safe/index.json") {
    e.respondWith(networkFirst(req, url.origin + url.pathname));
  } else if (path.startsWith("vendor/") || path.startsWith("safe/p/")) {
    e.respondWith(caches.match(req).then(m => m || fetch(req).then(r => save(req, r))));
  }
});
