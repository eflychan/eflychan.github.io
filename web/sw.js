/* 禪學公案遊戲（無門關）— Service Worker（由 tools/build_web.py 產生 web/sw.js；版本＝網頁、manifest、圖示、背景圖與公案圖的雜湊）
   公案圖（case_art/）不預先快取，看過哪張才快取哪張（D-074），放在另一個快取 zk-art-版本 */
const VERSION = "b40087c0aa2f";
const SHELL = "zk-shell-" + VERSION;
const ART = "zk-art-" + VERSION;
const FILES = ["./", "./index.html", "./manifest.webmanifest",
  "./icons/icon-192.png", "./icons/icon-512.png", "./icons/maskable-512.png", "./icons/apple-touch-icon.png",
  "./img/bg-ding.webp", "./img/bg-guiyu.webp", "./img/bg-qidu.webp", "./img/bg-wu.webp", "./img/bg-yao.webp"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(SHELL).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => (k.startsWith("zk-shell-") && k !== SHELL) || (k.startsWith("zk-art-") && k !== ART)).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  // 網頁本身：先連網取最新版，離線時用快取
  if (req.mode === "navigate" || url.pathname.endsWith("/index.html")) {
    e.respondWith(fetch(req).then(r => { const cp = r.clone(); caches.open(SHELL).then(c => c.put("./index.html", cp)); return r; })
      .catch(() => caches.match("./index.html").then(r => r || caches.match("./"))));
    return;
  }
  // 公案圖：先用快取；沒有就連網取，取到才存（看過才快取）。離線又沒看過時讓請求失敗，網頁會隱藏該圖
  if (url.pathname.includes("/case_art/")) {
    e.respondWith(caches.open(ART).then(c => c.match(req).then(r => r || fetch(req).then(res => { if (res.ok) c.put(req, res.clone()); return res; }))));
    return;
  }
  // 其他同站檔案（圖示、背景圖、manifest）：先用快取
  e.respondWith(caches.match(req).then(r => r || fetch(req)));
});
