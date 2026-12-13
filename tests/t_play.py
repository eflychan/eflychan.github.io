#!/usr/bin/env python3
"""瀏覽器測試：三種遊戲 × 手機 390px／桌面 1200px，完整玩一回合；並大量檢查出題邏輯。

用法：python3 tests/t_play.py web/index.html [截圖資料夾]
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

page_path = Path(sys.argv[1]).resolve()
shots = Path(sys.argv[2]) if len(sys.argv) > 2 else None
if shots:
    shots.mkdir(parents=True, exist_ok=True)
results, fails = [], []


def ok(cond, msg):
    results.append(msg)
    if not cond:
        fails.append(msg)


LOGIC = """() => {
  count = 10; const errs = []; const byNo = Object.fromEntries(DATA.cases.map(c=>[c.no,c]));
  for (const g of ["locate","who","verse"]) for (let r=0; r<RANGES.length; r++) for (let t=0; t<60; t++) {
    pick = {game:g, range:r}; startRound();
    const [lo,hi] = RANGES[r];
    if (round.qs.length !== 10) errs.push(`${g}/${r}: 題數 ${round.qs.length}`);
    if (new Set(round.qs.map(q=>q.no)).size !== round.qs.length) errs.push(`${g}/${r}: 同一則出現兩次`);
    for (const q of round.qs) {
      if (q.no < lo || q.no > hi) errs.push(`${g}/${r}: 超出範圍 ${q.no}`);
      const vals = q.options.map(o=>o.value);
      if (vals.length !== 3 || new Set(vals).size !== 3) errs.push(`${g}: 選項不是三個不同值`);
      if (vals.filter(v=>v===q.correct).length !== 1) errs.push(`${g}: 正解不在選項中`);
      if (g === "who") {
        for (const grp of DATA.aliases) if (vals.filter(v=>grp.includes(v)).length > 1) errs.push(`who: 同人同題 ${vals}`);
        const c = byNo[q.no].case;
        const rest = q.text.slice(q.correct.length);  // 長題只取開頭幾句（D-030）：須為原文開頭；未截斷時須等於全文
        if (!c.startsWith(q.correct) || !c.slice(q.correct.length).startsWith(rest) || (!q.cut && q.correct.length + rest.length !== c.length) || q.text.length > 80) errs.push(`who ${q.no}: 正解與原文不符`);
      } else {
        const src = g === "verse" ? byNo[q.no].verse : byNo[q.no].case;
        if (g === "verse" && q.text !== src) errs.push(`verse ${q.no}: 頌與原文不符`);
        if (g === "locate" && q.masked) { round.i = round.qs.indexOf(q); renderQ(); if (!document.getElementById("q-ask").textContent.includes("遮住的標題字")) errs.push(`locate ${q.no}: 遮字題缺說明`); }
        if (g === "locate" && !q.masked && !src.includes(q.text)) errs.push(`locate ${q.no}: 句子不在本則`);
      }
      { let st=[]; for (const ch of q.text) { if ("「『".includes(ch)) st.push(ch); else if ("」』".includes(ch)) { if (st.pop() !== (ch==="」"?"「":"『")) { errs.push(`${g} ${q.no}: 引號不成對`); break; } } }
        if (st.length) errs.push(`${g} ${q.no}: 引號不成對`);
      }
    }
  }
  show("home"); return errs;
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h, tag in [(390, 844, "手機390"), (1200, 900, "桌面1200")]:
        pg = b.new_page(viewport={"width": w, "height": h})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
        pg.goto(page_path.as_uri())
        order = pg.evaluate("[...document.querySelectorAll('header nav > *')].filter(e => e.offsetParent).map(e => e.id)")
        ok(order == ["bhq", "read-link", "set", "about-link"], f"{tag} 首頁頁首依序為白話、原文、設定、關於 {order}")
        ok(pg.title() == "禪學公案遊戲｜無門關", f"{tag} 標題")
        ok(pg.locator('meta[name="robots"][content="noindex"]').count() == 1, f"{tag} noindex")
        ok(pg.is_disabled("#start"), f"{tag} 未選遊戲時不能開始")
        ys = pg.evaluate("[...document.querySelectorAll('.game')].map(b=>Math.round(b.getBoundingClientRect().top))")
        ok(len(ys) == 4 and ys[0] == ys[1] and ys[2] == ys[3] and ys[2] > ys[0], f"{tag} 四種遊戲按鈕兩列、每列兩個（規格 v1.9） {ys}")
        for g, gname in [("locate", "公案定位"), ("who", "禪師是誰"), ("verse", "頌與本則配對")]:
            pg.click("#home-link")
            pg.click(f'.game[data-g="{g}"]')
            pg.click('.chip[data-r="1"]')
            pg.click("#start")
            ok(pg.is_visible("#v-quiz"), f"{tag} {gname} 進入作答")
            ok(pg.locator(".opt").count() == 3, f"{tag} {gname} 三個選項")
            ok(not pg.is_visible("#read-link") and not pg.is_visible("#about-link"), f"{tag} {gname} 答題時不顯示原文、關於")
            for i in range(10):
                pg.click(".opt >> nth=0" if i % 2 else ".opt >> nth=1")
                ok(pg.is_visible("#q-src"), f"{tag} {gname} 第{i+1}題可展開原文")
                if i == 0 and shots:
                    pg.click("#q-src summary")
                    pg.screenshot(path=str(shots / f"{tag}_{g}_q1.png"), full_page=True)
                pg.click("#next")
            ok(pg.is_visible("#v-result"), f"{tag} {gname} 顯示結果")
            score = pg.inner_text("#r-score")
            ok(score.endswith("/ 100"), f"{tag} {gname} 滿分 100（{score}）")
            if shots and g == "who":
                pg.screenshot(path=str(shots / f"{tag}_result.png"), full_page=True)
        # 中途結束
        pg.click("#again"); pg.click(".opt >> nth=0"); pg.click("#quit")
        ok(pg.inner_text("#r-score") == pg.inner_text("#r-score") and pg.inner_text("#r-score").endswith("/ 10"), f"{tag} 中途結束只計已答題")
        # 原文閱讀
        pg.click("#read-link")
        ok(pg.locator("#read-list button").count() == 48, f"{tag} 原文目錄 48 則")
        pg.click('#read-list button[data-n="40"]')
        ok("第40則" in pg.inner_text("#read-body") and pg.evaluate("location.hash") == "#case-40", f"{tag} 點選第40則並更新網址")
        pg.click("#read-next")
        ok("第41則" in pg.inner_text("#read-body"), f"{tag} 下一則")
        pg.click("#back")
        ok(pg.is_visible("#v-result") and pg.evaluate("location.hash") == "", f"{tag} 原文頁「返回」回到前一畫面並清除網址標記")
        pg.click("#read-link")
        ok(pg.is_visible("#back"), f"{tag} 原文目錄有「返回」")
        bb = pg.locator("#back").bounding_box()
        ok(bb["x"] + bb["width"] > min(w, 720 + (w - 720) / 2) - 40 and bb["y"] < 60, f"{tag} 返回鈕在右上方 {bb}")
        pg.click("#back")
        pg2 = b.new_page(viewport={"width": w, "height": h})
        pg2.goto(page_path.as_uri() + "#case-40")
        ok(pg2.is_visible("#read-body") and "趯倒淨瓶" in pg2.inner_text("#read-body"), f"{tag} 網址 #case-40 直接開第40則")
        if shots:
            pg2.screenshot(path=str(shots / f"{tag}_case40.png"), full_page=True)
        pg2.close()
        # 題數設定與音效開關
        pg.click("#home-link")
        pg.click('.game[data-g="verse"]'); pg.click('.chip[data-r="0"]')
        for _ in range(5):
            pg.click("#cnt-minus")
        ok(pg.inner_text("#cnt") == "5", f"{tag} 題數可調為 5")
        pg.click('.chip[data-r="2"]')
        for _ in range(20):
            pg.click("#cnt-plus") if pg.is_enabled("#cnt-plus") else None
        ok(pg.inner_text("#cnt") == "16", f"{tag} 題數上限為範圍則數 16")
        for _ in range(11):
            pg.click("#cnt-minus")
        pg.click("#start")
        for i in range(5):
            pg.click(".opt >> nth=0"); pg.click("#next")
        ok(pg.inner_text("#r-score").endswith("/ 50"), f"{tag} 5 題回合滿分 50")
        a = lambda: (pg.get_attribute("#snd", "aria-pressed"), pg.get_attribute("#snd", "aria-label"))
        # 頁首「設定」選單（AG）：音效、音樂、安裝收在選單內
        ok(not pg.is_visible("#snd") and not pg.is_visible("#mus") and pg.is_visible("#set"), f"{tag} 結果頁頁首有設定、音效音樂收在選單")
        pg.click("#set"); ok(pg.is_visible("#setmenu") and pg.get_attribute("#set", "aria-expanded") == "true", f"{tag} 點設定打開選單")
        t0 = a(); pg.click("#snd"); t1 = a(); pg.click("#snd")
        ok(t0 == ("true", "音效：開") and t1 == ("false", "音效：關") and a() == t0, f"{tag} 音效開關")
        ok(pg.is_visible("#setmenu"), f"{tag} 切換音效後選單不關")
        pg.keyboard.press("Escape"); ok(not pg.is_visible("#setmenu") and pg.get_attribute("#set", "aria-expanded") == "false", f"{tag} Esc 關閉選單")
        pg.click("#set"); pg.mouse.click(5, h - 5); ok(not pg.is_visible("#setmenu"), f"{tag} 點選單外關閉")
        pg.click("#set"); pg.click("#set"); ok(not pg.is_visible("#setmenu"), f"{tag} 再點設定關閉")
        pg.click("#set")
        pg.click("#to-home")
        # 關於頁
        pg.click("#about-link")
        about = pg.inner_text("#v-about")
        ok("T48n2005" in about and "non-commercial" in about and "CBETA" in about, f"{tag} 關於頁有來源與授權")
        if shots:
            pg.screenshot(path=str(shots / f"{tag}_about.png"), full_page=True)
        pg.click("#back")
        overflow = pg.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        ok(not overflow, f"{tag} 無橫向溢出")
        rare = pg.evaluate("""async () => { const chars = DATA.rareChars.split("、");
            await Promise.all(chars.map(ch => document.fonts.load('20px ZKRare', ch)));
            return chars.filter(ch => !document.fonts.check('20px ZKRare', ch)); }""")
        ok(not rare and pg.evaluate("[...document.fonts].filter(f=>f.family.includes('ZKRare')&&f.status==='loaded').length") == 5,
           f"{tag} 罕見字字型 5 個子集已載入 {rare}")
        if w == 390:
            errs = pg.evaluate(LOGIC)
            ok(not errs, f"出題邏輯 3 遊戲 × 4 範圍 × 60 回合（{len(errs)} 項錯誤：{errs[:3]}）")
        ok(not errors, f"{tag} 無 JS 錯誤 {errors[:2]}")
        pg.close()
    b.close()

print(f"t_play: {len(results) - len(fails)}/{len(results)} 通過")
for f in fails:
    print("  失敗：", f)
sys.exit(1 if fails else 0)
