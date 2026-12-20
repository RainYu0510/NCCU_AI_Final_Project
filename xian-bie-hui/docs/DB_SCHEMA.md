# SQLite 契約 v1（已接入本機訓練）
首次訓練寫入依 docs/schema_v1.sql 建表，進度查詢只讀。SQLite FOREIGN KEYS 每條連線啟用。
- sessions：不可猜測的匿名 ID、建立與最近使用時間；30 天未活動清理；簽章 cookie 用於身份，禁止信任 body session ID。
- rounds：session 對應 scenario id 與 immutable scenario_version；每 session 最多一個 active round。已完成可複習，題庫新版本不能改變歷史結果。
- attempts：round_id 主鍵，每回合最多一筆；存選項 ID、標準標籤 ID 陣列 JSON、分數、經審核或安全清洗的回饋、模式、正確與錯選欄位。陣列與 score 由 service 驗證；category 由 rounds 取得；不留原始使用者自由文字。
- 所有 timestamps UTC RFC3339；同一資料庫固定格式。刪除 session cascade 刪除題次和記錄。
- 交易：start 使用 BEGIN IMMEDIATE 找 active 或建立；answer 以 transaction 讀本人 round、驗證重放、計算；AI feedback 先在交易外準備並限制等待，最後 BEGIN IMMEDIATE 再檢查 round 仍 active 且原答案一致才寫 attempt 和標 completed，同時提交。若另一請求已完成，依已存作答決定 idempotent 200 或 409。
- API weakness：錯誤次數 = 該 category 未滿分的 completed attempts 數；total_attempts = 該 category completed attempts 數；mean_score 四捨五入一位。若無資料 mean=null。查證不儲存輸入與分析結果。
新版保留 schema_v1，首次新版開題由 challenge.SCHEMA 加建 investigations。round_id 主鍵連到 rounds，隨回合刪除。branch 存分支，result 存計分與教材，signature 是綁定輪次的 HMAC 訊息鑑別碼，用於重送核對。理由原文不落庫。
