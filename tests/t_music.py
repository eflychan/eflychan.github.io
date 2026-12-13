"""古箏風背景音樂與頁首開關測試（v0.11，D-032）：用法 python3 tests/t_music.py web/index.html
檢查：預設關閉；開關切換與記住設定；開啟後確實排程撥弦音（計數合成振盪器）；關閉後停止排程；
樂句所有音皆在 D 宮五聲（D E F♯ A B）、按音後仍在五聲內；已開啟者重新載入後第一次點畫面才開始；
切到背景暫停、回來續播；390px 頁首不溢出；答題頁仍有音效與音樂開關；無 JS 錯誤。"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = Path(sys.argv[1]).resolve().as_uri()
n = 0; fails = []
def check(ok, msg):
    global n; n += 1
    if not ok: fails.append(msg)

COUNT = """(() => { window.__osc = 0; const C = window.AudioContext || window.webkitAudioContext;
  const o = C.prototype.createOscillator; C.prototype.createOscillator = function(){ window.__osc++; return o.call(this); }; })();"""
with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}); ctx.add_init_script(COUNT)
    errs = []
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(300)
    def mus():   # 音樂開關收在頁首「設定」選單內（AG）
        if not pg.is_visible("#mus"): pg.click("#set")
        pg.click("#mus")
    check(pg.get_attribute("#mus", "aria-pressed") == "false", "音樂預設應為關")
    check(not pg.evaluate("music.running"), "預設不應播放")
    check(not pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "390px 頁首溢出")
    hb = pg.eval_on_selector("header", "h => h.getBoundingClientRect().height")
    check(hb < 50, f"390px 頁首換行（高 {hb}）")
    # 樂句音高
    bad = pg.evaluate("""(() => { const ok = new Set([2,4,6,9,11]), bad = [];
      for(let r = 0; r < 400; r++) for(const e of music._phrase()){ if(e[1] == null) continue;
        const pc = e[1] % 12; if(!ok.has(pc)) bad.push(e[1]); if(e[4] && !ok.has((e[1] + e[4]) % 12)) bad.push('bend' + e[1]);
        if(!(e[3] > 0) || !(e[0] >= 0)) bad.push('dur'); }
      return bad.slice(0, 5); })()""")
    check(not bad, f"樂句有不在五聲內的音或錯誤長度：{bad}")
    # 開啟
    mus(); pg.wait_for_timeout(200)
    check(pg.get_attribute("#mus", "aria-pressed") == "true" and pg.get_attribute("#mus", "aria-label") == "古箏音樂：開", "開關狀態未變")
    check(pg.evaluate("localStorage.getItem('zk-music')") == "1", "未記住開啟")
    o0 = pg.evaluate("__osc"); pg.wait_for_timeout(6000); o1 = pg.evaluate("__osc")
    check(pg.evaluate("music.running") and o1 - o0 >= 10, f"開啟後未持續發聲（6 秒內新增振盪器 {o1 - o0}）")
    check(pg.evaluate("actx && actx.state") == "running", "AudioContext 未執行")
    # 進入答題，音樂繼續；頁首仍有開關
    pg.click(".game[data-g=verse]"); pg.click("#start"); pg.wait_for_timeout(300)
    check(pg.is_visible("#set") and not pg.is_visible("#snd"), "答題頁頁首應有設定")
    pg.click("#set")
    check(pg.is_visible("#snd") and pg.is_visible("#mus") and not pg.is_visible("#inst"), "答題頁設定選單內容不對")
    pg.keyboard.press("Escape")
    check(pg.evaluate("music.running"), "答題時音樂中斷")
    # 背景暫停
    pg.evaluate("Object.defineProperty(document, 'hidden', {configurable:true, get:() => true}); document.dispatchEvent(new Event('visibilitychange'))")
    check(not pg.evaluate("music.running"), "切到背景未暫停")
    pg.evaluate("Object.defineProperty(document, 'hidden', {configurable:true, get:() => false}); document.dispatchEvent(new Event('visibilitychange'))")
    check(pg.evaluate("music.running"), "回到前景未續播")
    # 關閉
    mus(); pg.wait_for_timeout(1500)
    o2 = pg.evaluate("__osc"); pg.wait_for_timeout(3000); o3 = pg.evaluate("__osc")
    check(not pg.evaluate("music.running") and o3 == o2, f"關閉後仍在發聲（{o3 - o2}）")
    check(pg.evaluate("localStorage.getItem('zk-music')") == "0", "未記住關閉")
    # 已開啟者重新載入：點畫面前不播，點一下後開始
    pg.evaluate("localStorage.setItem('zk-music','1')"); pg.reload(); pg.wait_for_timeout(500)
    check(pg.get_attribute("#mus", "aria-pressed") == "true", "重新載入後開關未保持開")
    check(not pg.evaluate("music.running"), "未點畫面就開始播放")
    pg.mouse.click(200, 700); pg.wait_for_timeout(400)
    check(pg.evaluate("music.running"), "點畫面後未開始播放")
    check(not errs, f"JS 錯誤：{errs}")
print(f"t_music: {n - len(fails)}/{n} 通過")
for f in fails: print("  ✗", f)
sys.exit(1 if fails else 0)
