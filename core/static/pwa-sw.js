// Only handle public catalog navigation. Never cache or intercept admin/API/media.
// Live catalog requests always reach the server, so prices, stock and branding stay current.
self.addEventListener('install', event => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));
self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET' || request.mode !== 'navigate') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || url.pathname !== '/') return;
  event.respondWith(fetch(request).catch(() => new Response(
    '<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sin conexión</title><style>body{font:16px system-ui,sans-serif;max-width:420px;margin:18vh auto;padding:24px;text-align:center;color:#333}a{display:inline-block;padding:12px 18px;background:#333;color:white;border-radius:12px;text-decoration:none}</style></head><body><h1>Sin conexión</h1><p>Conéctate a internet para consultar el catálogo actualizado.</p><a href="/">Volver a intentar</a></body></html>',
    {status:503, headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}}
  )));
});
