# 階段任務與驗收
每階段須主 Agent 開發、實測、更新 PROGRESS/DECISIONS、獨立 Subagent 審查及主 Agent 修正；驗收後再前進。

- [x] Phase 1 — architecture：取得或確認原型；確認範圍、deadline、課程 AI 規則、模型與資料來源；定案 API、DB schema、依賴、驗收條件。保持功能未實作狀態。code_reviewer 審查。
- [x] Phase 2 — backend + rag + testing：官方資料匯入及真實來源 manifest；固定工具、檢索、失敗狀態；fixtures 與檢索測試。code_reviewer + safety_reviewer。
- [x] Phase 3（設計通過，實際 OpenAI 呼叫待補） — ai-agent + testing：查證管線、證據驗證及行動卡，模型 unavailable 回傳 unknown；至少測高風險、正常、不確定、無效輸入、無依據與 API 失敗。code_reviewer + safety_reviewer。
- [ ] Phase 4（本機測試完成，待作者審題及驗收） — backend + ai-agent：預審虛構訓練、後端計分、弱點摘要、規則化推薦與 AI 解說；測重複作答、越權、無效狀態。code_reviewer + safety_reviewer。
- [x] Phase 4.5（已確認進入前端） — 查證連動及反問教學，驗證隱私、續題、越權、無模型降級與分數不變。
- [x] Phase 5（校刊版已驗收） — frontend-design：串接雙模式、手機與桌面、載入和失敗狀態、可及性檢查。code_reviewer。
- [ ] Phase 6（三組比較完成，真人施測未執行） — testing + evaluation：整合測試、固定測試集比較、真實使用者測試（經同意）；補回歸測試、整理結果。code_reviewer + safety_reviewer + qa_reviewer。
- [ ] Phase 6.5 — 已完成第二輪配對比較，風險召回退步，待驗收。
- [ ] Phase 7（報告與附件可補填版完成，待本人交件佐證） — documentation：交付可重現 README、架構圖、反思素材、實驗結果與 Demo 腳本、部署/錄影驗收；確認本人實錄 Demo 並附上影片。qa_reviewer。
- [ ] P1 選做：僅在 P0 穩定及時程允許、使用者確認後才加入截圖。

## Phase 1 驗收關卡
- [x] 確認本工作區僅有骨架，原型待提供
- [x] 提出 P0 必做範圍、模組、工具與資料流、API 契約、SQLite schema
- [x] 核對兩個官方資料集頁面，CSV 留至 Phase 2
- [x] 定義依賴候選與 P0 驗收條件（ACCEPTANCE.md）
- [x] 完成 code_reviewer、safety_reviewer 獨立審查及文件修正
- [x] 已收到教師 AI 揭露與程式連結規定，見 RUBRIC.md。各階段同步保存 AI_USAGE.md 所列證據。
- [x] 使用者確認設計基線（「都ok」）

- [x] 使用者確認今天（12/19）晚間為目標、期限 12/21 23:59、OpenAI API、從骨架開發

## 今日交件加速安排（相對工期估計，非保證）
- Phase 2–3：先讓文字查證、官方資料／RAG 與 Reflection 端到端可用；資料或模型故障必須明示。約 2–4 小時。
- Phase 4–5：先完成預審訓練、計分、弱點推薦與雙模式介面。約 2–4 小時。
- Phase 6–7：實際測試、能取得的實驗結果、修正、Demo 錄影與交件。約 2–3 小時。邀請自願同學應及早安排；若不足則據實報告，不杜撰。
- 不加入 P1／P2，若今日目標時間不夠，優先完成核心、重要測試及影片，必要時利用正式截止日前補測。






- [x] Phase 8–13 題庫、分支、教練、五維紀錄、動態難度、整合測試與 Open-Slide 更新。仍待本人審題、真人評估、影片及佐證。

- [ ] 查證引擎 2.0（2026-12-20 實作與驗收完成，待作者確認）：本機遮蔽後全文給 AI、本機規則為下限、引用原文、綜合判斷畫面。待補獨立未見過資料集評估。
