/* ==========================================================================
   IBO-TS Progressive Web App (PWA) Service Worker
   Offline caching, background sync, and trading signal push notifications
   ========================================================================== */

const CACHE_NAME = 'ibots-pwa-v3.5.0';
const STATIC_ASSETS = [
  '/',
  '/manifest.json',
  '/offline.html',
  '/404.html',
  '/500.html',
  '/static/css/fonts.css',
  
  '/static/vendor/chart.umd.min.js',
  '/static/vendor/bootstrap-icons/bootstrap-icons.min.css',
  '/static/vendor/bootstrap-icons/fonts/bootstrap-icons.woff2',
  '/static/assets/fonts/Vazirmatn-Regular.woff2',
  '/static/assets/fonts/Vazirmatn-Bold.woff2',
  '/static/assets/fonts/Amiri-Regular.woff2',
  '/static/assets/fonts/Amiri-Bold.woff2',
  '/static/assets/fonts/JetBrainsMono-700.woff2',
  '/static/assets/ibots_logo_transparent.png',
  '/static/assets/icons/icon-192.png',
  '/static/assets/icons/icon-512.png',
  '/static/assets/icons/favicon.png'
];

// Install: Cache critical shell assets
self.addEventListener('install', (event) => {
  self.skipWaiting();
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(STATIC_ASSETS).catch((err) => {
        console.warn('[SW] Cache prefetch warning:', err);
      });
    })
  );
});

// Activate: Clean up old cache versions and claim clients immediately
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys.map((key) => {
          if (key !== CACHE_NAME) {
            return caches.delete(key);
          }
        })
      );
    }).then(() => self.clients.claim())
  );
});

// Forced skip-waiting: page sends this when a new worker is waiting —
// guarantees clients pick up the newest build without manual hard-refresh.
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING_FORCE') {
    self.skipWaiting();
  }
});

// Fetch handler
self.addEventListener('fetch', (event) => {
  const requestUrl = new URL(event.request.url);

  // CacheStorage only accepts same-origin http(s) requests. Extension and
  // third-party schemes throw and flood the console with page errors.
  if (requestUrl.protocol !== "http:" && requestUrl.protocol !== "https:") return;
  if (requestUrl.origin !== self.location.origin) return;

  // Bypass cache completely for API endpoints, WebSocket, and APK downloads
  // DO NOT call event.respondWith — allow native network stack to handle directly
  if (
    requestUrl.pathname.startsWith('/api/') ||
    requestUrl.pathname.startsWith('/ws/') ||
    requestUrl.pathname.startsWith('/download/') ||
    event.request.method !== 'GET'
  ) {
    return;
  }

  // Navigation requests: NETWORK FIRST — fallback to cache only when offline
  if (event.request.mode === 'navigate' || requestUrl.mode === 'navigate') {
    event.respondWith(
      fetch(event.request).then((networkResponse) => {
        if (networkResponse && networkResponse.status === 200) {
          const clone = networkResponse.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone)).catch(() => {});
        }
        return networkResponse;
      }).catch(() => caches.match(event.request).then((c) => c || caches.match('/offline.html') || caches.match('/')))
    );
    return;
  }

  // Version-busted CSS and JS: Network First to guarantee latest developer styles
  if (requestUrl.pathname.endsWith('.css') || requestUrl.pathname.endsWith('.js')) {
    event.respondWith(
      fetch(event.request).then((networkResponse) => {
        if (networkResponse && networkResponse.status === 200) {
          const clone = networkResponse.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone)).catch(() => {});
        }
        return networkResponse;
      }).catch(() => caches.match(event.request))
    );
    return;
  }

  // Static fonts and images: Cache-first with network fallback
  event.respondWith(
    caches.match(event.request).then((cachedResponse) => {
      if (cachedResponse) {
        return cachedResponse;
      }
      return fetch(event.request).then((networkResponse) => {
        if (networkResponse && networkResponse.status === 200) {
          const clone = networkResponse.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone)).catch(() => {});
        }
        return networkResponse;
      });
    })
  );
});

// Push: Display rich instant alerts for trading signals & countdown warnings
self.addEventListener('push', (event) => {
  let data = {
    title: '🔔 سیگنال معاملاتی جدید IBO-TS',
    body: 'موقعیت ورود تاییدشده جدید در پلتفرم ثبت شد.',
    icon: '/static/assets/icons/icon-192.png',
    badge: '/static/assets/icons/favicon.png',
    url: '/signals'
  };

  try {
    if (event.data) {
      data = Object.assign(data, event.data.json());
    }
  } catch (e) {
    if (event.data) {
      data = event.data.text();
    }
  }

  if (!data.icon && data.symbol) {
    let b = String(data.symbol).toUpperCase();
    for (const q of ['USDT', 'USDC', 'USD', 'BUSD']) {
      if (b.endsWith(q) && b.length > q.length) { b = b.slice(0, -q.length); break; }
    }
    b = b.replace(/[^A-Z0-9]/g, '').toLowerCase();
    if (b) data.icon = '/static/assets/symbols/' + b + '.png';
  }

  if (data.ev_pct !== undefined || data.safe_max_leverage !== undefined) {
    const extras = [];
    if (data.ev_pct !== undefined) extras.push('EV ' + Number(data.ev_pct).toFixed(2) + '%');
    if (data.safe_max_leverage !== undefined) extras.push('SafeMax ' + Number(data.safe_max_leverage) + 'x');
    if (extras.length) data.body = String(data.body || '') + ' (' + extras.join(' | ') + ')';
  }

  const options = {
    body: data.body,
    icon: data.icon || '/static/assets/icons/icon-192.png',
    badge: data.badge || '/static/assets/icons/favicon.png',
    vibrate: [200, 100, 200, 100, 300],
    data: { url: data.url || '/' },
    actions: [
      { action: 'open', title: 'مشاهده جزئیات' },
      { action: 'dismiss', title: 'بستن' }
    ],
    dir: 'rtl',
    lang: 'fa-IR',
    requireInteraction: true
  };

  event.waitUntil(self.registration.showNotification(data.title, options));
});

// Notification Click: Navigate user to app and focus window
self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const targetUrl = event.notification.data ? event.notification.data.url : '/';

  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clientList) => {
      for (const client of clientList) {
        if (client.url.includes(self.location.origin) && 'focus' in client) {
          if ('navigate' in client && targetUrl) {
            client.navigate(targetUrl);
          }
          return client.focus();
        }
      }
      if (clients.openWindow) {
        return clients.openWindow(targetUrl);
      }
    })
  );
});
