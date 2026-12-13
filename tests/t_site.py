#!/usr/bin/env python3
"""網站首頁、部署檔案樹與網站分開（禪學 D-080；共用/上線管理規範 v1.1）。

先執行：python3 -I tools/build_web.py
檢查：
1. tools/stage_pages.py 組出的檔案樹：根目錄 index.html（網站首頁）、.nojekyll、/wumenguan/ 下為遊戲
   （index.html、sw.js、manifest.webmanifest、icons/、img/、case_art/），與 web/ 逐檔相同。
2. 首頁只列本站軟體（無門關）、連到 wumenguan/、圖示存在；noindex；不是 App（沒有 manifest、不註冊 SW）。
3. 網站分開：要部署的文字檔與 README、LICENSE、tools/、site/、web 模板不含另一網站或舊帳號字樣
   （eflyjidu、mikechou、MikeChou、bible-learning、聖經、馬太、使徒）；GoatCounter 只用 eflychan。
4. 瀏覽器（攔截正式網址，改由檔案樹提供）：320／390／768／1200 寬首頁不溢出、無 JS 錯誤、
   只在正式網址載入 eflychan 統計；點卡片進入 /wumenguan/ 遊戲；遊戲 manifest 範圍解析為 /wumenguan/。
   截圖存 tests/out/site_home_*.png。

用法：python3 tests/t_site.py（無參數）
"""
import filecmp
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
ORIGIN = "https://eflychan.github.io"
GC = "eflychan"
OUT = ROOT / "tests/out"
OUT.mkdir(parents=True, exist_ok=True)
fails = []


def check(cond, msg):
    print(("通過 " if cond else "失敗 ") + msg)
    if not cond:
        fails.append(msg)


tmp = Path(tempfile.mkdtemp()) / "pages"
r = subprocess.run([sys.executable, "-I", str(ROOT / "tools/stage_pages.py"), str(tmp)], capture_output=True, text=True)
check(r.returncode == 0, f"stage_pages 成功：{r.stdout.strip() or r.stderr.strip()[-200:]}")

# 1. 檔案樹
top = sorted(p.name for p in tmp.iterdir())
check(top == [".nojekyll", "index.html", "wumenguan"], f"根目錄只有首頁、.nojekyll、wumenguan/（實際 {top}）")
G = tmp / "wumenguan"
want = ["index.html", "sw.js", "manifest.webmanifest"] + [str(p.relative_to(WEB)) for d in ("icons", "img", "case_art") for p in sorted((WEB / d).rglob("*")) if p.is_file()]
have = sorted(str(p.relative_to(G)) for p in G.rglob("*") if p.is_file())
check(sorted(want) == have, f"/wumenguan/ 檔案與 web/ 部署檔一致（{len(have)} 個）")
check(all(filecmp.cmp(WEB / f, G / f, shallow=False) for f in want), "/wumenguan/ 各檔與 web/ 逐位元組相同")

# 2. 首頁
home = (tmp / "index.html").read_text(encoding="utf-8")
hrefs = re.findall(r'<a class="book" href="([^"]+)"', home)
check(hrefs == ["wumenguan/"], f"首頁只列本站軟體 wumenguan/（實際 {hrefs}）")
check((G / "icons/icon-192.png").is_file() and "wumenguan/icons/icon-192.png" in home, "首頁圖示存在")
check('name="robots" content="noindex, nofollow"' in home, "首頁有 noindex（試玩期）")
check('rel="manifest"' not in home and "serviceWorker" not in home, "首頁不是 App：沒有 manifest、不註冊 Service Worker")
man = json.loads((G / "manifest.webmanifest").read_text(encoding="utf-8"))
mb = ORIGIN + "/wumenguan/manifest.webmanifest"
check(all(urljoin(mb, man[k]) == ORIGIN + "/wumenguan/" for k in ("id", "start_url", "scope")), "遊戲 manifest 的 id、start_url、scope 解析為 /wumenguan/")

# 3. 網站分開
BAD = ["eflyjidu", "mikechou", "MikeChou", "bible-learning", "聖經", "馬太", "使徒"]
deploy = [p for p in tmp.rglob("*") if p.is_file() and p.suffix in (".html", ".js", ".webmanifest")]
hit = [(str(p.relative_to(tmp)), w) for p in deploy for w in BAD if w in p.read_text(encoding="utf-8")]
check(not hit, f"要部署的文字檔不含另一網站或舊帳號字樣（{len(deploy)} 個檔；發現：{hit}）")
srcs = [ROOT / "README.md", ROOT / "LICENSE", ROOT / "site/index.html", WEB / "template.html", WEB / "sw.template.js", ROOT / "tests/README.md"] + sorted((ROOT / "tools").glob("*.py"))
src_hit = [(str(p.relative_to(ROOT)), w) for p in srcs for w in BAD if w in p.read_text(encoding="utf-8", errors="ignore")]
check(not src_hit, f"README、LICENSE、site/、web 模板、tools/ 不含另一網站或舊帳號字樣（發現：{src_hit}）")
gcs = set(re.findall(r"https://([a-z0-9-]+)\.goatcounter\.com", "".join(p.read_text(encoding="utf-8") for p in deploy)))
check(gcs == {GC}, f"GoatCounter 只用本站站名 {GC}（實際 {gcs}）")

# 4. 瀏覽器
STUB = "window.goatcounter = { count: function(o){ (window.__ev = window.__ev || []).push(o.path); } };"
TYPES = {".html": "text/html", ".js": "text/javascript", ".webmanifest": "application/manifest+json", ".png": "image/png", ".webp": "image/webp"}


def serve(route):
    url = route.request.url.split("#")[0].split("?")[0]
    rel = url[len(ORIGIN) + 1:] if url.startswith(ORIGIN + "/") else ""
    f = tmp / rel
    if not rel or rel.endswith("/"):
        f = tmp / rel / "index.html"
    if f.is_file():
        route.fulfill(status=200, body=f.read_bytes(), headers={"content-type": TYPES.get(f.suffix, "application/octet-stream")})
    else:
        route.fulfill(status=404, body="")


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context()
    pg = ctx.new_page()
    reqs = []
    pg.on("request", lambda r: reqs.append(r.url) if "zgo.at" in r.url or "goatcounter" in r.url else None)
    pg.goto((tmp / "index.html").as_uri())
    pg.wait_for_timeout(300)
    check(pg.locator("script[data-goatcounter]").count() == 0 and not reqs, "本機檔案：首頁不載入 GoatCounter")
    ctx.close()
    for w in (320, 390, 768, 1200):
        ctx = br.new_context(viewport={"width": w, "height": 800}, service_workers="block")
        ctx.route(ORIGIN + "/**", serve)
        ctx.route("https://gc.zgo.at/count.js", lambda r: r.fulfill(status=200, body=STUB, headers={"content-type": "text/javascript"}))
        ctx.route("https://cdn.jsdelivr.net/**", lambda r: r.fulfill(status=200, body="", headers={"content-type": "text/css"}))
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(ORIGIN + "/")
        pg.wait_for_function("!!window.goatcounter", timeout=5000)
        sc = pg.locator("script[data-goatcounter]")
        check(sc.count() == 1 and sc.get_attribute("data-goatcounter") == f"https://{GC}.goatcounter.com/count", f"{w}px 正式網址：首頁載入 GoatCounter，站名 {GC}")
        sw = pg.evaluate("document.documentElement.scrollWidth")
        check(sw <= w, f"{w}px 首頁不溢出（scrollWidth {sw}）")
        check(pg.evaluate("[...document.images].every(i => i.complete && i.naturalWidth > 0)"), f"{w}px 圖示載入")
        pg.screenshot(path=str(OUT / f"site_home_{w}.png"), full_page=True)
        if w == 390:
            pg.click('a.book[data-book="wumenguan"]')
            pg.wait_for_load_state()
            pg.wait_for_timeout(500)
            check(pg.url == ORIGIN + "/wumenguan/" and "無門關" in pg.title(), f"點卡片進入 {pg.url}（{pg.title()}）")
            check(pg.evaluate("STATS_ON") is True, "遊戲在 /wumenguan/ 時 STATS_ON 為 true")
        check(not errs, f"{w}px 無 JS 錯誤 {errs[:2]}")
        ctx.close()
    br.close()

print("全部通過" if not fails else f"失敗 {len(fails)} 項")
sys.exit(1 if fails else 0)
