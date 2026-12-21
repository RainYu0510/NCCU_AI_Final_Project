## 情境挑戰 v2
Phase 8–13 新版練習已實作。24 題、48 條查證路線、四級難度、五維分數與教練追問。59 項測試及 1280／390／320 Chrome 隔離測試通過。程式、安全、QA 審查後修正選項長度與數量、重送、否定句、敏感詞及難度切換。未實測付費模型或真人成效。六頁簡報見同層 anti-fraud-slides/output/pdf。原 submission 為舊版。

## 查證引擎 2.0（2026-12-20）
依作者要求重構查證：新增 app/services/privacy.py（本機遮蔽個資）、重寫 signals.py（危險行為規則、否定句、引用原句）、verify.py（本機下限＋AI 綜合分級、引用核對）、providers/configured.py（AI 讀遮蔽後全文）、checks.py（裸網域也比對 165），前端結果改為「綜合判斷」標題、判斷原因（引用原文）、建議與 AI 是否參與。練習、題庫與計分未動。
.venv/Scripts/python.exe -B -m unittest discover -s tests 77 項通過。驗收見 experiments/check14-v2.md：14 則原文本機＋gpt-4o-mini 為高風險 13、提高警覺 1（舊版 0、0），10 則正常與 3 組否定句無誤報。獨立 code＋safety 審查（單一合併 subagent）找到否定詞繞過、個資漏遮、AI 輸出夾帶、逾時 500 等問題，已修正並補測。內建瀏覽器手動確認結果頁與 320px 無水平溢出；tests/browser.cjs 已更新斷言，但本機缺 Node playwright 套件未能執行。規則看過驗收題後撰寫，未做獨立資料集評估。

# 開發進度
Phase 7 已備妥報告可補填版及附件。影片、分享連結、權限確認、原始操作佐證與本人反思待補。真人前後測未執行。
- 原企劃提及工具原型已驗證；現有工作區僅找到 Flask health 骨架及測試，未取得原型程式碼；使用者確認從骨架重新開發。
- 官方 CSV 已匯入，已接 SDK，已完成兩輪模型實驗。
- 已確認：OpenAI API 額度、今日晚間目標、正式期限 12/21 23:59（台北時間）、無原型。待確認：課程 AI 規範、部署平台與模型實際可用性。
每次更新附日期、任務、變更檔案、測試指令和真實結果、審查結果、剩餘問題、下一步。

## 2026-12-19 初始化驗證紀錄
- 已檢查 8 個 Skills frontmatter、3 個 TOML 角色定義、Python 語法；均通過結構檢查。
- 獨立 Subagent 已審閱專案骨架：未發現阻斷問題；已修正文件路徑及審查暫存規範，打包排除快取。
- 實際嘗試 unittest；環境缺 Flask。另嘗試在 venv 安裝依賴，下載連線逾時，因此健康檢查測試尚未通過驗證。
- 自訂 Skills 和 reviewers 的實際本機 Codex 載入尚未驗證；請以新專案對話確認。

## 2026-12-19 Phase 1
- 完成架構、API v1、SQLite schema、官方資料來源、P0 驗收條件。詳見 ARCHITECTURE、API_SPEC、DB_SCHEMA、DATA_SOURCES、ACCEPTANCE。
- 未實作功能；不新增正式套件或模型。保留既有 Flask 骨架。

- 主 Agent 驗證 5 個 API JSON 範例及 SQLite 記憶體 schema、唯一 active round、唯一作答、cascade delete，均通過（非正式應用程式測試）。
- code_reviewer 獨立檢查：JSON、SQLite uniqueness/FK 通過；發現複習 API 缺口、計分分母與 rounding 未定義、兩個 POST 錯誤碼缺漏；已修正文檔。
- safety_reviewer 獨立檢查：補強外部模型敏感輸入 fail-closed、輸出文字 gate、限流、資料過時標示。上述均為設計修正，尚未實作/測試。
- Phase 1 設計可提交驗收；停在此處，未開發 Phase 2。

## Phase 1 課程規定補充
更新 RUBRIC、TASKS、PRD、ACCEPTANCE、DECISIONS、PROGRESS，新增 AI_USAGE.md。僅更新文件，未執行應用測試。截圖、本人說明及連結驗證待補，設計待確認。

## 2026-12-19 驗收與環境檢查
使用者確認 Phase 1。更新 TASKS、ARCHITECTURE、PROGRESS、DECISIONS、AI_USAGE。python3.14 全域缺 Flask，使用 python3.14 -m venv .venv 建立環境，依 requirements.txt 安裝 Flask 3.1.3。.venv/Scripts/python.exe -B -m unittest discover -s tests 通過 1 項 health，pip check 通過。尚未實測官方 CSV 或檢索，Phase 2 審查待實作後執行。

## 2026-12-19 Phase 2
新增 app/tools、app/rag、tests/test_knowledge.py、docs/manifest.json，更新 requirements、README、data/README、DATA_SOURCES、TASKS、DECISIONS、AI_USAGE。Windows Python 3.14.7，pip check 通過。實測以 curl 下載固定版本模型和官方 CSV，用 build(local) 讀取下載檔和檔案時間。兩個 Python 下載入口未做全新網路安裝測試。
兩位獨立審查員指出 URL 分隔符、歷史命中日期、標題個資及異常向量覆蓋風險。已修正並補測。.venv/Scripts/python.exe -B -m unittest discover -s tests 共 11 項通過。實際離線清單命中、manifest 一致，假客服詐騙取得 3 筆 stale，植物光合作用為 no_similar。未驗證整體準確率。待驗收後再進 Phase 3。

## 2026-12-19 Phase 3
使用者同意進入 Phase 3。新增 app/routes/verify.py、app/services/verify.py、app/providers/configured.py、tests/test_verify.py；更新 app/__init__.py、requirements、.env.example、README、API_SPEC、TASKS、DECISIONS、PROGRESS、AI_USAGE。pip check 通過。.venv/Scripts/python.exe -B -m unittest discover -s tests 共 26 項通過（含 httpx2 模擬 SDK）。Flask test_client 搭配真實本機索引、無金鑰回 200 unknown、stale、已付款行動卡。
獨立 code 與 safety 審查後修正初始化例外、合法 unknown、過期網域未命中、逾時後開始呼叫的問題，並二次過濾案例主題。未配置金鑰，未驗證真實模型、費用、準確率。待驗收後進 Phase 4。

## 2026-12-19 Phase 4
使用者確認 Phase 3 四項設計；真實模型仍待另測。新增 services/scenarios、services/training、providers/coach、routes/training、tests/test_training.py、docs/TRAINING.md。調整 app factory、routes/verify 共用 POST 防護、README、TASKS、API_SPEC、DB_SCHEMA、PROGRESS、DECISIONS、AI_USAGE。
.venv/Scripts/python.exe -B -m unittest discover -s tests 共 40 項通過，涵蓋八題、計分、並行重送、越權、重啟、過期及故障。修正 Windows 測試 SQLite 連線未關閉。code_reviewer 和 safety_reviewer 獨立檢查後修正舊版未答回合、進度寫鎖與教練解說缺漏並補測。未使用外部模型，尚無前端、作者審題或使用者實驗。


## Phase 4.5 查證連動與反問
新增 app/services/practice.py，更新 services/training、routes/verify、routes/training、providers/coach、tests/test_training、API_SPEC、ARCHITECTURE、TASKS、DECISIONS、AI_USAGE、PROGRESS。兩位 reviewer 先核對設計再獨立審查實作。修正進度與續答不一致，教練每程序限兩個請求，超過時採固定解說。
.venv/Scripts/python.exe -B -m unittest discover -s tests 共 45 項通過。真實本機 RAG 加暫存 SQLite、停用外部模型，演唱會門票只給截圖 → tickets → 03 → a3、s2 得 75 → 我會向主辦方查證 → 離線追問入場資格。未執行前端與真實付費呼叫。


## 2026-12-19 Phase 5
新增 app/templates/index.html、app/static 下 CSS/JS/SVG、preview.py、tests/browser.cjs、docs/phase5-preview.zip。更新 routes/verify、tools/checks、test_knowledge、README、TASKS、PROGRESS、DECISIONS、AI_USAGE。兩位獨立審查員指出螢幕分享規則缺漏，已補強；修正返回首頁狀態，停用原文拼字檢查及自動完成。
.venv/Scripts/python.exe -B -m unittest discover -s tests 共 46 項通過。node tests/browser.cjs 以 Chrome 1280、390、320 px 驗證範例、查證、連動、作答、反問、進度與水平溢出，桌面另測斷線重試，三尺寸均用鍵盤選範例。密集重跑一度 320 等待逾時，間隔後完整重跑通過。使用真實本機索引，無外部 AI，未實測實體手機、讀屏器或公開部署。

Phase 5 校刊版已設為預設，更新模板、app.js、editions.js 與 editions.css。46 項單元測試通過，Chrome 1280、390、320 px 查證至進度流程通過。新版截圖在 editorial.zip。


## Phase 6
新增 experiments 下 cases.csv、evaluate.py、offline.json、study.html、paired.py 與 tests/test_evaluation.py、tests/study.cjs。更新實驗說明、任務與決策。純規則 42/60，無模型 60/60 unknown，正式雙模型條件未跑。詳見 [結果](../experiments/README.md)。
.venv/Scripts/python.exe -B -m unittest discover -s tests 49 項通過；node tests/browser.cjs 三尺寸通過，node tests/study.cjs 合成計分檢查通過（非真人）。code、safety、qa 三方審查後修正分數驗證、小樣本隱私、後測順序及呼叫狀態紀錄。實測 n=0，無真人成效。

Phase 6 真實模型預檢：已確認本機更換金鑰。3 筆不同的純 LLM 請求皆收到 HTTP 429，第三筆回應含組織額度與餘額不足提示，未取得預測。僅保留本機失敗紀錄，獨立於正式比較。已用 3 次請求額度，原授權剩餘 117 次；正式比較預計最多另需 114 次。未確認實際帳單。


Phase 6 正式實驗：.venv/Scripts/python.exe -X utf8 -m experiments.evaluate --live 完成，實際請求 60+54，無連線錯誤。加入 trace、區分證據拒絕與服務故障，新增 experiments/report.py、report.html、live.json。重算三組指標與題號相符，結果見 experiments/README.md。49 項自動化測試通過。


Phase 6.5：更新 app/services/context.py、verify.py、providers/configured.py、static/app.js、tests/test_context.py、tests/browser.cjs 與 experiments 基準版本、compare、holdout、phase65_report。code、安全審查指出否定語意問題並已補測，QA 核對 120 筆資料與 112 次請求。52 項 unittest 通過。Chrome 1280/390/320 流程已驗證，報告篩選計數 60、3、31、23、3。結果與限制見 experiments/README.md。

本機 AI 版：新增 live.py、start-live.cmd 與 services/warnings，更新查證路由與畫面，補強否定句。Chrome 真實查證「兼職面試前，對方要求先繳保證金。」一次，llm 和 reflection 皆 ok，risk unknown，另顯示求職收費警示。53 項單元測試通過。此版修改晚於第二輪實驗，未重新評估。


Phase 7：submission/layout.html、index.html、project.pdf、assets、prompts.md、source.zip、materials.zip。Chrome 驗證 390px 寬度、單檔 HTML 下載與列印，Poppler 驗證六頁及測試連結位置。未發布或代錄影片。

## 工作區整理
保留 24 題情境挑戰與查證程式，整合 README、Tunnel 展示入口與 submission/tools。舊版預覽存放於 docs/archive。簡報為早期版本，尚需更新情境挑戰成果。
