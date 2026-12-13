"""組出要部署到 gh-pages 的檔案樹（禪學 D-080；共用/上線管理規範 v1.1）。

網站 https://eflychan.github.io/：
  /index.html         ← site/index.html（網站首頁，只列本站軟體，不是 App）
  /wumenguan/         ← web/ 的 index.html、sw.js、manifest.webmanifest、icons/、img/、case_art/
  /.nojekyll
用法：python3 -I tools/stage_pages.py <輸出資料夾>   （輸出資料夾須不存在或為空；不含 .git）
部署時把 gh-pages 的內容換成輸出資料夾的內容，逐檔 cmp 核對。
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME = "wumenguan"
FILES = ["index.html", "sw.js", "manifest.webmanifest"]
DIRS = ["icons", "img", "case_art"]

out = Path(sys.argv[1])
if out.exists() and any(p.name != ".git" for p in out.iterdir()):
    sys.exit(f"{out} 不是空的")
out.mkdir(parents=True, exist_ok=True)
shutil.copyfile(ROOT / "site" / "index.html", out / "index.html")
g = out / GAME
g.mkdir()
for f in FILES:
    shutil.copyfile(ROOT / "web" / f, g / f)
for d in DIRS:
    shutil.copytree(ROOT / "web" / d, g / d)
(out / ".nojekyll").write_text("")
n = sum(1 for p in out.rglob("*") if p.is_file() and ".git" not in p.parts)
print(f"stage_pages: {n} 個檔案 → {out}（首頁＋/{GAME}/）")
