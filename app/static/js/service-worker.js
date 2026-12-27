const CACHE_NAME = 'typeflow-offline-v5';
const SHELL_ASSETS = [
  '/',
  '/test/setup',
  '/static/css/style.css',
  '/static/js/main.js',
  '/static/js/sound.js',
  '/static/js/typing.js',
  '/static/sounds/keyclick.wav',
  '/static/manifest.webmanifest',
  '/static/images/icon.svg',
  '/static/vendor/fonts/fonts.css',
  '/static/vendor/fonts/inter-400.woff2',
  '/static/vendor/fonts/jetbrains-mono-400.woff2',
  '/static/vendor/bootstrap/css/bootstrap.min.css',
  '/static/vendor/bootstrap/js/bootstrap.bundle.min.js',
  '/static/vendor/fontawesome/css/all.min.css',
  '/static/vendor/fontawesome/webfonts/fa-solid-900.woff2',
  '/static/vendor/chartjs/chart.umd.min.js'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE_NAME).then(function (cache) {
      return Promise.all(SHELL_ASSETS.map(function (url) {
        return cache.add(url).catch(function () { /* tolerate individual failures */ });
      }));
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (names) {
      return Promise.all(names.filter(function (n) { return n !== CACHE_NAME; }).map(function (n) {
        return caches.delete(n);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith('/api/')) return;

  if (url.pathname.startsWith('/static/')) {
    // Stale-while-revalidate: instant offline load, fresh on next visit
    event.respondWith(
      caches.match(req).then(function (cached) {
        const network = fetch(req).then(function (response) {
          if (response && response.ok) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then(function (cache) { cache.put(req, copy); });
          }
          return response;
        }).catch(function () { return cached; });
        return cached || network;
      })
    );
    return;
  }

  // Network-first for pages, falling back to cached page or cached home shell
  event.respondWith(
    fetch(req).then(function (response) {
      if (response && response.ok && req.headers.get('accept').includes('text/html')) {
        const copy = response.clone();
        caches.open(CACHE_NAME).then(function (cache) { cache.put(req, copy); });
      }
      return response;
    }).catch(function () {
      return caches.match(req).then(function (cached) {
        return cached || caches.match('/');
      });
    })
  );
});
