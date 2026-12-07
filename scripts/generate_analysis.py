"""由部署用資料庫產製繁中研究分析、圖表 PNG 及統計表 CSV。"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')

from matplotlib import font_manager, pyplot as plt
from matplotlib.ticker import StrMethodFormatter

from src import database as db
from src.geography import NATIONAL
from src.indicators import csv_bytes, paired, period_frame

DOCS = Path(__file__).resolve().parents[1] / 'docs'
EXPORTS = DOCS / 'figures'
TEAL, AMBER, INK = '#14766D', '#B35527', '#172D35'


def setup_style(font_path=None):
    if font_path:
        font_manager.fontManager.addfont(font_path)
    installed = {font.name for font in font_manager.fontManager.ttflist}
    fonts = [name for name in ('Noto Sans CJK TC', 'Microsoft JhengHei', 'PingFang TC') if name in installed]
    if not fonts:
        raise RuntimeError('圖表輸出需安裝 Noto Sans CJK TC 或微軟正黑體')
    plt.rcParams.update({'font.family': fonts[0], 'font.size': 13, 'text.color': INK, 'axes.labelcolor': INK,
                         'axes.titleweight': 'bold', 'axes.spines.top': False, 'axes.spines.right': False})


def publish(fig, title, source, filename):
    fig.suptitle(title, fontsize=21, fontweight='bold', y=0.98)
    fig.text(0.04, 0.02, source, fontsize=10, color='#465B61')
    fig.tight_layout(rect=(0.025, 0.065, 0.975, 0.93))
    fig.savefig(EXPORTS / (filename + '.png'), dpi=150, facecolor='white')
    plt.close(fig)


def extrema(rows, metric):
    return rows.loc[rows[metric].idxmax()], rows.loc[rows[metric].idxmin()]


def generate(font_path=None):
    setup_style(font_path)
    EXPORTS.mkdir(parents=True, exist_ok=True)
    sources = db.sources().set_index('source_id')
    frame = period_frame(*(db.query(name) for name in db.TABLES if name != 'ltc_facilities'))
    national = frame.loc[frame.county_code.eq(NATIONAL)].set_index('year')
    local = frame[frame.county_code.ne(NATIONAL)]
    main = local[local.year.eq(2025)]
    late = national.loc[2025]
    first, partial = national.loc[2007], national.loc[2026]
    staff = local[local.year.eq(2024)].dropna(subset=['registrations'])
    elder_high, elder_low = extrema(main, 'elderly_pct')
    count_high, _ = extrema(main, 'elderly')
    coverage_high, coverage_low = extrema(main, 'coverage')
    resource_high, resource_low = extrema(main, 'abc')
    density_high, density_low = extrema(main, 'resource_density')
    staff_high, staff_low = extrema(staff, 'registrations')
    staff_density_high, staff_density_low = extrema(staff, 'staff_density')
    gaps = main[(main.elderly_pct >= late.elderly_pct) & (main.coverage < late.coverage)].sort_values('coverage')
    variables = [('高齡人口比例', 'elderly_pct'), ('每千名高齡人口布建數', 'resource_density')]
    correlations = []
    for name, key in variables:
        valid, value = paired(main, key, 'coverage')
        correlations.append(f'{name}與涵蓋率 r = {value:.3f}（n = {len(valid)}）')

    tables = {
        '2025_counties': main[['year', 'county_name', 'elderly', 'elderly_pct', 'coverage', 'coverage_vs_national',
                              'demand', 'served', 'demand_gap', 'a', 'b', 'c', 'abc', 'resource_density',
                              'pop_source', 'coverage_source', 'resource_source']],
        'national_trends': national.reset_index()[['year', 'total', 'elderly', 'elderly_pct', 'pop_date',
                                                   'coverage', 'coverage_yoy', 'definition', 'demand', 'served',
                                                   'abc', 'resource_date', 'registrations', 'scope',
                                                   'pop_source', 'coverage_source', 'resource_source', 'staff_source']],
        '2024_workforce': staff[['year', 'county_name', 'elderly', 'registrations', 'staff_density', 'scope',
                                 'staff_source', 'pop_source']],
        '2026_aug_resources': local.loc[local.year.eq(2026), ['year', 'county_name', 'pop_date', 'elderly', 'a', 'b',
                                                            'c', 'abc', 'resource_density', 'resource_date',
                                                            'pop_source', 'resource_source']],
    }
    for filename, table in tables.items():
        (EXPORTS / (filename + '.csv')).write_bytes(csv_bytes(table))

    fig, ax = plt.subplots(figsize=(10.8, 5.6))
    complete = national[national.full_year.eq(1)]
    ax.plot(complete.index, complete.elderly / 1e6, color=TEAL, marker='o', markersize=4)
    ax.scatter([2026], [partial.elderly / 1e6], color=AMBER, label='2026 年 8 月快照')
    ax.set(ylabel='65 歲以上戶籍人口（百萬人）', xlabel='西元年')
    ax.legend(loc='upper left', frameon=False)
    ax.grid(axis='y', alpha=.25)
    publish(fig, '全國高齡人口變化', '資料來源｜內政部戶政司縣市年底人口表、2026 年 8 月戶籍人口 API',
            'population_trend')

    fig, ax = plt.subplots(figsize=(10.8, 5.6))
    for (name, rows), color in zip(national.dropna(subset=['coverage']).groupby('definition', sort=False), (TEAL, AMBER, '#355C9B')):
        ax.plot(rows.index, rows.coverage, label=name, marker='o', color=color)
    for year in (2019, 2022):
        ax.axvline(year - .5, color='#9AA8AB', linestyle=':')
    ax.set(ylabel='公布涵蓋率（%）', xlabel='西元年')
    ax.legend(title='統計口徑', frameon=False)
    ax.grid(axis='y', alpha=.25)
    publish(fig, '全國長照服務涵蓋率', '資料來源｜衛福部長照 3.0 核定本、長照服務涵蓋率年度表',
            'coverage_trend')

    fig, ax = plt.subplots(figsize=(10.8, 8))
    ordered = main.sort_values('resource_density')
    ax.barh(ordered.county_name, ordered.resource_density, color=TEAL)
    ax.axvline(late.resource_density, color=AMBER, linestyle='--', label='全國密度')
    ax.set(xlabel='每千名 65 歲以上人口 A+B+C 布建數（處）')
    ax.legend(loc='lower right', frameon=False)
    ax.grid(axis='x', alpha=.22)
    publish(fig, '2025 年底各縣市長照資源密度', '資料來源｜衛福部 A／B／C 布建表、內政部戶政司年底人口',
            'resource_density_2025')

    fig, ax = plt.subplots(figsize=(10.8, 5.6))
    ax.scatter(main.resource_density, main.coverage, color=TEAL, s=56)
    for name in ('臺北市', '臺東縣', '連江縣', '金門縣', '嘉義縣'):
        row = main[main.county_name.eq(name)].iloc[0]
        ax.annotate(name, (row.resource_density, row.coverage), xytext=(7, 5), textcoords='offset points', fontsize=11)
    ax.axhline(late.coverage, color=AMBER, linestyle='--', label='全國涵蓋率')
    ax.set(xlabel='每千名 65 歲以上人口 A+B+C 布建數（處）', ylabel='涵蓋率（%）')
    ax.legend(loc='lower right', frameon=False)
    ax.grid(alpha=.22)
    publish(fig, '2025 年各縣市長照資源密度與涵蓋率', '資料來源｜衛福部布建及涵蓋率年度表、內政部戶政司',
            'resources_and_coverage_2025')

    fig, ax = plt.subplots(figsize=(10.8, 8))
    ordered = staff.sort_values('staff_density')
    ax.barh(ordered.county_name, ordered.staff_density, color=TEAL)
    ax.set(xlabel='每千名 65 歲以上人口照服員登錄數（筆）')
    ax.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
    ax.grid(axis='x', alpha=.22)
    publish(fig, '2024 年各縣市照顧服務員登錄密度', '資料來源｜衛福部照顧服務員人數縣市表（排除 C 據點）、內政部戶政司',
            'workforce_density_2024')

    def refs(*ids):
        return ' '.join(f'[{sources.loc[key, "title"]}]({sources.loc[key, "official_url"]})' for key in ids)

    lines = ['# 臺灣各縣市長照資源與服務涵蓋率分析', '', '期末專題研究成果｜2026-12-01', '',
             '## 資料蒐集成果', '', '| 資料 | 統計期間 | 原始列 | 匯入列 | 縣市 |', '|---|---|---:|---:|---:|']
    for key, source in sources.iterrows():
        lines.append(f'| [{source.title}]({source.official_url}) | {source.period} | {source.raw_rows:,} | {source.cleaned_rows:,} | {source.counties or "全國"} |')
    lines += ['', '同一年度有縣市與全國時，全國列計入筆數。計畫表 2.5 與年度表重疊 92 筆公布率完全相同。'
               '資料庫優先使用年度表，並保留各來源雜湊及下載日。詳見[資料來源](data_sources.md)與[研究方法](methodology.md)。',
              '', '## 高齡人口分布與長期變化', '',
              f'- 全國 65 歲以上設籍人口由 2007 年底 {first.elderly:,.0f} 人（{first.elderly_pct:.2f}%）增至 2025 年底 '
              f'{late.elderly:,.0f} 人（{late.elderly_pct:.2f}%），增加 {late.elderly - first.elderly:,.0f} 人、'
              f'{late.elderly_pct - first.elderly_pct:.2f} 個百分點。{refs("population")}',
              f'- 2025 年底，{elder_high.county_name}高齡占比最高（{elder_high.elderly_pct:.2f}%），'
              f'{elder_low.county_name}最低（{elder_low.elderly_pct:.2f}%），相差 {elder_high.elderly_pct - elder_low.elderly_pct:.2f} 個百分點。'
              f'高齡人口數最多的是{count_high.county_name}（{count_high.elderly:,.0f} 人），占該縣市 {count_high.elderly_pct:.2f}%。{refs("population")}',
              f'- 2026 年 8 月底全國 65 歲以上人口 {partial.elderly:,.0f} 人，占 {partial.elderly_pct:.2f}%。'
              f'圖表以快照點標示。{refs("population_partial")}',
              '', '## 長照據點與人力', '',
              f'- 2025 年底全國官方布建合計 {late.abc:,.0f} 處，其中 A 有 {late.a:,.0f} 處、B 有 {late.b:,.0f} 處、C 有 {late.c:,.0f} 處。'
              f'{resource_high.county_name}有 {resource_high.abc:,.0f} 處，{resource_low.county_name}有 {resource_low.abc:,.0f} 處。'
              f'每千名高齡人口布建數以{density_high.county_name} {density_high.resource_density:.2f} 處最高、'
              f'{density_low.county_name} {density_low.resource_density:.2f} 處最低，全國為 {late.resource_density:.2f} 處。'
              f'A、B、C 類型可重疊，且總量無法反映各站服務量能。{refs("resources_2025", "population")}',
              f'- 全國已查得布建統計為 2017 年 {national.loc[2017, "abc"]:,.0f} 處、2024 年底 {national.loc[2024, "abc"]:,.0f} 處、'
              f'2025 年底 {late.abc:,.0f} 處。2026 年 8 月同日快照為 {partial.abc:,.0f} 處，'
              f'每千名高齡人口 {partial.resource_density:.2f} 處。缺年及期中快照於趨勢分段。'
              f'{refs("resources_plan", "resources_2025", "resources_2026", "population_partial")}',
              f'- 2024 年縣市照服員登錄數（排除 C）以{staff_high.county_name} {staff_high.registrations:,.0f} 筆最多、'
              f'{staff_low.county_name} {staff_low.registrations:,.0f} 筆最少。校正高齡人口規模後，'
              f'{staff_density_high.county_name}每千人 {staff_density_high.staff_density:.2f} 筆最高，'
              f'{staff_density_low.county_name} {staff_density_low.staff_density:.2f} 筆最低。{refs("workforce_county", "population")}',
              f'- 全國場域表 2024 年為 {national.loc[2024, "registrations"]:,.0f} 筆，2025 年為 {late.registrations:,.0f} 筆。'
              f'現有數字是登錄次數，職類或登錄地點可能重複，無法估算實際在職人數。{refs("workforce_history")}',
              '', '## 長照服務涵蓋率', '',
              f'- 2019–2021 年使用相同口徑，全國由 {national.loc[2019, "coverage"]:.2f}% 升至 {national.loc[2021, "coverage"]:.2f}%，'
              f'增加 {national.loc[2021, "coverage"] - national.loc[2019, "coverage"]:.2f} 個百分點。'
              f'2022–2025 年採更新口徑，由 {national.loc[2022, "coverage"]:.2f}% 升至 {late.coverage:.2f}%，'
              f'增加 {late.coverage - national.loc[2022, "coverage"]:.2f} 個百分點。2025 年需求 {late.demand:,.0f} 人、'
              f'服務使用 {late.served:,.0f} 人。2019 與 2022 年有定義分界，跨分界升幅同時包含量測方式改變。'
              f'{refs("coverage_plan", "coverage_annual")}',
              f'- 2025 年{coverage_high.county_name} {coverage_high.coverage:.2f}% 居首，'
              f'{coverage_low.county_name} {coverage_low.coverage:.2f}% 居末，相差 {coverage_high.coverage - coverage_low.coverage:.2f} 個百分點。'
              f'有 {int(main.coverage.gt(100).sum())} 縣市超過 100%，衛福部指出部分服務可跨縣市使用。'
              f'{refs("coverage_annual")}',
              '', '## 需求與資源落差', '',
              f'以 2025 年同年度 22 縣市成對資料計算 Pearson 描述性相關，{"，".join(correlations)}。'
              f'這些線性關聯受戶籍地與服務地差異、各類布建組成及高低值縣市影響。'
              f'{refs("population", "resources_2025", "coverage_annual")}', '',
              '下表列出高齡比例至少達全國且涵蓋率低於全國的縣市，作為查核服務可近性的起點。', '',
              '| 縣市 | 高齡比例 | 涵蓋率 | 與全國率差（百分點） | 每千人布建 | 需求減服務（人） |',
              '|---|---:|---:|---:|---:|---:|']
    for item in gaps.itertuples():
        lines.append(f'| {item.county_name} | {item.elderly_pct:.2f}% | {item.coverage:.2f}% | {item.coverage_vs_national:+.2f} | '
                     f'{item.resource_density:.2f} | {item.demand_gap:,.0f} |')
    island = main[main.county_name.eq('連江縣')].iloc[0]
    lines += ['', f'2025 年連江縣每千名高齡人口布建 {island.resource_density:.2f} 處，同時涵蓋率為 {island.coverage:.2f}%。'
                  f'該年布建共 {island.abc:.0f} 處（A {island.a:.0f}、B {island.b:.0f}、C {island.c:.0f}），'
                  f'高齡人口 {island.elderly:,.0f} 人。小人口分母會放大密度，類型與交通可近性仍需另行檢查。'
                  f'{refs("population", "resources_2025", "coverage_annual")}',
              '', '## 結論與後續研究', '',
              f'在 2022–2025 年的長照 2.0 同口徑資料中，全國涵蓋率上升 {late.coverage - national.loc[2022, "coverage"]:.2f} 個百分點，'
              f'2025 年縣市間仍有 {coverage_high.coverage - coverage_low.coverage:.2f} 個百分點差距。'
              '後續可優先訪查上表縣市及離島，蒐集候位時間、實際服務量能、移動距離與跨縣市服務流向，'
              '與需求推估一起檢視區域配置。平台可供課堂驗證來源、比較同年度指標及下載統計表。'
              f'{refs("coverage_annual")}',
              '', '目前缺少連續的縣市布建與人力時間序列。封存名冊供歷史查詢，查找現行服務請使用衛福部官方地圖。'
              '研究採縣市層級資料，縣內城鄉差異、服務品質及個人層級需求無法由這些指標辨識。'
              '資料年份或統計日期缺漏處保留空值。', '',
              '## 簡報用圖表與統計表', '',
              '- [全國高齡人口圖](figures/population_trend.png)與[全國歷年統計表](figures/national_trends.csv)',
              '- [全國涵蓋率圖](figures/coverage_trend.png)與[全國歷年統計表](figures/national_trends.csv)',
              '- [2025 年布建密度圖](figures/resource_density_2025.png)、[密度及涵蓋率散布圖](figures/resources_and_coverage_2025.png)與[縣市統計表](figures/2025_counties.csv)',
              '- [2024 年人力密度圖](figures/workforce_density_2024.png)與[縣市人力表](figures/2024_workforce.csv)',
              '- [2026 年 8 月布建與人口快照表](figures/2026_aug_resources.csv)', '']
    (DOCS / 'analysis_results.md').write_text('\n'.join(lines), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--font', type=Path)
    generate(parser.parse_args().font)
