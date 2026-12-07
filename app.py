from pathlib import Path
import sqlite3

from pandas.errors import DatabaseError
import streamlit as st

from src import database
from src.views import PAGES

st.set_page_config(page_title='臺灣各縣市長照資源與服務涵蓋率分析', layout='wide')

st.sidebar.markdown('### 臺灣長照資料')
page = st.sidebar.radio('功能選單', tuple(PAGES))
st.sidebar.caption('正式版 v1.0 · 22 縣市 · 政府公開資料')

try:
    with st.spinner('讀取長照統計資料…', show_time=True):
        PAGES[page]()
except (FileNotFoundError, sqlite3.Error, DatabaseError):
    missing = Path(database.DB).name
    st.error(f'無法讀取研究資料庫。請確認 data/{missing} 已隨專案部署。')
