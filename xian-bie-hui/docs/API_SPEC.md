# Phase 1｜API 契約 v1（查證、訓練後端已實作）
同源 JSON API（UTF-8）。統一錯誤：`{"error":{"code":"invalid_input","message":"請輸入有效內容"}}`。
GET 可讀；所有 POST 需 `Content-Type: application/json`、同源及 CSRF token（HTML 初始頁由伺服器產生；API 開始 session 前先建立匿名 session cookie，token 由初始頁提供）。限制 body 16 KiB，文字 1–2000 字元（trim 後），拒絕額外欄位及錯誤型別。

| Method | 路徑 | 正常 | 失敗 |
|---|---|---|---|
| GET | /health | 200；現有骨架回傳 status=ok, stage=bootstrap | 不代表模型或官方資料正常 |
| POST | /api/verify | 200（包含可控降級） | 400、403、413、415、429、500 |
| POST | /api/training/start | 201（新 round），200（既有 active round） | 400、403、409、413、415、429、500 |
| POST | /api/training/answer | 200（完成或原樣回覆相同作答） | 400、403、404、409、413、415、429、500 |
| GET | /api/training/progress | 200；無訓練為空摘要 | 403、500 |

400 欄位無效；403 session/CSRF 無效；404 round 不存在或不屬於本人（避免跨 session 枚舉）；409 round 已結束且不同答案／無符合條件的題；413 超長；415 型別錯誤；429 限流；500 未預期伺服器錯誤，不暴露 stack trace。所有 API 回應 Cache-Control: no-store。限流依 ARCHITECTURE.md 設計。供應商、RAG 或清單不可用不是 500，依下面 degraded 回應。

## /api/verify
請求：
```json
{"text":"這是一則虛構的待查訊息。","payment_status":"not_paid"}
```
payment_status: not_paid | already_paid | unknown（省略=unknown）。text 只供單次分析。敏感資訊不能可靠遮蔽時不呼叫外部模型，回 degraded/unknown；不得回顯秘密。
回應範例（純格式示例；不是實際查證）：
```json
{
  "risk":"unknown",
  "status":"degraded",
  "findings":[],
  "evidence":[],
  "checks":[
    {"name":"url_parser","status":"no_match"},
    {"name":"check_165","status":"unavailable"},
    {"name":"domain_format","status":"no_match"},
    {"name":"red_flags","status":"no_match"},
    {"name":"rag","status":"unavailable"},
    {"name":"llm","status":"unavailable"},
    {"name":"reflection","status":"skipped"}
  ],
  "data":{"domain_list_as_of":null,"cases_as_of":null},
  "actions":[{"id":"pause","text":"先暫停操作，透過獨立管道查證。"}],
  "limitations":["未取得足夠資料，無法確認風險。"]
}
```
risk: high | caution | no_obvious_risk | unknown。no_obvious_risk 僅表示本次未發現明顯訊號，不代表安全。status: complete | degraded。check status: match | no_match | ok | unavailable | skipped | failed | stale。
findings item: `id, summary, evidence_ids[]`（非空）；evidence item: `id, kind, source_id, excerpt, source_date, source_page`（kind=input/tool/case；日期 ISO 8601 或 null；source_page 只可白名單官方來源或 null，不回傳可疑連結為可點擊網址）。excerpt 是安全、去個資的引文或工具摘要；ID 本次回應唯一。資料日期指實際取得/快照日期；未知為 null，不以今天假代。

## /api/training/start
請求 `{}`（預設 review=false）或 `{"review":true}` 明示複習。根據匿名 session 選題或返回 active round（避免重複建立）。沒有未答題時 review=false 回 409 + no_unseen_scenario，review=true 開新 round 複習最低分的歷史題（同分按題 ID）；若仍有未答題則優先未答題。
回應：
```json
{"round_id":"opaque-id","scenario":{"id":"demo-01","category":"rent","text":"虛構租屋安全判斷練習","action_options":[{"id":"a1","text":"透過獨立管道核實"}],"signal_options":[{"id":"s1","text":"資訊尚未確認"}]},"status":"active"}
```
此示例僅呈現欄位形狀；正式題須多選項且經審核。category: rent | job | tickets | support。只回題面，不回標準答案。題庫版本固定於 round。

## /api/training/answer
請求 `{"round_id":"opaque-id","action_id":"a1","signal_ids":["s1"]}`。
action_id 必須屬該題；signal_ids 最多 8 個、不重複、必須屬該題。完成回應：
```json
{"round_id":"opaque-id","status":"completed","score":100,"action_correct":true,"correct_signal_ids":["s1"],"missed_signal_ids":[],"extra_signal_ids":[],"feedback":{"mode":"fallback","text":"先獨立核實資訊是安全的選擇。"}}
```
feedback.mode=ai | fallback。分數與正解由程式決定；相同 action_id、同一 signal_ids 集合重送時回相同分數及原先 feedback；不同答案 409。feedback 固定或模型產生後，先完成持久化再送出 response；模型超時回 fallback。

## /api/training/progress
```json
{"completed_rounds":0,"mean_score":null,"weaknesses":[],"next_category":"rent","has_unseen_scenario":true}
```
weaknesses item: category, incorrect_count, total_attempts；依錯誤比例和錯誤次數呈現，選題以錯誤次數、固定順序 tie-break。若題庫用完則 has_unseen_scenario=false，next_category=null；UI 可明示開始複習。

## Phase 4.5 增量
verify 增加 training_category（rent/job/tickets/support 或 null），只作主題建議。start 可加 category，已有回合優先續答；指定類別無未答題時回 409 no_unseen_scenario，可明示 review=true 複習該類最低分題。不指定維持原行為。
answer 增加 question（固定反問字串）。POST /api/training/reflect 僅接受 round_id、reason（1–300 字），限本人完成回合。回傳 mode、text、question，不計分、不持久化。沿用 POST 防護，400 無效、404 非本人、409 未完成、429 限流。

4.5 優先於原規格：指定 category 只看該類，未指定看全庫，跨類 active 優先。progress 為全庫。question 根據已存得分欄位決定。reflect 每次為獨立練習，每 session 每分鐘 5 次，可能重呼模型，mode 為 ai 或 fallback。模型失敗或敏感輸入回固定引導。

progress.next_category 優先顯示進行中回合，has_unseen_scenario 仍看全庫。反問同 session 只允許單次進行，教練每程序同時最多兩個呼叫，超過時 fallback。理由不寫入資料庫、日誌、模型請求或回應。

verify 額外回傳 local_notice，為 null 或含 title、detail 的本機提醒。risk 仍為通過驗證的模型結果，兩者分開呈現。

## 情境挑戰 v2
training/start 加 level 整數 0（自動）或 1–4，省略相容舊版。既有回合優先。新版回傳 round_id、category、level、text 與 source 選項。POST /api/training/clue 送 round_id、source，選定不可改，回傳 chosen、clue、signal、verdict、action，三級以上加 scope。重開可續作。
POST /api/training/finish 送 round_id、action、signals（不重複 ID 陣列，最多四個）、verdict、reason（4–300 字，專家至少 12 字），三級以上加 scope。取得 points、score、正解、漏選與多選、教練追問。相同答案回原結果，變更回 409。reflect 供選填追問。progress.challenge 包含 count、unique、skills、target、next_level、category、active。沿用同源及 CSRF。

## 查證引擎 2.0（2026-12-20）
/api/verify 回應保留原欄位，新增：
- verdict：`title`（高風險／提高警覺／未發現明顯風險／無法判定）、`hint`（一句行動提示）、`summary`（本機規則與 AI 各自的結論）。
- reasons[]：`source`（local／ai）、`level`、`label`（本機規則名稱，AI 為空）、`quote`（遮蔽後原文的逐字片段，工具類理由可為空）、`explanation`（AI 說明，本機為空）。
- ai：`used`（AI 結論是否被採用）、`status`（ok／unknown／failed／unavailable／skipped）、`note`（給使用者的說明）。
- masked[]：本機換成標記的個資種類，例如 電話、帳號、通訊帳號、遮蔽網址。
findings 改為 `id, summary, quote, source, evidence_ids[]`（evidence_ids 可為空）。risk 為本機規則下限與通過引用核對的 AI 結論取高者；AI 失敗、棄答或判斷較低時保留本機結果。local_notice 保留，前端僅在沒有本機理由時顯示。
