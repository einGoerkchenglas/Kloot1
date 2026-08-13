/* Service Worker: macht die App offline nutzbar.
   Wirkt nur, wenn die Seite über http(s) ausgeliefert wird – nicht bei file://
   Version bei Änderungen hochzählen, damit der Cache erneuert wird. */
const CACHE = 'signaltuner-v1';
const FILES = ['./', 'index.html', 'masten.js', 'manifest.json', 'icon-192.png', 'icon-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE)
      .then(c => Promise.allSettled(FILES.map(f => c.add(f))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(ks => Promise.all(ks.filter(k => k !== CACHE && k !== TILES).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

const TILES = 'signaltuner-tiles-v1';
const isTile = u => u.hostname.endsWith('wien.gv.at');

self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  const url = new URL(e.request.url);

  /* Kartenkacheln: cache-first. Sie aendern sich praktisch nie, und einmal
     angesehene Gebiete bleiben so offline verfuegbar. */
  if (isTile(url)) {
    e.respondWith(
      caches.match(e.request).then(hit => hit || fetch(e.request).then(r => {
        if (r.ok) { const copy = r.clone(); caches.open(TILES).then(c => c.put(e.request, copy)).catch(() => {}); }
        return r;
      }))
    );
    return;
  }

  /* App selbst: network-first, damit Aenderungen sofort ankommen. */
  e.respondWith(
    fetch(e.request)
      .then(r => {
        const copy = r.clone();
        caches.open(CACHE).then(c => c.put(e.request, copy)).catch(() => {});
        return r;
      })
      .catch(() => caches.match(e.request).then(r => r || caches.match('index.html')))
  );
});
