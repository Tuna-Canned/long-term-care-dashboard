# 臺灣各縣市長照資源與服務涵蓋率分析

**期末正式報告 · v1.0**

本專題以臺灣 22 縣市為分析單位，探討人口高齡化、長照資源布建與服務涵蓋率的地區差異。研究以 2025 年為主要比較年度，使用內政部戶政司及衛生福利部公開資料，並以互動儀表板呈現各項指標。

## 報告與審閱入口

| 內容 | 連結 |
|---|---|
| 研究結果與結論 | [完整研究成果](docs/analysis_results.md) |
| 圖表與資料 | [全國涵蓋率趨勢圖](docs/figures/coverage_trend.png)、[2025 年 22 縣市統計表](docs/figures/2025_counties.csv)、[全部圖表與資料表](docs/figures/) |
| 資料可追溯性 | [資料來源與授權](docs/data_sources.md)、[研究方法](docs/methodology.md)、[資料字典](docs/data_dictionary.md) |
| 系統驗收與部署 | [驗證紀錄](docs/validation_report.md)、[正式版交付報告](docs/development_report.md)、[部署說明](docs/deployment.md) |

## 研究問題與主要發現

- **高齡人口如何分布？** 2025 年底全國 65 歲以上人口為 **4,673,155 人，占 20.06%**。臺北市占比最高（24.18%），新北市人數最多（806,890 人）。[戶政司人口統計](https://www.ris.gov.tw/info-popudata/app/awFastDownload/toMain_panel)
- **長照涵蓋率如何變化？** 在相同統計口徑下，2022 至 2025 年全國涵蓋率由 **69.51% 升至 94.52%**，增加 **25.01 個百分點**。2025 年嘉義縣（129.00%）與連江縣（41.04%）相差 87.96 個百分點。[衛福部涵蓋率年度表](https://www.mohw.gov.tw/dl-88608-9d7a650b-ac63-43cb-a469-7d1cb37a2d77.html)
- **布建密度能解釋縣市差異嗎？** 2025 年底全國 A／B／C 布建合計 **15,962 處**，每千名高齡人口 3.42 處。22 縣市的布建密度與涵蓋率呈正相關（Pearson r = 0.428），服務類型、實際量能和跨縣市使用仍須另外查證。[衛福部布建表](https://www.mohw.gov.tw/dl-89795-52476cf8-4945-4713-9053-80ea95723d9d.html) [分析結果](docs/analysis_results.md#需求與資源落差)

![全國長照服務涵蓋率趨勢，依 2019 年及 2022 年的統計口徑變更分段](docs/figures/coverage_trend.png)

涵蓋率以服務地的使用人數與戶籍地的推估需求比較，部分縣市因跨縣市使用等因素可超過 100%。2026 年資料為 8 月快照；據點明細採 2020 年封存名冊。照服員指標為登錄筆數，可能包含重複登錄。[研究限制與指標定義](docs/methodology.md)

## 操作展示

建議從「全臺總覽」選擇 2025 年，再用「縣市詳細分析」比較嘉義縣與連江縣。可到「歷年趨勢」查看口徑變更，或在「資料查詢系統」匯出可用 Excel 開啟的 CSV。系統使用 Streamlit、Plotly、Pandas 與 SQLite，儲存庫已附資料庫及縣市界線。

### 本機啟動

切換至 `main` 分支，並在專案根目錄使用 Python 3.12。Windows PowerShell 指令如下。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Linux 或 macOS 可用 `python3.12 -m venv .venv`，並改以 `.venv/bin/python` 執行。App 通常開在 `http://localhost:8501`。[Streamlit Community Cloud 部署方式](docs/deployment.md)

## 重建資料與測試

在專案根目錄使用已安裝 Python 3.12 的虛擬環境執行。

```bash
python -m pip install -r requirements-data.txt
python -m scripts.download_data
python -m scripts.build_database
python -m scripts.generate_analysis
python -m unittest discover -s tests -v
```

圖表產製需要微軟正黑體、PingFang TC 或 Noto Sans CJK TC。可用 `python -m scripts.generate_analysis --font /path/to/NotoSansCJKtc-Regular.otf` 指定字型。下載紀錄與原始檔 SHA-256 可用於查核官方來源更新後的檔案差異。[資料驗證清單](data/processed/validation.json)

期末正式版位於 `main`。期中版本保留於 `midterm`。[期中版本](https://github.com/Tuna-Canned/long-term-care-dashboard/tree/midterm) · [期末合併紀錄](https://github.com/Tuna-Canned/long-term-care-dashboard/pull/1)
