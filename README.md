# 先別匯！大學生防詐學長

余萬崧 · 大同大學資訊工程學系 · 生成式 AI 期末專案

[專案簡報 PDF](anti-fraud-slides/output/pdf/first-check.pdf)　｜　[YouTube 操作示範](https://www.youtube.com/watch?v=QOxilO64qUI)　｜　[程式與安裝說明](xian-bie-hui/README.md)

「兼職面試前，對方要求先繳保證金。」當模型回覆「無法判定」，學生仍然得決定要不要付款。先別匯把具體警訊和建議放在查證結果裡，再用 24 題情境挑戰，讓使用者練習辨認可疑要求、查找來源與選擇下一步。

## 從一次誤判看設計調整

| 初版 | 加入求職收費警示後 |
| --- | --- |
| <img src="xian-bie-hui/submission/assets/before.png" width="280" alt="初版只顯示無法判定及付款相關詞"> | <img src="xian-bie-hui/submission/assets/live-job.png" width="280" alt="調整後顯示求職收費警示和模型判斷"> |

初版在 14 則自編可疑訊息中，有 8 則無法判定，6 則未發現明顯風險。調整後，本機規則及搭配 AI 的版本都將其中 13 則列為高風險、1 則列為提高警覺。這組結果反映了規則調整的效果，不能單獨歸功於 AI，也無法推算真實詐騙偵測率。

[初版測試](xian-bie-hui/experiments/check14-live.md) · [新版測試與 10 則對照題](xian-bie-hui/experiments/check14-v2.md) · [兩輪模型比較](xian-bie-hui/experiments/README.md)

## 課程審閱導覽

| 想了解的內容 | 對應資料 |
| --- | --- |
| 如何比對政府資料與相似案例 | [資料來源](xian-bie-hui/docs/DATA_SOURCES.md) · [MiniLM 與 FAISS 檢索](xian-bie-hui/app/rag/retrieval.py) |
| GPT-4o-mini 如何參與查證 | [模型指令](xian-bie-hui/app/providers/configured.py) · [查證流程](xian-bie-hui/app/services/verify.py) |
| 情境題如何評分與推薦 | [題庫](xian-bie-hui/app/services/cases.py) · [挑戰流程](xian-bie-hui/app/services/challenge.py) · [自動化測試](xian-bie-hui/tests) |
| 生成式 AI 協作 | [AI 使用說明](xian-bie-hui/docs/AI_USAGE.md) · [實驗 Prompt 與輸出](xian-bie-hui/submission/prompts.md) · [實作截圖](xian-bie-hui/submission/assets) |

## 本機試用

先依 [建置說明](xian-bie-hui/data/README.md) 安裝套件並建立索引。Windows 使用者可在儲存庫根目錄執行以下指令。

```powershell
cd xian-bie-hui
.venv\Scripts\python.exe preview.py
```

開啟 [本機預覽](http://127.0.0.1:5074/) 即可體驗本機規則和情境挑戰。完整 AI 版需自行設定 .env 並執行 start-live.cmd，可能產生 API 費用。請用虛構訊息測試，避免輸入真實個資。
