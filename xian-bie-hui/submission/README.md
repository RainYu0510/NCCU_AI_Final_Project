# 繳交資料

1. [補填頁](index.html) 已放入影片網址。確認影片不超過三分鐘，補上實作連結、AI 原始操作截圖連結與個人反思。
2. 匯出 PDF 後另存為 final.pdf，以免重新打包時覆蓋。用無痕視窗檢查所有分享權限，截圖須遮住金鑰。
3. [預覽稿](project.pdf) 仍有待補欄位。[整理包](submission-kit.zip) 收錄預覽稿、補填頁與附件，不含另存的 final.pdf。

## 附件

- [程式碼](source.zip) 包含建置說明，不含金鑰、本機資料庫及模型索引。
- [完整佐證](materials.zip) 包含程式碼、實驗、操作截圖與 [模型紀錄](prompts.md)。仍需另附 Codex 原始對話。
- assets 存放簡報原圖。tools 存放版型、列印、驗證及打包腳本。

從專案根目錄執行 `node submission/tools/validate.cjs` 驗證補填頁。執行 `.venv/Scripts/python.exe submission/tools/package.py` 更新附件與整理包。打包不會自動重新列印 PDF。
修改版型後，從根目錄執行 `node submission/tools/render.cjs` 重建 index.html 和 project.pdf。列印與驗證需要 Playwright 和 Chrome。
