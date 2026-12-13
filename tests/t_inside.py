#!/usr/bin/env python3
"""瀏覽器測試：第四種遊戲「公案內情」（規格 v1.9 §6B；D-060～D-064）。

用法：python3 tests/t_inside.py web/index.html [截圖資料夾]
檢查：首頁四鈕兩列；選類畫面八類與本局題數；每局抽一半、同局不重複、都屬該類；選項順序隨機但判定正確；
作答後一定顯示知識補充、對應單一則時有原文連結（返回同一題）、不出現原文展開與看白話、頁首白話開關隱藏；
結果頁顯示得分、無錯題回顧、換一類／再玩這一類；不寫入 localStorage；統計事件；回到原文遊戲時一切照舊；
360／390／1200px 無橫向溢出；無 JS 錯誤。
"""
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

page_path = Path(sys.argv[1]).resolve()
shots = Path(sys.argv[2]) if len(sys.argv) > 2 else None
if shots:
    shots.mkdir(parents=True, exist_ok=True)
data = json.loads((page_path.parent.parent / "data" / "inside" / "inside_wumenguan.json").read_text(encoding="utf-8"))
byid = {x["id"]: x for x in data["items"]}
results, fails = [], []


def ok(cond, msg):
    results.append(msg)
    if not cond:
        fails.append(msg)


# 出題邏輯：每類 200 局
LOGIC = """() => {
  const errs = []; const posHits = {};
  for (const c of DATA.inside.cats) {
    const half = Math.floor(c.total / 2); const seenIds = new Set();
    for (let t = 0; t < 200; t++) {
      startInside(c.code);
      if (round.qs.length !== half) errs.push(`${c.code}: 題數 ${round.qs.length} ≠ ${half}`);
      const ids = round.qs.map(q => q.id);
      if (new Set(ids).size !== ids.length) errs.push(`${c.code}: 同局重複`);
      for (const q of round.qs) {
        seenIds.add(q.id);
        if (q.cat !== c.code) errs.push(`${q.id}: 不屬 ${c.code}`);
        const labels = q.options.map(o => o.label).slice().sort().join("|");
        if (labels !== q.o.slice().sort().join("|")) errs.push(`${q.id}: 選項不是題庫的四個`);
        const k = q.options.findIndex(o => o.value === q.correct);
        if (q.options[k].label !== q.o[q.a]) errs.push(`${q.id}: 正解對不上`);
        (posHits[q.id] = posHits[q.id] || new Set()).add(k);
      }
    }
    if (seenIds.size !== c.total) errs.push(`${c.code}: 200 局只出現 ${seenIds.size}/${c.total} 題`);
  }
  const fixed = Object.entries(posHits).filter(([id, s]) => s.size < 4).map(([id]) => id);
  if (fixed.length) errs.push(`正解位置未隨機：${fixed.slice(0, 5)}`);
  show("home"); return errs;
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h, tag in [(360, 760, "手機360"), (390, 844, "手機390"), (1200, 900, "桌面1200")]:
        pg = b.new_page(viewport={"width": w, "height": h})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
        pg.goto(page_path.as_uri())
        pg.evaluate("() => { window._ev = []; window.track = n => _ev.push(n); }")   # 攔截統計事件
        over = lambda: pg.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        ys = pg.evaluate("[...document.querySelectorAll('.game')].map(b=>Math.round(b.getBoundingClientRect().top))")
        names = pg.evaluate("[...document.querySelectorAll('.game b')].map(b=>b.textContent)")
        ok(names == ["公案定位", "禪師是誰", "頌與本則配對", "公案內情"] and ys[0] == ys[1] and ys[2] == ys[3] and ys[2] > ys[0],
           f"{tag} 首頁四鈕兩列 {names} {ys}")
        ok(not over(), f"{tag} 首頁無橫向溢出")
        lay = pg.evaluate("""(() => { const r = document.getElementById('ranges').getBoundingClientRect(), c = document.getElementById('cnt').getBoundingClientRect();
            return [c.left >= r.right, [...document.querySelectorAll('.chip')].every(x => x.scrollWidth <= x.clientWidth)]; })()""")
        ok(lay == [True, True], f"{tag} 每回合題數在範圍右邊、範圍按鈕文字不溢出 {lay}")
        if shots:
            pg.screenshot(path=str(shots / f"inside_{tag}_home.png"), full_page=True)
        ls0 = pg.evaluate("JSON.stringify(Object.assign({}, localStorage))")
        # ---- 選類畫面 ----
        pg.click('.game[data-g="inside"]')
        ok(pg.is_visible("#v-cats") and pg.is_disabled("#start"), f"{tag} 點「公案內情」直接進選類畫面")
        ok(pg.evaluate("document.body.classList.contains('art') && document.body.classList.contains('solid')"), f"{tag} 選類頁有古畫背景、卡片加深（D-066）")
        cats = pg.evaluate("[...document.querySelectorAll('.cat')].map(b=>[b.dataset.cat, b.querySelector('b').textContent, b.querySelector('small').textContent])")
        want = [(c["code"], c["name"], f"本局 {c['total'] // 2} 題（共 {c['total']} 題）") for c in data["cats"]]
        ok([tuple(x) for x in cats] == want, f"{tag} 八類與本局題數 {cats[:2]}")
        xs = pg.evaluate("[...document.querySelectorAll('.cat')].map(b=>Math.round(b.getBoundingClientRect().left))")
        ok(len(set(xs)) == 2, f"{tag} 選類兩欄 {sorted(set(xs))}")
        ok("由 AI 撰寫並經程式比對原典" in pg.inner_text("#i-note"), f"{tag} 選類頁免責標示")
        ok(pg.is_visible("#back") and not pg.is_visible("#read-link"), f"{tag} 選類頁有「← 返回」")
        ok(not over(), f"{tag} 選類頁無橫向溢出")
        if shots:
            pg.screenshot(path=str(shots / f"inside_{tag}_cats.png"), full_page=True)
        pg.click("#back")
        ok(pg.is_visible("#v-home"), f"{tag} 選類頁返回首頁")
        # ---- 玩一局（人物圖鑑 5 題）：單數題答對、雙數題答錯 ----
        pg.click('.game[data-g="inside"]'); pg.click('.cat[data-cat="people"]')
        ok(pg.is_visible("#v-quiz") and pg.inner_text("#q-game") == "人物圖鑑", f"{tag} 進入作答")
        qb = pg.evaluate("[...document.querySelectorAll('.qbar > *')].map(e=>Math.round(e.getBoundingClientRect().top))")
        ok(max(qb) - min(qb) < 12, f"{tag} 作答資訊列不換行 {qb}")
        ok(pg.locator(".opt").count() == 4 and pg.inner_text("#q-ask") == "本局 5 題", f"{tag} 四選一、顯示本局題數")
        pg.click("#set")
        ok(not pg.is_visible("#bhq") and pg.is_visible("#snd") and pg.is_visible("#mus"), f"{tag} 作答時頁首白話開關隱藏、設定選單內音效音樂照舊")
        pg.keyboard.press("Escape")
        expect = 0
        for i in range(5):
            q = pg.evaluate("(({id, correct, options}) => ({id, k: options.findIndex(o => o.value === correct)}))(round.qs[round.i])")
            item = byid[q["id"]]
            ok(pg.inner_text("#q-text") == item["q"], f"{tag} {q['id']} 題目與題庫相同")
            ok(not pg.is_visible("#q-kb") and not pg.is_visible("#q-read"), f"{tag} {q['id']} 作答前不顯示知識補充")
            pick = q["k"] if i % 2 == 0 else (q["k"] + 1) % 4
            pg.click(f".opt >> nth={pick}")
            expect += 10 if i % 2 == 0 else 0
            ok(pg.is_visible("#q-kb") and pg.inner_text("#q-kb-text") == item["n"], f"{tag} {q['id']} 作答後一定顯示知識補充")
            ok(not pg.is_visible("#q-src") and not pg.is_visible("#q-bh"), f"{tag} {q['id']} 不出現展開原文與看白話")
            fb = pg.inner_text("#q-fb")
            ok(fb.startswith("答對了") if i % 2 == 0 else ("正解：" + "ABCD"[q["k"]] + "　" + item["o"][item["a"]]) in fb, f"{tag} {q['id']} 對錯提示 {fb}")
            has_no = "no" in item
            ok(pg.is_visible("#q-read") == has_no, f"{tag} {q['id']} 原文連結 {'有' if has_no else '無'}")
            if has_no and i == 0:
                no = item["no"]
                ok(f"讀第{no}則" in pg.inner_text("#q-read"), f"{tag} 原文連結文字")
                if shots:
                    pg.screenshot(path=str(shots / f"inside_{tag}_answered.png"), full_page=True)
                pg.click("#q-read")
                ok(pg.is_visible("#v-read") and f"第{no}則" in pg.inner_text("#read-body") and not pg.is_visible("#read-nav"),
                   f"{tag} 打開第{no}則原文、不顯示翻頁")
                pg.click("#back")
                ok(pg.is_visible("#v-quiz") and pg.evaluate("round.i") == 0 and pg.is_visible("#q-kb") and pg.is_visible("#next"),
                   f"{tag} 返回同一題、回合不中斷")
            pg.click("#next")
        ok(pg.is_visible("#v-result"), f"{tag} 顯示結果")
        ok(pg.inner_text("#r-score") == f"{expect} / 50" and pg.inner_text("#r-game") == "公案內情｜人物圖鑑", f"{tag} 結果得分 {pg.inner_text('#r-score')}")
        ok("最佳" not in pg.inner_text("#r-msg") and not pg.is_visible("#r-review-card"), f"{tag} 無最佳分數、無錯題回顧")
        ok(pg.is_visible("#to-cats") and pg.inner_text("#again") == "再玩這一類" and not pg.is_visible("#bhq"), f"{tag} 結果頁按鈕")
        ok(not over(), f"{tag} 結果頁無橫向溢出")
        hs = pg.evaluate("['to-home','to-cats','again'].map(i=>Math.round(document.getElementById(i).getBoundingClientRect().height))")
        ok(len(set(hs)) == 1, f"{tag} 結果頁三個按鈕同高、不換行 {hs}")
        if shots:
            pg.screenshot(path=str(shots / f"inside_{tag}_result.png"), full_page=True)
        ok(pg.evaluate("JSON.stringify(Object.assign({}, localStorage))") == ls0, f"{tag} 公案內情不寫入 localStorage")
        # 再玩這一類、換一類、中途結束
        pg.click("#again")
        ok(pg.is_visible("#v-quiz") and pg.evaluate("round.cat") == "people" and pg.evaluate("round.i") == 0, f"{tag} 再玩這一類")
        pg.click(".opt >> nth=0"); pg.click("#quit")
        ok(pg.inner_text("#r-score").endswith("/ 10"), f"{tag} 中途結束只計已答題")
        pg.click("#to-cats")
        ok(pg.is_visible("#v-cats"), f"{tag} 換一類回選類畫面")
        pg.click('.cat[data-cat="trivia"]')
        ok(pg.inner_text("#q-ask") == "本局 10 題", f"{tag} 冷知識挑戰本局 10 題")
        for _ in range(10):
            pg.click(".opt >> nth=0"); pg.click("#next")
        ev = pg.evaluate("_ev")
        ok(ev == ["play/inside-people", "finish/inside-people", "play/inside-people", "play/inside-trivia", "finish/inside-trivia"],
           f"{tag} 統計事件（中途結束不送 finish） {ev}")
        # ---- 回到原文遊戲：一切照舊 ----
        pg.click("#to-home"); pg.click('.game[data-g="who"]'); pg.evaluate("setCount(2)"); pg.click("#start")
        ok(pg.locator(".opt").count() == 3 and pg.is_visible("#bhq"), f"{tag} 原文遊戲仍三選一、白話開關恢復")
        pg.click(".opt >> nth=0")
        ok(pg.is_visible("#q-src") and not pg.is_visible("#q-kb") and not pg.is_visible("#q-read"), f"{tag} 原文遊戲作答後不出現知識補充")
        pg.click("#next"); pg.click(".opt >> nth=0"); pg.click("#next")
        ok(not pg.is_visible("#to-cats") and pg.inner_text("#again") == "再玩一回", f"{tag} 原文遊戲結果頁按鈕照舊")
        pg.click("#about-link")
        about = pg.inner_text("#v-about")
        ok("公案內情" in about and "景德傳燈錄" in about and "不記錄錯題與分數" in about and "v1.1" in about, f"{tag} 關於頁公案內情說明")
        pg.click("#back")
        if w == 390:
            errs = pg.evaluate(LOGIC)
            ok(not errs, f"出題邏輯 8 類 × 200 局（{len(errs)} 項錯誤：{errs[:3]}）")
            nums = pg.evaluate("DATA.inside.items.filter(x => /第[0-9一二三四五六七八九十百]+則/.test(x.q)).map(x => x.id)")
            ok(not nums, f"題目不用則號（AB12） {nums}")
            # 罕見字：題庫用到的擴充區字都能以 ZKRare 顯示
            miss = pg.evaluate("""async () => { const t = JSON.stringify(DATA.inside); const chars = [...new Set([...t].filter(c => c.codePointAt(0) > 0xFFFF))];
                await Promise.all(chars.map(ch => document.fonts.load('20px ZKRare', ch))); return [chars.length, chars.filter(ch => !document.fonts.check('20px ZKRare', ch))]; }""")
            ok(miss[0] >= 1 and not miss[1], f"題庫罕見字可顯示 {miss}")
        ok(not errors, f"{tag} 無 JS 錯誤 {errors[:2]}")
        pg.close()
    b.close()

print(f"t_inside: {len(results) - len(fails)}/{len(results)} 通過")
for f in fails:
    print("  失敗：", f)
sys.exit(1 if fails else 0)
