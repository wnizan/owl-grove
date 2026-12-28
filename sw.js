// Offline support.
// The page itself is fetched from the network first, so players always get the newest version when online;
// the cached copy is used only when there is no connection. Other files (artwork, icons, fonts) are served from cache and refreshed in the background.
const CACHE = 'owl-grove-2.6.0'; // always 'owl-grove-' + APP_VER from index.html
// Everything the game draws with, so it works offline from the first visit (tests/version.test.mjs checks that nothing in assets/ is missing).
const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
const ART = [
  'meadow.webp', 'perch.webp', 'cloud.webp', 'leaf.webp',
  ...['plank', 'help1', 'help2', 'plank-l', 'side1', 'side2', 'sign', 'slab', 'slab-l', 'slab-lx', 'slab-x'].map(n => `wood/${n}.webp`),
  ...['fredoka-he', 'fredoka-la'].map(n => `fonts/${n}.woff2`),
  ...range(1, 16).flatMap(id => [0, 1, 2, 3, 4].map(pose => `owls/${id}-${pose}.webp`)),
  ...['album', 'cal', 'card', 'chest', 'clock', 'dice', 'fe', 'find', 'freeze', 'gift', 'heart', 'heart_off', 'help', 'map', 'pack', 'star', 'star_off', 'trophy', 'xhint'].map(n => `icons/${n}.webp`),
  ...['pine', 'tree', 'birch', 'bush'].flatMap(n => range(0, 3).map(season => `map/${n}${season}.webp`)),
  ...range(0, 19).map(i => `map/lm${i}.webp`),
  ...['bridge0', 'bridge1', 'f-crop', 'f-lav', 'f-poppy', 'f-wheat', 'flowers', 'mush', 'rock0', 'rock2'].map(n => `map/${n}.webp`),
].map(f => `assets/${f}`);
const CORE = ['./', 'index.html', 'manifest.webmanifest', 'manifest-en.webmanifest', 'icons/icon-192-d81d1c77.png', 'icons/icon-512-ba999b4d.png', 'icons/apple-touch-icon-9c1cf4e4.png', ...ART];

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
