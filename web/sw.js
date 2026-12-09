/* Guarda la web y el último pronóstico en el celu, para verlos sin señal. */
const CACHE = 'pesca-mdp-v2';
// ubicar.html se sirve por red (no hace falta sin señal)
const BASE = ['./', 'index.html', 'estilos.css', 'app.js', 'config.js', 'manifest.webmanifest', 'icono-192.png', 'icono-180.png',
  'vendor/leaflet/leaflet.js', 'vendor/leaflet/leaflet.css'];
const DE_AFUERA = ['fonts.googleapis.com', 'fonts.gstatic.com'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(BASE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // Tipografía: primero lo guardado
  if (DE_AFUERA.some((h) => url.hostname.endsWith(h))) {
    e.respondWith(
      caches.match(req).then((r) => r || fetch(req).then((resp) => {
        const copia = resp.clone();
        caches.open(CACHE).then((c) => c.put(req, copia));
        return resp;
      })),
    );
    return;
  }
  if (url.origin !== self.location.origin) return; // las teselas del mapa no se guardan

  // La web y los datos: primero la red (siempre lo más nuevo); sin señal, lo guardado
  e.respondWith(
    fetch(req)
      .then((resp) => {
        if (resp.ok) {
          const copia = resp.clone();
          caches.open(CACHE).then((c) => c.put(req, copia));
        }
        return resp;
      })
      .catch(() => caches.match(req, { ignoreSearch: true }).then((r) => r || caches.match('index.html'))),
  );
});
