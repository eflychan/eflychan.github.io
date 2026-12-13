# 測試

```
python3 -I tools/verify.py data/wumenguan.json data/masters_wumenguan.json data/aliases_wumenguan.json
python3 -I tools/build_web.py
python3 tests/t_play.py web/index.html [截圖資料夾]
```

t_play.py：手機 390px、桌面 1200px 各玩三種遊戲一回合；中途結束；關於頁；無橫向溢出；
無 JS 錯誤；罕見字字型載入；出題邏輯 3 遊戲 × 4 範圍 × 60 回合（範圍、四個不同選項、正解唯一、
同人不同題、題目與原文一致）；頁首依序為白話、原文、設定、關於，「設定」選單（音效、音樂、安裝）的開關、Esc、點外面關閉（AG）。

## t_art.py（v0.9 古圖背景；D-066 起全部畫面都有背景，每換一個畫面換一張）
`python3 tests/t_art.py web/index.html` — 「禪師是誰」長題截取（≤80 字、顯示……、展開為全文）、首頁與結果頁全頁淡化背景（答題、原文、關於不顯示）、直式用直幅畫／橫式用橫幅畫、轉向換圖、背景圖載入、圖說、關於頁故宮出處逐字、出處連結、390／1200px 無橫向溢出、無 JS 錯誤。

## t_music.py（v0.11 古箏風背景音樂）
`python3 tests/t_music.py web/index.html` — 預設關閉、開關與記住設定、開啟後持續排程撥弦音、關閉後停止、樂句音高皆在 D 宮五聲（含按音）、重新載入後需點畫面才開始、切到背景暫停／回來續播、開關在頁首「設定」選單內、390px 頁首不換行不溢出、無 JS 錯誤。

## t_pwa.py（v0.11 PWA）
`python3 tests/t_pwa.py web` — 以本機 http 伺服器提供 web/：manifest 無誤、可安裝、Service Worker 接管與快取（含圖示、背景圖）、安裝按鈕在「設定」選單內、按下後選單關閉並顯示說明、離線重新載入／出題／背景圖、框架內不啟用、已安裝不顯示安裝按鈕。

## t_baihua.py（v0.12 白話，規格 v1.7）
`python3 tests/t_baihua.py web/index.html [截圖資料夾]` — 原文頁「白話」開關（預設收起、記住、#case-N-baihua 強制展開不改設定）；48 則逐段對照的原文與白話、註釋、讀法提示、「解讀」「待考」標籤與資料一致；全部 211 題作答後「看白話」的句段與註釋對應；連到整則白話並返回同一題；首頁「白話」開／關控制作答中與錯題回顧的「看白話」；關於頁說明；罕見字；390／1200px 無橫向溢出；無 JS 錯誤。

## t_stats.py（意見回饋與匿名統計，Q37、Q38）
`python3 tests/t_stats.py web` — LICENSE 與字型授權檔存在；本機檔案不載入 GoatCounter、不送事件；以 Playwright 攔截正式網址 eflychan.github.io/wumenguan/（改由本機 web/ 提供、count.js 換成假計數器）核對站名與事件 zen/play/*、zen/finish/*、zen/baihua/read|quiz|full；關於頁意見回饋連結、使用統計與 MIT 說明；無 JS 錯誤、不對外送出。

## t_inside.py（v0.13 公案內情，規格 v1.9）
`python3 tests/t_inside.py web/index.html [截圖資料夾]` — 首頁四鈕兩列；選類畫面八類、本局題數、兩欄、免責標示、素色、返回；每局抽一半、同局不重複、都屬該類、選項是題庫的四個且正解判定正確、正解位置隨機（8 類 × 200 局）；作答後一定顯示知識補充、對應單一則時有原文連結（不顯示翻頁、返回同一題）、不出現展開原文與看白話、頁首白話開關隱藏；結果頁得分、無最佳分數與錯題回顧、換一類／再玩這一類、三按鈕不換行；中途結束；不寫入 localStorage；統計事件 play／finish/inside-〈類別〉；回到原文遊戲一切照舊；關於頁說明；題庫罕見字可顯示；360／390／1200px 無橫向溢出；無 JS 錯誤。

## t_case_art.py（v0.14 公案圖，規格 v2.0）
`python3 tests/t_case_art.py web [截圖資料夾]` — 以本機 http 伺服器提供 web/：四種遊戲作答前沒有公案圖；作答後「看圖」（公案內情只在對應單一一則的題目），打開才載入、替代文字與「AI 示意圖」、圖屬於該則、不受「白話」開關影響、不送統計事件；結果頁與錯題回顧沒有圖；原文頁 48 則（白話關／開）圖在標題正下方、本則上方、內寬 56%、最寬 360px、置中 4:3，放大圖至少 2 倍寬；點圖放大（1200px 大圖、「點一下關閉」）、點擊與 Esc 關閉；關於頁說明；圖載入失敗時原文頁與看圖都不顯示；Service Worker 不預先快取公案圖、看過才快取、離線時看過的顯示、沒看過的隱藏；360／390／1200px 無橫向溢出；無 JS 錯誤。

## t_site.py（網站首頁與部署檔案樹，D-080）
`python3 tests/t_site.py` — tools/stage_pages.py 組出的檔案樹（根目錄首頁、.nojekyll、/wumenguan/ 與 web/ 逐檔相同）；首頁只列本站軟體、noindex、不是 App；遊戲 manifest 範圍解析為 /wumenguan/；要部署的檔案與 README、LICENSE、site/、web 模板、tools/ 不含另一網站或舊帳號字樣、GoatCounter 只用 eflychan；320／390／768／1200px 首頁不溢出、只在正式網址載入統計、點卡片進入遊戲；截圖 tests/out/site_home_*.png。
