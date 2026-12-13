#!/usr/bin/env python3
"""瀏覽器測試：匿名使用統計（GoatCounter，Q38）、意見回饋連結（Q37）、首頁題數提示（Q42）。

- 本機檔案（file://）與其他網址：不載入 GoatCounter、track() 不送出
- 正式網址 eflychan.github.io/wumenguan/（禪學 D-080；以 Playwright 攔截，改由本機 web/ 提供；gc.zgo.at/count.js 換成假的計數器）：
  載入正確的統計程式與站名；三種遊戲開始／完成、原文頁打開白話、看白話、整則白話各送出一次正確事件
- 關於頁：意見回饋連結、使用統計說明、MIT 授權說明；repo 有 LICENSE 與字型授權全文

用法：python3 tests/t_stats.py web
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

WEB = Path(sys.argv[1] if len(sys.argv) > 1 else "web").resolve()
ROOT = WEB.parent
FEEDBACK = "https://forms.gle/qURm77PjSyF1qQen7"
results, fails = [], []


def ok(cond, msg):
    results.append(msg)
    if not cond:
        fails.append(msg)


STUB = "window.goatcounter = { count: function(o){ (window.__ev = window.__ev || []).push(o.path + (o.event ? '' : '#pv')); } };"
TYPES = {".html": "text/html", ".js": "text/javascript", ".webmanifest": "application/manifest+json",
         ".png": "image/png", ".webp": "image/webp"}


def serve(route):
    url = route.request.url.split("#")[0].split("?")[0]
    rel = url.split("/wumenguan/", 1)[1] if "/wumenguan/" in url else ""
    f = WEB / (rel or "index.html")
    if f.is_file():
        route.fulfill(status=200, body=f.read_bytes(), headers={"content-type": TYPES.get(f.suffix, "application/octet-stream")})
    else:
        route.fulfill(status=404, body="")


def answer(page):
    k = page.evaluate("(() => { const q = round.qs[round.i]; return q.options.findIndex(o => o.value !== q.correct); })()")
    page.click(f".opt[data-k='{k}']")


ok((ROOT / "LICENSE").is_file() and "MIT License" in (ROOT / "LICENSE").read_text(encoding="utf-8"), "repo 有 LICENSE（含 MIT）")
lic = (ROOT / "LICENSE").read_text(encoding="utf-8") if (ROOT / "LICENSE").is_file() else ""
ok(all(k in lic for k in ("CBETA", "CC BY 4.0", "OFL", "白話")), "LICENSE 列出 CBETA、故宮 CC BY 4.0、字型、白話")
ok((WEB / "fonts" / "LICENSE-HanaMin.txt").is_file(), "字型授權全文 web/fonts/LICENSE-HanaMin.txt 存在")

with sync_playwright() as p:
    br = p.chromium.launch()

    # ---- 本機檔案：不載入統計 ----
    ctx = br.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    hits = []
    page.on("request", lambda r: hits.append(r.url) if "goatcounter" in r.url or "zgo.at" in r.url else None)
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto((WEB / "index.html").as_uri())
    ok(page.evaluate("STATS_ON") is False, "本機檔案：STATS_ON 為 false")
    page.evaluate(STUB)
    page.click(".game[data-g='locate']"); page.evaluate("setCount(1)"); page.click("#start")
    ok(page.evaluate("window.__ev") is None, "本機檔案：track() 不送出")
    ok(page.locator("script[data-goatcounter]").count() == 0 and not hits, "本機檔案：未載入 GoatCounter、無對外請求")
    page.goto((WEB / "index.html").as_uri())
    # 首頁題數提示（Q42＝B）：跟著範圍變
    hints = []
    for r in ("0", "1", "2", "3"):
        page.click(f"#ranges .chip[data-r='{r}']")
        hints.append(page.inner_text("#cnt-hint"))
    ok(hints == ["可選 1～48 題", "可選 1～16 題", "可選 1～16 題", "可選 1～16 題"], f"首頁題數提示跟著範圍變（{hints}）")
    page.click("#ranges .chip[data-r='0']")
    page.goto((WEB / "index.html").as_uri())
    page.click("#about-link")
    a = page.locator("#a-feedback")
    ok(a.count() == 1 and a.get_attribute("href") == FEEDBACK and a.get_attribute("target") == "_blank"
       and "noopener" in (a.get_attribute("rel") or ""), "關於頁：意見回饋連結正確（新分頁開啟）")
    txt = page.inner_text("#v-about")
    ok("意見回饋" in txt and "GoatCounter" in txt and "不使用 cookie" in txt and "MIT" in txt, "關於頁：意見回饋、使用統計、MIT 說明")
    ok(not errs, "本機檔案：無 JS 錯誤" + (f"：{errs[:2]}" if errs else ""))
    ctx.close()

    # ---- 正式網址（攔截）：載入統計並送出事件 ----
    ctx = br.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    outside = []
    ctx.route("https://eflychan.github.io/**", serve)
    ctx.route("https://gc.zgo.at/count.js", lambda r: r.fulfill(status=200, body=STUB, headers={"content-type": "text/javascript"}))
    ctx.route("**/*goatcounter.com/**", lambda r: (outside.append(r.request.url), r.abort()))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto("https://eflychan.github.io/wumenguan/")
    page.wait_for_function("!!(window.goatcounter && window.goatcounter.count)", timeout=5000)
    ok(page.evaluate("STATS_ON") is True, "正式網址：STATS_ON 為 true")
    sc = page.locator("script[data-goatcounter]")
    ok(sc.count() == 1 and sc.get_attribute("data-goatcounter") == "https://eflychan.goatcounter.com/count"
       and sc.get_attribute("src") == "https://gc.zgo.at/count.js", "正式網址：載入 GoatCounter，站名 eflychan")

    for g in ("locate", "who", "verse"):
        page.click(f".game[data-g='{g}']"); page.evaluate("setCount(1)"); page.click("#start")
        answer(page)
        page.click("#q-bh summary")              # 看白話
        page.click("#next")                      # 結果頁
        page.click("#to-home")
    page.click("#read-link"); page.click("#read-list button[data-n='3']")
    if page.get_attribute("#bh-tg", "aria-pressed") == "true":
        page.click("#bh-tg")
    page.click("#bh-tg")                         # 原文頁打開白話
    page.click("#back")
    page.click(".game[data-g='who']"); page.evaluate("setCount(1)"); page.click("#start")
    answer(page); page.click("#q-bh summary"); page.click("#q-bh-body .bhlink")   # 整則白話
    ev = page.evaluate("window.__ev || []")
    want = ["zen/play/locate", "zen/baihua/quiz", "zen/finish/locate", "zen/play/who", "zen/finish/who",
            "zen/play/verse", "zen/finish/verse", "zen/baihua/read", "zen/baihua/full"]
    ok(all(w in ev for w in want), "正式網址：各事件都送出" + (f"（缺 {[w for w in want if w not in ev]}）" if not all(w in ev for w in want) else ""))
    ok(ev.count("zen/play/locate") == 1 and ev.count("zen/finish/locate") == 1 and ev.count("zen/baihua/quiz") == 4,
       f"正式網址：事件次數正確（{ev}）")
    ok(all(e.startswith("zen/") for e in ev), "正式網址：事件名稱皆有 zen/ 前綴")
    ok(not outside, "正式網址：測試未對外送出")
    ok(not errs, "正式網址：無 JS 錯誤" + (f"：{errs[:2]}" if errs else ""))
    ctx.close()
    br.close()

print(f"t_stats: {len(results) - len(fails)}/{len(results)} 通過")
for f in fails:
    print("  失敗：", f)
sys.exit(1 if fails else 0)
