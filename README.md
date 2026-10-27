# 資料儀表板與查詢系統範本

此範本使用模擬數據，並非政府官方統計；城鄉分類也是示意，不應作為研究結論。

## 安裝與執行

需要 Python 3.10 以上。在此資料夾開啟終端機，執行：

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

瀏覽器通常會自動開啟 `http://localhost:8501`。

## 功能

- 總覽儀表板：KPI、地區排名、年度趨勢
- 城鄉差異：箱型圖及分組統計
- 跨區比較：多地區歷年折線圖
- 資料查詢：SQLite 條件篩選、CSV 匯出

## 換成真實資料

修改 `load_data()`，讀取自己的 CSV，並確保欄位符合範本。若要比較真正的都市／鄉村，請採用明確且有來源的官方分類。
