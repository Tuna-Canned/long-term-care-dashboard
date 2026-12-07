# 部署與驗收

## 本機

依 [README](../README.md) 使用 Python 3.12 安裝 `requirements.txt`，從專案根目錄執行 `python -m streamlit run app.py`。部署檔為 `app.py`、`src/`、`.streamlit/config.toml`、`requirements.txt` 和 `data/` 內的已處理資料。其中 `data/dashboard.db` 包含完整的查詢資料，`data/processed/counties.geojson` 為離線縣市圖資。

## Streamlit Community Cloud

1. 登入 Streamlit Community Cloud，連接具專案存取權的 GitHub 帳號。
2. 選擇 **Create app**，建立一個用於正式版驗收的新 App。
3. 設定 repository 為 `Tuna-Canned/long-term-care-dashboard`，branch 為 `main`，Main file path 為 `app.py`。如果下拉選單沒有列出分支，可按 **Paste GitHub URL** 貼上入口網址。 [GitHub App 入口](https://github.com/Tuna-Canned/long-term-care-dashboard/blob/main/app.py)
4. 在 **Advanced settings** 選 Python 3.12，部署。應用程式無需填寫 Secrets。
5. 以新 App 網址檢查 2025 年總覽、三個離島、涵蓋率歷年分段、2026 年 8 月缺值、據點搜尋與 CSV。公開展示前確認新網址可從外部開啟。

期末正式版由 `main` 提供，期中版本保留於 `midterm`。若既有 App 已連到 `main`，Streamlit Community Cloud 可以使用同一 App 網址更新程式。本專題的驗證紀錄使用 Cloud 工作環境的 Streamlit 服務。公開 App 的實際網址會在 Community Cloud 部署完成時顯示。
