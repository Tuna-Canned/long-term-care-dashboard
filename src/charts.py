"""Plotly 圖表共用樣式與統計期間呈現。"""
import pandas as pd
import plotly.express as px

from src.indicators import COVERAGE, LABELS, RESOURCES, WORKFORCE, metric_date

COLORS = ['#14766D', '#B35527', '#355C9B', '#7A497A', '#827428', '#387287', '#9B3F5A']


def styled(fig, height=440):
    fig.update_layout(
        height=height, font={'size': 15, 'color': '#172D35', 'family': 'Noto Sans CJK TC, Microsoft JhengHei, sans-serif'}, margin={'l': 20, 'r': 24, 't': 25, 'b': 35},
        legend={'orientation': 'h', 'y': -0.22, 'title_text': ''},
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        hoverlabel={'font_size': 15},
    )
    fig.update_xaxes(gridcolor='#E1EAE6', automargin=True)
    fig.update_yaxes(gridcolor='#E1EAE6', automargin=True)
    return fig


def ranking(frame, metric):
    shown = frame.dropna(subset=[metric]).sort_values([metric, 'county_name'])
    fig = px.bar(shown, x=metric, y='county_name', orientation='h', labels=LABELS,
                 color_discrete_sequence=[COLORS[0]], hover_data={metric: ':.2f', metric_date(metric): True})
    return styled(fig, max(345, len(shown) * 24 + 105))


def trend(frame, metric):
    columns = ['year', 'county_name', metric, metric_date(metric)]
    if metric in COVERAGE:
        columns.append('definition')
    elif metric in WORKFORCE:
        columns.append('scope')
    data = frame[columns].dropna(subset=[metric]).sort_values(['county_name', 'year']).copy()
    if data.empty:
        return None
    separator = data.groupby('county_name')['year'].diff().ne(1)
    if 'definition' in data:
        separator |= data.definition.ne(data.definition.shift())
    if 'scope' in data:
        separator |= data.scope.ne(data.scope.shift())
    if metric in RESOURCES or metric_date(metric) == 'pop_date':
        separator |= ~data[metric_date(metric)].str.endswith('12-31')
    data['segment'] = separator.cumsum()
    fig = px.line(data, x='year', y=metric, color='county_name', line_group='segment', markers=True,
                  labels=LABELS, color_discrete_sequence=COLORS, hover_data=columns[3:])
    fig.update_traces(connectgaps=False, line={'width': 3}, marker={'size': 8})
    fig.update_xaxes(dtick=1 if data.year.max() - data.year.min() < 14 else 2)
    if metric in COVERAGE:
        for year in (2019, 2022):
            if data.year.min() < year <= data.year.max():
                fig.add_vline(x=year - 0.5, line_dash='dot', line_color='#A56834')
    return styled(fig)


def resources(frame):
    data = frame.dropna(subset=['a', 'b', 'c']).sort_values('abc')
    long = data.melt(id_vars=['county_name', 'resource_date'], value_vars=['a', 'b', 'c'],
                     var_name='level', value_name='count')
    fig = px.bar(long, x='count', y='county_name', color='level', orientation='h', barmode='stack',
                 color_discrete_sequence=COLORS, labels={'count': '布建數（處）', 'county_name': '縣市',
                                                       'level': '據點類型', 'resource_date': '統計日期'},
                 hover_data=['resource_date'])
    return styled(fig, max(345, len(data) * 24 + 120))


def scatter(data, x, y):
    fig = px.scatter(data, x=x, y=y, hover_name='county_name', labels=LABELS,
                     color_discrete_sequence=[COLORS[0]])
    fig.update_traces(marker={'size': 11, 'opacity': 0.85})
    return styled(fig)


def county_map(frame, metric, geojson):
    data = frame.dropna(subset=[metric])
    fig = px.choropleth_map(
        data, geojson=geojson, map_style='white-bg', center={'lat': 23.55, 'lon': 120.45},
        zoom=6, locations='county_code', color=metric,
        hover_name='county_name', hover_data={'county_code': False, metric_date(metric): True},
        labels=LABELS, color_continuous_scale=['#E4F2ED', '#62AA9A', '#07564D'],
    )
    fig.update_layout(coloraxis_colorbar={'title': '百分比（%）'})
    return styled(fig, 590)
