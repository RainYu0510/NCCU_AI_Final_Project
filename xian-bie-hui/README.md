## 情境挑戰 v2
新版 24 題。執行 .venv/Scripts/python.exe preview.py 後開啟 http://127.0.0.1:5074/#learn 。可用 .venv/Scripts/python.exe -B -m tests.run_browser 隔離測試，需 Chrome 與 Node.js 可載入 playwright。詳見 docs/TRAINING.md。

# 先別匯！大學生防詐學長
政大 AI 課期末專案 — Codex 開發起始專案。

Phase 5 已接上查證、練習與進度介面。先依 [本機建置](data/README.md) 安裝與建立資料。執行 .venv/Scripts/python.exe preview.py 後開啟 http://127.0.0.1:5074/ 。預覽停用 OpenAI，進度另存於 instance/preview.sqlite。

## 開始
1. 在 Codex 開啟此資料夾（根目錄包含 AGENTS.md、.agents、.codex）。
2. 若尚未初始化 Git，可在根目錄執行 `git init`（打包不含 .git）。
3. 閱讀 docs/PROGRESS.md 及 docs/TASKS.md 確認驗收進度。
4. 每階段從 docs/TASKS.md 取得下一步。主 Agent 開發；Subagents 只審查。若本機 Codex 未載入專案自訂 agent，依 AGENTS.md 使用內建 subagent 並附指定審查指令。

## 本機骨架（Python 3.11+ 建議）
Windows PowerShell：
```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m unittest discover -s tests
.venv\Scripts\python.exe -m flask --app app:create_app run
```
macOS/Linux：
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m flask --app app:create_app run
```
開啟 http://127.0.0.1:5000/health 應回傳 JSON。這不是完成品。
無金鑰仍能使用本機檢查，風險判定會回 unknown。

參考 Codex 官方文件：
- https://developers.openai.com/codex/skills
- https://developers.openai.com/codex/subagents

## Phase 3 本機查證
若要啟用外部模型，在專案根目錄的 .env 設定 OPENAI_API_KEY 與 MODEL_NAME，重啟 Flask。模型名稱為候選，請依帳戶可用性調整。啟用後查證可能產生 API 費用，請勿輸入真實敏感資料。未設定時可離線驗證降級行為。
以 .venv/Scripts/python.exe -m flask --app app:create_app run 啟動，打開 http://127.0.0.1:5000/ ，同源主頁提供 session 與 CSRF。以下供本機瀏覽器開發者工具測試。
```js
const token = document.querySelector('meta[name="csrf-token"]').content
const response = await fetch('/api/verify', {
  method:'POST', headers:{'Content-Type':'application/json','X-CSRF-Token':token},
  body:JSON.stringify({text:'假客服要求立即轉帳',payment_status:'not_paid'})
})
console.log(await response.json())
```
此版本限本機單一程序。公開部署前需設定持久 SECRET_KEY、HTTPS、Secure cookie 和可信主機。

## Phase 4 本機訓練
使用同一首頁與 CSRF 標頭，依 docs/API_SPEC.md 呼叫 start、answer、progress。題庫核對表見 [八題審核表](docs/TRAINING.md)。執行 .venv/Scripts/python.exe -B -m unittest discover -s tests -p test_training.py 只使用暫存資料庫與模擬教練。請勿發布 instance 資料夾，內含本機簽章金鑰和匿名進度。


## 介面測試
先啟動 preview.py。測試環境需 Node.js、playwright 模組與 Chrome。執行 node tests/browser.cjs，使用全新瀏覽器情境，在 data/raw 產生截圖。每輪使用 12 次本機 POST，連續測試間隔至少 60 秒，避免觸發每分鐘 20 次的 IP 限制。

## 本機 AI 版
雙擊 start-live.cmd，或執行 .venv/Scripts/python.exe live.py。開啟 http://127.0.0.1:5075/ ，保持命令視窗開啟。讀取 .env，查證與教練可能產生費用。5074 仍是離線預覽。兩模式進度獨立。本機提示不代表模型結論。
