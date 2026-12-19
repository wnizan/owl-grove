// Offline support.
// The page itself is fetched from the network first, so players always get the newest version when online;
// the cached copy is used only when there is no connection. Other files (icons, fonts) are served from cache and refreshed in the background.
const CACHE = 'owl-grove-1.11.0'; // always 'owl-grove-' + APP_VER from index.html
const CORE = ['./', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/apple-touch-icon.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  const isPage = e.request.mode === 'navigate' || e.request.destination === 'document';
  e.respondWith(caches.open(CACHE).then(async cache => {
    if (isPage) {
      try {
        const res = await fetch(e.request, { cache: 'no-store' });
        if (res.ok) cache.put(e.request, res.clone());
        return res;
      } catch (err) {
        return (await cache.match(e.request)) || (await cache.match('index.html')) || Response.error();
      }
    }
    const hit = await cache.match(e.request);
    const net = fetch(e.request).then(res => {
      if (res.ok || res.type === 'opaque') cache.put(e.request, res.clone());
      return res;
    }).catch(() => hit);
    return hit || net;
  }));
});
