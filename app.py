import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title='資料儀表板範本', layout='wide')

@st.cache_data
def load_data():
    # 以下全部為模擬資料，非官方統計
    places = {'臺北市': (19, 2.1, '都市'), '新北市': (17, -0.5, '都市'), '桃園市': (15, 3.0, '都市'), '臺中市': (16, 1.0, '都市'), '南投縣': (21, -2.1, '非都市'), '雲林縣': (23, -3.2, '非都市'), '嘉義縣': (25, -3.5, '非都市'), '臺東縣': (20, -1.8, '非都市')}
    rows = []
    for city, (base, migration, group) in places.items():
        for year in range(2020, 2026):
            elderly = round(base + (year - 2020) * 0.65, 2)
            rows.append((city, year, group, elderly, round(elderly / (100 - elderly) * 100, 2), migration))
    return pd.DataFrame(rows, columns=['縣市', '年度', '分類', '高齡人口比例', '扶老比', '人口淨遷徙率'])

source = load_data()
conn = sqlite3.connect(':memory:')
source.to_sql('statistics', conn, index=False, if_exists='replace')
st.title('資料儀表板與查詢系統')
st.caption('可執行功能範本｜所有數值皆為模擬資料，不代表真實統計結果；城鄉分類亦僅供示範。')
page = st.sidebar.radio('功能選單', ['總覽儀表板', '城鄉差異', '跨區比較', '資料查詢'])
year = st.sidebar.selectbox('年度', sorted(source['年度'].unique(), reverse=True))
metric = st.sidebar.selectbox('分析指標', ['高齡人口比例', '扶老比', '人口淨遷徙率'])
current = source[source['年度'] == year]

if page == '總覽儀表板':
    a, b, c = st.columns(3)
    a.metric('示範地區數', len(current))
    b.metric('平均高齡人口比例（模擬）', f"{current['高齡人口比例'].mean():.1f}%")
    c.metric('最高高齡人口比例（模擬）', f"{current['高齡人口比例'].max():.1f}%")
    st.plotly_chart(px.bar(current.sort_values(metric), x=metric, y='縣市', color='分類', orientation='h', title=f'{year} 年各地區{metric}'), use_container_width=True)
    trend = source.groupby(['年度', '分類'], as_index=False)['高齡人口比例'].mean()
    st.plotly_chart(px.line(trend, x='年度', y='高齡人口比例', color='分類', markers=True, title='年度變化（模擬）'), use_container_width=True)
elif page == '城鄉差異':
    st.plotly_chart(px.box(current, x='分類', y=metric, points='all', title=f'{year} 年分組比較（示範分類）'), use_container_width=True)
    st.dataframe(current.groupby('分類')[[metric]].agg(['mean', 'min', 'max']).round(2), use_container_width=True)
elif page == '跨區比較':
    selected = st.multiselect('選擇比較地區', sorted(source['縣市'].unique()), default=['臺北市', '嘉義縣'])
    subset = source[source['縣市'].isin(selected)]
    if subset.empty:
        st.info('請至少選擇一個地區')
    else:
        st.plotly_chart(px.line(subset, x='年度', y=metric, color='縣市', markers=True, title='跨區歷年比較'), use_container_width=True)
        st.dataframe(subset, use_container_width=True)
else:
    cities = st.multiselect('縣市篩選（不選代表全部）', sorted(source['縣市'].unique()))
    years = st.multiselect('年度篩選（不選代表全部）', sorted(source['年度'].unique(), reverse=True))
    groups = st.multiselect('城鄉分類（不選代表全部）', sorted(source['分類'].unique()))
    sql = 'SELECT * FROM statistics WHERE 1=1'
    params = []
    for field, values in [('縣市', cities), ('年度', years), ('分類', groups)]:
        if values:
            sql += f' AND "{field}" IN ({",".join("?" for _ in values)})'
            params.extend([int(x) if field == '年度' else x for x in values])
    sql += ' ORDER BY 年度 DESC, 縣市'
    result = pd.read_sql_query(sql, conn, params=params)
    st.write(f'查詢結果：{len(result)} 筆')
    st.dataframe(result, use_container_width=True, hide_index=True)
    st.download_button('下載查詢結果 CSV', result.to_csv(index=False).encode('utf-8-sig'), 'query_result.csv', 'text/csv')
conn.close()
