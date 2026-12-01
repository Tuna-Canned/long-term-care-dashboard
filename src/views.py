"""七個 Streamlit 分析與查詢頁面。"""
import json

import pandas as pd
import plotly.express as px
import streamlit as st

from src import charts, database as db
from src.geography import AREAS, COUNTIES, NATIONAL
from src.indicators import (DECIMALS, LABELS, METRICS, csv_bytes, localized, metric_date,
                            metric_source, paired, period_frame, value_text)

TABLE_NAMES = {
    'population': '人口',
    'ltc_coverage': '長照服務涵蓋率',
    'ltc_resources': '長照 A／B／C 布建',
    'ltc_workforce': '照顧服務員登錄',
    'ltc_facilities': '據點封存名冊',
}
BASE_TABLES = tuple(TABLE_NAMES)[:-1]
ARCHIVE_NOTE = ('此名冊由國網中心於 2020 年 8 月封存，機構現況與特約項目可能已變動。'
                '查找現行服務請使用衛福部長照地理資訊地圖。')
ARCHIVE_MAP = 'https://ltcpgis.mohw.gov.tw/'
COVERAGE_NOTE = '2019、2022 年變更統計口徑。虛線為分界，年度變化僅比較同口徑且相鄰的兩年。'
RESOURCE_NOTE = 'A+B+C 為官方布建合計，類型可重疊。B 以特約單位統計。'
STAFF_NOTE = '照服員為登錄數。縣市表排除 C 據點，與含 C 據點的全國場域表範圍有別。'

def revision():
    return db.DB.stat().st_mtime_ns


@st.cache_data(show_spinner=False)
def catalog(revision_id):
    return db.sources().set_index('source_id')


@st.cache_data(show_spinner=False)
def metrics(revision_id):
    frame = period_frame(*(db.query(table) for table in BASE_TABLES))
    frame['county_name'] = frame.county_code.map(AREAS)
    return frame


@st.cache_data(show_spinner=False)
def geometry():
    return json.loads((db.DATA / 'processed' / 'counties.geojson').read_text(encoding='utf-8'))


def cite(frame, *metrics_list):
    columns = {metric_source(metric) for metric in metrics_list}
    if {'resource_density', 'staff_density'}.intersection(metrics_list):
        columns.add('pop_source')
    ids = sorted(set(frame[sorted(columns)].stack().astype(str)))
    sources = catalog(revision())
    if ids:
        links = [f'[{sources.loc[key, "title"]}]({sources.loc[key, "official_url"]})' for key in ids]
        st.caption('資料來源｜' + ' · '.join(links))


def chart(fig, key):
    if fig is None or not fig.data:
        st.info('此篩選條件沒有可繪製的資料。')
        return
    st.plotly_chart(fig, key=key, width='stretch', theme=None,
                    config={'displaylogo': False, 'toImageButtonOptions': {'scale': 2}})


def table(frame, *, placeholder='無資料'):
    formats = {LABELS[k]: st.column_config.NumberColumn(format='%.2f')
               for k in frame.columns if k in DECIMALS}
    st.dataframe(localized(frame), hide_index=True, width='stretch', column_config=formats,
                 placeholder=placeholder)


def export(frame, name):
    st.download_button('下載 CSV（Excel）', data=csv_bytes(frame), file_name=name + '.csv',
                       mime='text/csv')


def year_select(frame, key):
    years = sorted(frame.year.unique(), reverse=True)
    return st.selectbox('統計年度', years, index=years.index(2025) if 2025 in years else 0,
                        key=key, format_func=lambda year: f'{year} 年' + ('（部分資料，截至 8 月）' if year == 2026 else ''))


def county_select(label, default, key):
    return st.multiselect(label, list(COUNTIES), default, format_func=COUNTIES.get, key=key)


def metric_cards(frame, keys, context=None):
    for offset in range(0, len(keys), 3):
        for col, metric in zip(st.columns(3), keys[offset:offset + 3]):
            value, date = frame.get(metric), frame.get(metric_date(metric))
            detail = date if pd.notna(value) else '此統計期間未取得相應資料'
            if context is not None and pd.notna(value) and context.get(metric):
                detail += ' · ' + context[metric]
            col.metric(LABELS[metric], value_text(value, metric), border=True, help=str(detail))
            col.caption(detail)


def ranking(frame, metric, title, key):
    st.subheader(title)
    chart(charts.ranking(frame, metric), key)
    cite(frame.dropna(subset=[metric]), metric)


def overview():
    st.title('臺灣各縣市長照資源與服務涵蓋率分析')
    frame = metrics(revision())
    year = year_select(frame, 'overview_year')
    current = frame[frame.year.eq(year)]
    national = current[current.county_code.eq(NATIONAL)].iloc[0]
    local = current[current.county_code.ne(NATIONAL)]
    metric_cards(national, ('elderly', 'elderly_pct', 'abc', 'coverage', 'demand', 'served'))
    cite(current, 'elderly', 'abc', 'coverage')
    st.caption(RESOURCE_NOTE + ' ' + '長照服務涵蓋率以服務使用量與官方推估需求衡量。')
    first, second, third, fourth = st.tabs(['高齡人口', '服務涵蓋率', '資源布建', '縣市地圖'])
    with first:
        metric = st.radio('人口排名指標', ['elderly', 'elderly_pct'], format_func=LABELS.get, horizontal=True)
        ranking(local, metric, f'{year} 年各縣市高齡人口', 'overview_population')
    with second:
        ranking(local, 'coverage', f'{year} 年各縣市長照服務涵蓋率', 'overview_coverage')
        st.caption('逾 100% 可能與跨縣市使用服務、需求估計及行政統計差異有關。')
    with third:
        st.subheader(f'{year} 年各縣市 A／B／C 布建')
        chart(charts.resources(local), 'overview_resources')
        cite(local.dropna(subset=['abc']), 'abc')
    with fourth:
        metric = st.radio('地圖指標', ['elderly_pct', 'coverage'], format_func=LABELS.get, horizontal=True)
        if (mapped := local.dropna(subset=[metric])).empty:
            st.info('此年度沒有可用的縣市統計。')
        else:
            chart(charts.county_map(mapped, metric, geometry()), 'overview_map')
            cite(mapped, metric)
            st.caption('縣市界線來源｜[內政部國土測繪中心](https://data.gov.tw/dataset/7441)')


def directory(county, suffix):
    st.caption(ARCHIVE_NOTE + f' [衛福部長照地理資訊地圖]({ARCHIVE_MAP})')
    name = st.text_input('據點名稱關鍵字', key=f'facility_name_{suffix}')
    kind = st.selectbox('據點類型', ['', 'A', 'B', 'C'], format_func=lambda item: item or '全部',
                        key=f'facility_type_{suffix}')
    result = db.query('ltc_facilities', counties=[county], search=name, facility_type=kind, sort='facility_name')
    st.write(f'{len(result):,} 筆機構')
    fields = ['facility_code', 'facility_name', 'services', 'address', 'longitude', 'latitude', 'stat_date', 'source_id']
    table(result[fields], placeholder='')
    export(result[fields], '縣市封存據點')


def county():
    st.title('縣市詳細分析')
    code = st.selectbox('縣市', list(COUNTIES), format_func=COUNTIES.get)
    frame = metrics(revision())
    year = year_select(frame, 'county_year')
    current = frame[frame.year.eq(year)]
    local = current[current.county_code.eq(code)]
    st.header(f'{COUNTIES[code]} · {year} 年')
    if local.empty:
        st.info('此年度只有全國資料。')
    else:
        item = local.iloc[0]
        peer = current[current.county_code.ne(NATIONAL)]
        metrics_list = ('total', 'elderly', 'elderly_pct', 'coverage', 'demand', 'served',
                        'abc', 'a', 'b', 'c', 'resource_density', 'registrations', 'staff_density')
        metrics_list = [metric for metric in metrics_list if pd.notna(item[metric])]
        context = {}
        for metric in metrics_list:
            ranks = peer[metric].rank(ascending=False, method='min')
            rank = ranks.loc[item.name]
            if pd.notna(rank):
                context[metric] = f'縣市第 {int(rank)}／{int(peer[metric].count())} 名'
        metric_cards(item, metrics_list, context)
        cite(local, *metrics_list)
        st.caption(RESOURCE_NOTE + ' ' + STAFF_NOTE)
        st.subheader('與全國比較')
        fields = ['county_name', 'elderly_pct', 'elderly_vs_national', 'coverage', 'coverage_vs_national',
                  'coverage_yoy', 'definition', 'abc', 'resource_density', 'resource_date']
        comparison_rows = current.loc[current.county_code.isin([NATIONAL, code]), fields]
        table(comparison_rows.dropna(axis='columns', how='all'), placeholder='')
    trends, facilities = st.tabs(['縣市歷年變化', '封存據點清單'])
    with trends:
        key = st.selectbox('趨勢指標', ['elderly_pct', 'elderly', 'coverage', 'abc', 'registrations'],
                           format_func=LABELS.get)
        rows = frame[frame.county_code.eq(code)]
        chart(charts.trend(rows, key), 'county_trend')
        cite(rows.dropna(subset=[key]), key)
        st.caption(COVERAGE_NOTE + ' 單一資料點表示該縣市只取得一個相應期間或口徑。')
    with facilities:
        directory(code, 'county')


def comparison():
    st.title('縣市比較')
    frame = metrics(revision())
    row = st.columns([2, 1, 2])
    with row[0]:
        counties = county_select('比較縣市', ['63000', '10010', '09007'], 'comparison_counties')
    with row[1]:
        year = year_select(frame, 'compare_year')
    with row[2]:
        metric = st.selectbox('比較指標', METRICS, format_func=LABELS.get)
    if not counties:
        st.info('請至少選擇一個縣市。')
        return
    submitted = frame[frame.county_code.isin(counties)]
    current = submitted[submitted.year.eq(year)]
    order = st.radio('表格排序', ['數值由高到低', '數值由低到高', '縣市名稱'], horizontal=True)
    current = current.sort_values('county_name' if order == '縣市名稱' else metric,
                                  ascending=order != '數值由高到低')
    fields = ['year', 'county_name', metric, metric_date(metric), metric_source(metric)]
    if metric in {'resource_density', 'staff_density'}:
        fields.append('pop_source')
    if metric_date(metric) == 'coverage_date':
        fields.append('definition')
    if metric_date(metric) == 'staff_date':
        fields.append('scope')
    st.subheader(f'{year} 年比較')
    chart(charts.ranking(current, metric), 'comparison_rank')
    cite(current.dropna(subset=[metric]), metric)
    # 保留已選縣市，即使所選年度僅公布全國值。
    order = list(current.county_code) + [code for code in counties if code not in set(current.county_code)]
    current = current.set_index('county_code').reindex(order)
    current['county_name'] = current.index.map(COUNTIES)
    current['year'] = year
    table(current[fields])
    export(current[fields], f'縣市比較_{year}')
    st.subheader('歷年比較')
    chart(charts.trend(submitted, metric), 'comparison_trend')
    cite(submitted.dropna(subset=[metric]), metric)
    st.caption(COVERAGE_NOTE)


def trend():
    st.title('歷年趨勢')
    frame = metrics(revision())
    key = st.selectbox('趨勢指標', ['elderly', 'elderly_pct', 'coverage', 'abc', 'a', 'b', 'c', 'registrations'],
                       format_func=LABELS.get)
    cities = county_select('加入縣市比較', [], 'trend_counties')
    national = st.checkbox('顯示全國', value=True)
    available = frame[frame[key].notna()]
    limits = (int(available.year.min()), int(available.year.max()))
    start, end = st.slider('年度範圍', *limits, limits, key=f'trend_range_{key}')
    selected = frame[frame.year.between(start, end) & frame.county_code.isin(
        cities + ([NATIONAL] if national else []))]
    chart(charts.trend(selected, key), 'trend_chart')
    cite(selected.dropna(subset=[key]), key)
    st.caption(COVERAGE_NOTE + ' 8 月快照以獨立點呈現，統計缺年處保留空白。')
    if key == 'registrations':
        st.caption(STAFF_NOTE + ' 全國場域表自 2024 年起納入榮民之家，且 2021–2023 年分項合計與公布總計有差異。')
    table(selected.dropna(subset=[key])[['year', 'county_name', key, metric_date(key), metric_source(key)]])


def gaps():
    st.title('長照資源與需求落差分析')
    frame = metrics(revision())
    year = year_select(frame, 'gaps_year')
    current = frame[frame.year.eq(year)]
    local = current[current.county_code.ne(NATIONAL)].copy()
    national = current[current.county_code.eq(NATIONAL)].iloc[0]
    graph_options = {
        '高齡人口比例與涵蓋率': ('elderly_pct', 'coverage'),
        '高齡人口數與布建數': ('elderly', 'abc'),
        '推估需求與服務使用': ('demand', 'served'),
        '每千名高齡人口布建數與涵蓋率': ('resource_density', 'coverage'),
    }
    name = st.selectbox('比較關係', list(graph_options))
    x, y = graph_options[name]
    data, correlation = paired(local, x, y)
    chart(charts.scatter(data, x, y) if len(data) else None, 'gaps_scatter')
    cite(data, x, y)
    if correlation is not None:
        st.caption(f'{year} 年｜Pearson 線性相關係數 r = {correlation:.3f}｜有效樣本 {len(data)} 縣市。此為描述性關聯，無法據以判斷因果。')
    else:
        st.caption(f'{year} 年｜同年度且兩項皆有值的縣市 {len(data)} 個，無法計算 Pearson 相關。')
    ranking(local, 'resource_density', '各縣市每千名高齡人口布建數', 'gaps_density')
    eligible = local[['elderly_pct', 'coverage']].notna().all(axis=1) & pd.notna(national.coverage)
    flagged = eligible & local.elderly_pct.ge(national.elderly_pct) & local.coverage.lt(national.coverage)
    local['signal'] = pd.Series(pd.NA, index=local.index, dtype='string')
    local.loc[eligible, 'signal'] = '未同時符合兩項條件'
    local.loc[flagged, 'signal'] = '高齡占比達全國水準且涵蓋率低於全國'
    st.subheader('縣市指標與篩選提示')
    st.caption('提示條件採高齡比例 ≥ 全國且涵蓋率 < 全國。推估需求減使用量只是行政統計差額。'
               '服務量能、交通與跨縣市使用也會影響解讀。')
    fields = ['county_name', 'elderly_pct', 'coverage', 'coverage_vs_national', 'abc',
              'resource_density', 'demand', 'served', 'demand_gap', 'signal']
    table(local.sort_values('coverage_vs_national')[fields])
    export(local[fields], f'長照落差_{year}')


def query_page():
    st.title('資料查詢系統')
    table_name = st.selectbox('資料類型', list(TABLE_NAMES), format_func=TABLE_NAMES.get)
    data = db.query(table_name)
    years = sorted(data.query_year.unique(), reverse=True)
    first, second = st.columns(2)
    with first:
        counties = st.multiselect('縣市篩選（留空查詢全部）', list(AREAS), format_func=AREAS.get)
    with second:
        selected_years = st.multiselect('年份篩選（留空查詢全部）', years)
    if table_name == 'ltc_facilities':
        st.caption(ARCHIVE_NOTE + f' [衛福部長照地理資訊地圖]({ARCHIVE_MAP})')
        search = st.text_input('據點名稱關鍵字')
        kind = st.selectbox('據點類型', ['', 'A', 'B', 'C'], format_func=lambda item: item or '全部')
    else:
        search, kind = '', ''
    _, sortable = db.TABLES[table_name]
    sort = st.selectbox('排序欄位', ['query_year', *sortable], format_func=LABELS.get)
    direction = st.radio('排序方向', ['由新至舊／由大至小', '由舊至新／由小至大'], horizontal=True)
    result = db.query(table_name, counties, selected_years, search, kind, sort, direction.startswith('由新'))
    data_fields = [field for field in result.columns if field not in {'year', 'query_year', 'county_code', 'county_name'}]
    indicators = st.multiselect('顯示欄位', data_fields, default=data_fields, format_func=lambda key: LABELS.get(key, key),
                                key=f'query_fields_{table_name}')
    fields = ['county_name', 'county_code', 'query_year', *indicators]
    st.write(f'查詢結果共 {len(result):,} 筆')
    if result.empty:
        st.info('沒有符合條件的資料。')
    table(result[fields])
    export(result[fields], '長照資料查詢')
    sources = catalog(revision())
    if not result.empty:
        links = [f'[{sources.loc[key, "title"]}]({sources.loc[key, "official_url"]})'
                 for key in sorted(result.source_id.unique())]
        st.caption('資料來源｜' + ' · '.join(links))


def methods():
    st.title('資料來源與研究方法')
    st.subheader('統計定義')
    st.markdown('''
| 指標 | 計算方式 |
|---|---|
| 高齡人口比例 | 65 歲以上戶籍人口 ÷ 全年齡戶籍人口 × 100。全國以縣市人口加總核對。 |
| 長照服務涵蓋率 | 直接採用衛福部公布值。2021 年全國公布 56.60%，用原表人數回算為 56.6229%。 |
| A+B+C 布建合計 | A 社區整合型服務中心、B 長照特約服務單位、C 巷弄長照站的公布布建數相加。 |
| 資源密度 | 同統計日的布建合計或照服員登錄數 ÷ 65 歲以上人口 × 1,000。 |
| 年度變化與全國差 | 同定義的相鄰年度率差，或縣市率減當年全國率，單位為百分點。 |
| 推估需求減服務使用 | 用同份統計的需求和使用數相減。跨縣市服務與推估誤差都會影響結果。 |
''')
    st.markdown('''
- **2015–2018 口徑**以未聘外籍看護工家庭的服務使用量，對照給付及支付服務需求量。資料庫收錄 2017 全國及 2018 縣市。
- **2019–2021 口徑**將長照給付支付服務加上住宿式機構使用量，對照官方推估需求。
- **2022 年起長照 2.0 口徑**更新需求推估參數，將團體家屋住民及失智未失能、衰弱老人相關服務納入官方計算。
''')
    st.caption('戶籍地用於推估需求，服務地用於統計使用量，因此部分縣市涵蓋率超過 100%。'
               '65 歲以上人口提供人口結構參照，推估長照需求另依衛福部定義。')
    st.subheader('清理流程與完整度')
    st.write('統一 UTF-8、縣市代碼與名稱，換算民國年。人口核對全國總計，PDF 依表頭規格擷取並核對人數與比例。'
             '據點以機構代碼去重，保留多項服務關聯，缺值以空值保存。')
    for source_id, source in catalog(revision()).iterrows():
        with st.expander(source.title + ' · ' + source.period):
            st.caption(f'{source_id}｜{source.agency}｜{source.format}｜下載於 {source.downloaded_at}')
            st.write(f'原始列 {source.raw_rows:,} 筆，匯入 {source.cleaned_rows:,} 筆。'
                     + (f'涵蓋 {source.counties} 縣市。' if source.counties else '全國資料。'))
            st.write(source.fields)
            st.write(source.limitations)
            urls = source.download_url.splitlines()
            links = ' · '.join(f'[下載原檔 {number}]({url})' for number, url in enumerate(urls, 1))
            st.markdown(f'[官方來源]({source.official_url}) · {links} · [資料授權](https://data.gov.tw/license)')


PAGES = {
    '全臺總覽': overview,
    '縣市詳細分析': county,
    '縣市比較': comparison,
    '歷年趨勢': trend,
    '長照資源與需求落差分析': gaps,
    '資料查詢系統': query_page,
    '資料來源與研究方法': methods,
}
