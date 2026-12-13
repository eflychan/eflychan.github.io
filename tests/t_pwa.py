"""PWA 檢查（v0.11，D-033）：以本機 http 伺服器提供 web/，檢查 manifest、可安裝性、Service Worker、離線重新載入與遊玩、
離線時背景圖仍顯示、安裝按鈕與說明、框架內（claude.ai 試玩頁）不啟用。
用法：python3 tests/t_pwa.py web"""
import sys, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

web = str(Path(sys.argv[1]).resolve())
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
H = functools.partial(Quiet, directory=web)
class S(socketserver.ThreadingTCPServer): allow_reuse_address = True; daemon_threads = True
srv = S(("127.0.0.1", 8766), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:8766/"
n = 0; fails = []
def check(ok, msg):
    global n; n += 1
    if not ok: fails.append(msg)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(1500)
    cdp = ctx.new_cdp_session(pg)
    man = cdp.send("Page.getAppManifest")
    check(man.get("url", "").endswith("manifest.webmanifest") and not man.get("errors"), f"manifest：{man.get('errors')}")
    inst = cdp.send("Page.getInstallabilityErrors").get("installabilityErrors")
    check(not inst, f"無法安裝：{inst}")
    pg.reload(); pg.wait_for_timeout(1500)
    check(pg.evaluate("!!navigator.serviceWorker.controller"), "Service Worker 未接管")
    keys = pg.evaluate("caches.keys()")
    check(any(k.startswith("zk-shell-") for k in keys), f"快取未建立：{keys}")
    cached = pg.evaluate("(async()=>{const k=(await caches.keys()).find(k=>k.startsWith('zk-shell-'));const c=await caches.open(k);return (await c.keys()).map(x=>new URL(x.url).pathname)})()")
    for f in ["/index.html", "/manifest.webmanifest", "/icons/icon-512.png", "/img/bg-ding.webp", "/img/bg-qidu.webp"]:
        check(f in cached, f"未快取 {f}")
    check(not pg.is_visible("#inst") and pg.is_visible("#set"), "安裝按鈕應收在設定選單內（AG）")
    pg.click("#set"); check(pg.is_visible("#inst"), "安裝按鈕未顯示")
    pg.click("#inst"); check(not pg.is_visible("#setmenu"), "按安裝後選單應關閉")
    check(pg.is_visible("#insthelp") and "主畫面" in pg.inner_text("#insthelp"), "安裝說明未顯示")
    pg.click("#insthelpx"); check(not pg.is_visible("#insthelp"), "安裝說明關不掉")
    # 離線
    ctx.set_offline(True); pg.reload(); pg.wait_for_timeout(1000)
    check(pg.title().startswith("禪學公案遊戲") and pg.locator(".game").count() == 4, "離線重新載入失敗")
    nat = pg.evaluate("(()=>new Promise(r=>{const i=new Image();i.onload=()=>r(i.naturalWidth);i.onerror=()=>r(0);i.src=artNow.src;}))()")
    check(nat > 1000, "離線時背景圖無法顯示")
    pg.click(".game[data-g=locate]"); pg.click("#start"); pg.wait_for_timeout(200)
    check(pg.locator("#q-opts button").count() == 3, "離線時無法出題")
    ctx.set_offline(False)
    check(not errs, f"JS 錯誤：{errs}")
    # 框架內不啟用
    pg2 = ctx.new_page(); pg2.set_content(f'<iframe src="{URL}" width="400" height="600"></iframe>'); pg2.wait_for_timeout(1500)
    fr = pg2.frames[1]
    check(not fr.evaluate("!!document.querySelector('link[rel=manifest]')"), "框架內不應加入 manifest")
    fr.click("#set"); check(fr.is_visible("#snd") and not fr.is_visible("#inst"), "框架內不應顯示安裝按鈕")
    # 已安裝（standalone）不顯示安裝按鈕
    pg3 = b.new_page(viewport={"width": 390, "height": 844})
    pg3.add_init_script("const mm = window.matchMedia; window.matchMedia = q => q.includes('standalone') ? {matches:true, addEventListener(){}, addListener(){}} : mm.call(window, q);")
    pg3.goto(URL); pg3.wait_for_timeout(500)
    pg3.click("#set"); check(pg3.is_visible("#snd") and not pg3.is_visible("#inst"), "已安裝仍顯示安裝按鈕")
    b.close()
srv.shutdown()
print(f"t_pwa: {n - len(fails)}/{n} 通過")
for f in fails: print("  ✗", f)
sys.exit(1 if fails else 0)
