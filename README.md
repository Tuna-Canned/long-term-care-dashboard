# 臺灣各縣市長照資源與服務涵蓋率分析

大學期末專題 · 正式版 v1.0 · 2026-12-01

涵蓋臺灣 22 縣市，包含金門、連江及澎湖。以政府資料比較高齡人口、長照服務涵蓋率、A／B／C 布建及照服員登錄。七個頁面提供總覽、縣市分析、比較、趨勢、落差、資料查詢及研究方法。

## 本機啟動

建議使用 Python 3.12。於 Git 專案根目錄執行以下指令。Windows PowerShell 可直接使用虛擬環境的 Python 執行檔。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Linux 或 macOS 可改用 `python3.12 -m venv .venv` 及 `.venv/bin/python` 執行。應用程式通常開在 `http://localhost:8501`。專案已附 SQLite 與縣市地圖。CSV 使用 UTF-8 BOM，可在 Windows Excel 開啟。

## 資料與驗收

- [研究發現、簡報圖及統計表](docs/analysis_results.md)
- [資料來源與授權](docs/data_sources.md)、[研究方法](docs/methodology.md)、[資料字典](docs/data_dictionary.md)
- [驗證紀錄](docs/validation_report.md)、[完整開發報告](docs/development_report.md)
- [Streamlit Community Cloud 部署](docs/deployment.md)

據點查詢為 2020 年封存名冊。最新現行資訊可由查詢頁進入衛福部長照地理資訊地圖。2026 年 8 月資料為部分年度，預設比較年採 2025 完整年度。

## 重建資料與測試

以已安裝 Python 3.12 的虛擬環境在專案根目錄執行。

```bash
python -m pip install -r requirements-data.txt
python -m scripts.download_data
python -m scripts.build_database
python -m scripts.generate_analysis
python -m unittest discover -s tests -v
```

圖表產製需要微軟正黑體、PingFang TC 或 Noto Sans CJK TC。若字型已下載，可用 `python -m scripts.generate_analysis --font /path/to/NotoSansCJKtc-Regular.otf` 指定。下載原檔保存在 `data/raw/`，並記錄 SHA-256。正式版的下載紀錄與內容雜湊另存於 `data/processed/validation.json`。遇到官方覆寫歷史檔或表格版型變更時，比對驗證紀錄後再更新資料解析程式。

期中版位於原 `main` 分支。正式版由 `final-v1` 分支驗收。
