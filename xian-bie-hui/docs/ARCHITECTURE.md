# Phase 1｜系統架構 v1
狀態：設計已由使用者驗收，尚未實作核心功能。以 P0 雙模式為發布目標；P1、P2 不納入本次契約。

## 選型與依賴
| 層 | 設計 | 理由／限制 |
|---|---|---|
| Web | Python 3.11+、Flask、原生 HTML/CSS/JS | 單一服務、低整合成本；Flask 已安裝，RAG 依賴待驗證 |
| DB | Python sqlite3、SQLite | 匿名訓練資料、交易、一致性；不須額外資料服務 |
| RAG | sentence-transformers 多語模型（候選 paraphrase-multilingual-MiniLM-L12-v2）＋FAISS CPU | 支援中文案例相似度；先確認模型下載、授權與 Windows 相容性，不把候選當實測 |
| AI | 統一 adapter；供應商與模型名稱由環境變數選擇 | 使用者已確認 OpenAI API 額度，以 OpenAI adapter 為主要供應商；模型名稱由環境變數設定（原企劃 gpt-4o-mini 為候選，Phase 3 確認實際可用性），不硬編碼或假裝連線 |
| 測試 | unittest、固定 fixtures、fake provider | 基礎測試不需真正 API；正式實驗不可使用 fake provider |
| 部署 | 先本機、再確認可用具持久磁碟的服務 | SQLite 與 FAISS 索引需可持久化；不先承諾部署平台 |
requirements.txt 目前僅 Flask；Phase 2 確認版本與相容性後才增加 RAG 依賴並記錄實測環境。Phase 3 查閱 OpenAI 官方文件、確認模型可用並加 SDK。

## 模組與依賴方向
```text
browser (HTML/CSS/JS)
  -> app/routes/{verify,training}.py  [輸入、session、HTTP]
  -> app/services/{verify,training,reflection,planning}.py
     -> app/tools/{url_parser,check_165,red_flags,score_round}.py
     -> app/rag/{ingestion,retrieval}.py
     -> app/providers/{base,configured,fake}.py
     -> app/repositories/{sqlite,training}.py
  -> templates / static
```
上層可依賴下層，不反向匯入。資料匯入為獨立命令，正式 HTTP request 不下載或更新索引。模型 adapter 只接受明確 schema 的資料並回傳候選結構，不具任意網路工具或支付功能。現有 app/__init__.py 是骨架，圖中的模組尚未建立。

## 查證管線
1. 驗證文字長度與 JSON 型態；提示不得貼出帳密、身分資料或真實交易資訊。
2. 本機解析 http(s) URL，正規化 host（大小寫、尾點、IDNA），僅作精確網域比對，以及標示可疑格式和風險訊號。不訪問或解析待查網站 DNS；不將相似網域當官方命中。
3. 四項 Tool Use：網址解析、165 本機比對、網域格式提示、紅旗規則；每項回傳狀態與可引用 evidence ID（無結果不是安全）。快照超過官方更新頻率兩倍或日期未知時標示 stale；官方命中仍可作歷史證據，但整體結果不得宣稱查證安全。
4. 檢索預先建立的官方知識庫 top-k=3（初始設定，可由驗證集調整），案例只提供相似風險資訊，不證明輸入即為同一案件。
5. 模型根據資料產生 risk、findings、evidence_ids；使用者文字、資料及檢索內容全視作不可信輸入。
6. Reflection：檢查 schema、允許的 evidence ID、引文是否確實存在原文或工具結果，再檢查結論與依據的語意對應。缺乏支持的 finding 刪除或修正最多一次；仍無支持或關鍵工具／模型不可用則 risk=unknown。引用正確不代表事實正確，不承諾零誤判。
7. 程式根據風險與使用者是否已付款的自述狀態，選出固定安全行動建議（暫停操作、透過獨立管道確認；不代為交易）。資料來源日期與失敗狀態可見。
模型呼叫單次逾時 15 秒、最多一次額外重試或修正、整體 35 秒上限（初始設計，實測後調整）。原文及檢索全文不寫 DB 或 request/SDK/proxy log；模型傳送前最小化且遮蔽個資、秘密、網址 query/fragment，不傳完整原始 URL 或案例全文。無法可靠遮蔽即不呼叫模型，回傳 unknown 與固定建議；UI 明示外部模型處理且 API 回應 Cache-Control: no-store。模型輸出只允許有界、清洗、可溯源的文字；拒絕 HTML、可操作連結、未預審的可用詐騙素材，前端以 textContent 呈現；教練同樣驗證，不合格則 fallback。
初始限流：每匿名 session 每分鐘 5 次查證、每分鐘 10 次訓練作答；IP 每分鐘 20 次 POST（只存短期記憶體雜湊，不持久保存 IP）；每 session 同時最多一次查證，限流位於模型呼叫前，已完成作答重送優先回覆既有結果不再付費。正式多 worker 需共享限流實作或單 worker 部署；限制為初始值。

## 訓練管線
題庫由作者預審四類情境（租屋、打工、購票、客服）；僅識別風險與安全行動的固定教育內容，沒有自由生成詐騙者話術。對每道題：
- 伺服器根據匿名 session 弱點選題，僅回傳公開題面及選項；答案及評分規則不隨題面回傳。
- 單選安全行動＋多選風險標籤，計分為 50 分安全行動、50 分風險辨識（正確選項數減錯選數，除以應選數並裁切 0–1，再採 ROUND_HALF_UP 四捨五入至整數）；只由程式計算。載入題庫須驗證正確風險標籤數為 1–8，所有 ID 唯一且正解屬於選項。
- 交易內驗證目前 active round、選項及 session 歸屬，新增唯一作答記錄並結束 round；同 round 重送不得重複計分。
- AI 教練依標準答案及選項解說，不得改變分數、發送訊息或生成可使用的詐騙內容；模型失敗回傳預審固定解說，標明 fallback。
- Planning 優先選使用者答錯最多、且本 session 尚未答的主題；同分按固定題 ID；題目用完可由使用者明示 review=true，選擇同主題曾答過的最低分題，tie-break 固定題 ID，開新 round、不覆寫歷史；尚有未答題時 review=true 仍優先未答題。弱點以資料庫已完成作答計算，不另存可矛盾的統計值。

## DB 與隱私
契約見 DB_SCHEMA.md、schema_v1.sql。匿名 cookie session 由 server 簽章（正式 HTTPS 時 Secure、HttpOnly、SameSite=Lax），使用安全亂數 ID、CSRF 驗證與同源限制；不可使用客戶端提供的 session_id 認證身分。SQLite 只留題目 ID、已選安全選項／標籤、分數、時間及匿名 session，預設 30 天刪除；不使用排行榜或實名。索引與正式資料放 gitignore 目錄。管理更新資料只透過受控本機命令，不公開 HTTP 上傳更新介面。

## 故障降級
資料尚未匯入或查不到來源、向量索引損壞、模型逾時、結構化輸出錯誤：在回應中明示，不宣稱查證成功；未知風險採安全固定行動建議。訓練仍可用預審內容，標明 AI 不可用。詳見 API_SPEC.md。

## Phase 4.5
本機關鍵詞判斷單一主題，歧義時不推。題目反問依原題及錯誤類型選擇。理由只在本機比對概念，模型僅從固定代碼選擇引導問題，禁用自由輸出。無新增資料表。
新版由 challenge.js 呼叫 training 路由，challenge.py 依 cases.py 固定情境產生分支與評分。詳見 API_SPEC.md 和 TRAINING.md。
