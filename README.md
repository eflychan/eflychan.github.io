# 禪學公案遊戲（zen-koan-game）

一本公案書＝一個小遊戲模組。第一個模組：《無門關》48 則。

網站：https://eflychan.github.io/（首頁，只列本站軟體；D-080）
- 無門關：https://eflychan.github.io/wumenguan/

## 原文來源與授權
公案原文取自 CBETA 電子佛典《無門關》（大正新脩大藏經 T48n2005），
原檔見 `data/source/T48n2005.xml`（保留 CBETA 原檔標頭）。
CBETA 授權：Available for non-commercial use when distributed with this header intact.
本專案為免費、非商業用途。

## 授權
各部分授權不同，見 `LICENSE`：程式碼 MIT；公案原文 CBETA 非商業；白話解說、公案內情題庫、公案圖僅限非商業並註明出處；古畫故宮 CC BY 4.0；字型 Hanazono／OFL。

## 意見回饋與使用統計
- 意見回饋：Google 表單 https://forms.gle/qURm77PjSyF1qQen7 （關於頁連結）
- 使用統計：GoatCounter（站名 eflychan，https://eflychan.goatcounter.com）。只在 eflychan.github.io 載入（首頁只記開啟次數）；事件：zen/play/〈遊戲〉、zen/finish/〈遊戲〉、zen/baihua/read、zen/baihua/quiz、zen/baihua/full。測試：`python3 tests/t_stats.py web`

## 最高原則
公案原文一律由程式從 CBETA 原文檔取出，不憑記憶撰寫。

## 重建與核對
```
python3 -I tools/extract_wumenguan.py data/source/T48n2005.xml data/wumenguan.json
python3 -I tools/build_masters.py data/wumenguan.json data/masters_wumenguan.json
python3 -I tools/verify.py data/wumenguan.json data/masters_wumenguan.json data/aliases_wumenguan.json
python3 -I tools/build_web.py          # 產生 web/index.html（單一檔案，資料與罕見字字型內嵌）
python3 tests/t_play.py web/index.html # 瀏覽器測試
```

罕見字字型（web/fonts/）：`tools/build_rare_font.py` 從花園明朝（npm 套件 @vp-tw/cjk-web-fonts-hanamin）
取出原文用到的 BMP 外漢字；Hanazono Font License／SIL OFL-1.1，見 web/fonts/LICENSE-HanaMin.txt。

## 古圖（v0.9 全頁背景）
`python3 -I tools/build_art.py <原圖資料夾>` 由故宮 Open Data 原圖產生 `web/img/bg-*.webp`（整幅畫，只去裱邊）（原圖不放入 repo；裁切框記在腳本中）。部署時 gh-pages 需同時放入 `web/img/`。

## App（PWA，v0.11）
`web/manifest.webmanifest`、`web/sw.template.js`（build_web.py 產生 `web/sw.js`，版本＝網頁、manifest、圖示、背景圖的雜湊）、`web/icons/`（`python3 -I tools/make_icons.py <原圖資料夾>` 由丁雲鵬〈畫達摩〉頭像局部產生）。只在獨立網址（GitHub Pages）啟用；claude.ai 試玩頁在框架中不啟用。
部署時 gh-pages 需放入：index.html、sw.js、manifest.webmanifest、icons/、img/、case_art/、.nojekyll。

## 公案圖（v0.14，規格 v2.0）
48 則各一張 AI 示意圖（ChatGPT 生成）。`python3 -I tools/build_case_art.py <原圖資料夾>` 讀 001.png～048.png（1536×1024），
核對 MD5 與 `data/case_art/case_art.json` 一致後，置中裁成 4:3、把偏高的飽和度統一降到 72、輸出 `web/case_art/case-NN-s.webp`（640×480）與 `case-NN-l.webp`（1200×900）。
原圖每張約 3MB，不放入 repo；清單檔記每張原圖的 MD5 與替代文字。網頁只在原文頁（標題下方）與作答後「看圖」顯示，作答前一律不顯示。
Service Worker 不預先快取公案圖，看過哪張才快取哪張。部署時 gh-pages 需另放入 `case_art/`。測試：`python3 tests/t_case_art.py web`

## 部署（gh-pages 結構，D-080）
```
python3 -I tools/stage_pages.py <空資料夾>   # 組出要部署的檔案樹
```
- `/index.html` ← `site/index.html`（網站首頁；新增軟體時加一張卡片；不是 App）
- `/wumenguan/` ← `web/` 的 index.html、sw.js、manifest.webmanifest、icons/、img/、case_art/（遊戲內一律相對路徑）
- `/.nojekyll`
- 測試：`python3 tests/t_site.py`
