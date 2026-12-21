# 先別匯！大學生防詐學長

大學生收到租屋、求職或購票訊息時，可以查證可疑要求，也能透過情境題練習判斷並回顧錯題。

## 快速開始

首次使用請先依 [資料建置說明](data/README.md) 安裝依賴並建立本機索引。以下指令從專案根目錄執行。

| 用途 | Windows 啟動方式 | 網址 |
| --- | --- | --- |
| 離線預覽 | `.venv/Scripts/python.exe preview.py` | http://127.0.0.1:5074/ |
| AI 查證與教練 | 雙擊 `start-live.cmd` | http://127.0.0.1:5075/ |

兩種模式分開儲存進度。AI 版需設定本機 `.env`，呼叫模型可能產生費用。請勿分享金鑰、個人資料庫或整份工作目錄。

## 情境挑戰 v2
新版 24 題。執行 .venv/Scripts/python.exe preview.py 後開啟 http://127.0.0.1:5074/#learn 。可用 .venv/Scripts/python.exe -B -m tests.run_browser 隔離測試，需 Chrome 與 Node.js 可載入 playwright。詳見 docs/TRAINING.md。

## 專案導覽

- 網站程式在 `app/`，測試在 `tests/`。
- [實驗說明](experiments/README.md) · [第一輪比較](experiments/report.html) · [第二輪比較](experiments/phase65.html)
- [系統架構](docs/ARCHITECTURE.md) · [驗收紀錄](docs/ACCEPTANCE.md) · [開發進度](docs/PROGRESS.md)
- 完整工作區的 `submission/` 放簡報與繳交資料，原始碼壓縮包不含此目錄。

## 開發環境與測試（建議 Python 3.11 以上）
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
開啟 http://127.0.0.1:5000/health 應回傳 JSON。
無金鑰仍能使用本機檢查，風險判定會回 unknown。

## 本機查證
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

## 本機訓練
使用同一首頁與 CSRF 標頭，依 docs/API_SPEC.md 呼叫 start、answer、progress。題庫核對表見 [八題審核表](docs/TRAINING.md)。執行 .venv/Scripts/python.exe -B -m unittest discover -s tests -p test_training.py 只使用暫存資料庫與模擬教練。請勿發布 instance 資料夾，內含本機簽章金鑰和匿名進度。


## 介面測試
先啟動 preview.py。測試環境需 Node.js、playwright 模組與 Chrome。執行 node tests/browser.cjs，使用全新瀏覽器情境，在 data/raw 產生截圖。每輪使用 12 次本機 POST，連續測試間隔至少 60 秒，避免觸發每分鐘 20 次的 IP 限制。


## Cloudflare Tunnel 展示版

在專案根目錄執行 `.venv/Scripts/python.exe tunnel.py demo.example.org`，將範例換成實際網域。Cloudflare Tunnel 的公開主機名稱須一致，服務指向 `http://127.0.0.1:5076`，保留原始 Host，對外強制使用 HTTPS。請勿指向付費本機版 5075。

展示版停用付費模型，訓練紀錄獨立存入 instance/public.sqlite。網站與 Tunnel 都要持續運行。代理後所有訪客共用每分鐘 20 次 POST 限制，適合小規模展示。

