# Phase 2 本機資料
從專案根目錄執行，已測 Windows Python 3.14.7。首次需網路及足夠磁碟空間，模型權重約 471 MB。
```powershell
python3.14 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m app.rag.model_files
.venv/Scripts/python.exe -X utf8 -m app.rag.ingestion
.venv/Scripts/python.exe -B -m unittest discover -s tests
.venv/Scripts/python.exe -X utf8 -c "from app.rag.retrieval import Knowledge; print(Knowledge().run('假客服詐騙'))"
```
更新資料只重跑 ingestion。僅對固定內政部端點下載，不走待查網址。舊快照在新快照通過檢查後才替換。data/index/snapshot.json 是帶首行 SHA256 校驗的 JSON，含當次 manifest。docs/manifest.json 為首次實測紀錄。模型使用 Hugging Face sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2（Apache 2.0），版本見 manifest，檔案校驗見 app/rag/model_hashes.json。
原始 CSV、模型及索引留在忽略目錄。查詢結果的 stale 表示資料日期過舊或未知，no_similar 只表示未達門檻。均不能證明安全。
