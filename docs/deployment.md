# 部署與驗收

## 本機

依 [README](../README.md) 使用 Python 3.12 安裝 `requirements.txt`，從專案根目錄執行 `python -m streamlit run app.py`。部署檔為 `app.py`、`src/`、`.streamlit/config.toml`、`requirements.txt` 和 `data/` 內的已處理資料。其中 `data/dashboard.db` 包含完整的查詢資料，`data/processed/counties.geojson` 為離線縣市圖資。

## Streamlit Community Cloud

1. 登入 Streamlit Community Cloud，連接具專案存取權的 GitHub 帳號。
2. 選擇 **Create app**，建立一個用於正式版驗收的新 App。
3. 設定 repository 為 `Tuna-Canned/long-term-care-dashboard`，branch 為 `final-v1`，Main file path 為 `app.py`。
4. 在 **Advanced settings** 選 Python 3.12，部署。應用程式無需填寫 Secrets。
5. 以新 App 網址檢查 2025 年總覽、三個離島、涵蓋率歷年分段、2026 年 8 月缺值、據點搜尋與 CSV。公開展示前確認新網址可從外部開啟。

原期中公開站建議沿用原本的 `main` 設定。若驗收後需要切換正式網址，請先由網站擁有者確認。這次驗證使用 Cloud 工作環境的 Streamlit 預覽，Community Cloud 新 App 仍需以部署流程建立。
