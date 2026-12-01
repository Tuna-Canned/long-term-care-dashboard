"""資料表之間的對齊與集中指標。比例以百分值儲存。"""
import pandas as pd

from src.geography import NATIONAL

LABELS = {
    'year': '年度', 'query_year': '年度', 'county_name': '縣市／全國', 'county_code': '縣市代碼',
    'stat_date': '統計日期', 'full_year': '人口為年底值', 'source_id': '來源識別碼',
    'total': '總人口（人）', 'elderly': '65 歲以上人口（人）', 'elderly_pct': '高齡人口比例（%）',
    'demand': '長照推估需求（人）', 'served': '長照服務使用（人）', 'coverage': '長照服務涵蓋率（%）',
    'definition': '涵蓋率口徑', 'coverage_yoy': '涵蓋率年變化（百分點）',
    'coverage_vs_national': '涵蓋率與全國差（百分點）',
    'elderly_vs_national': '高齡人口比例與全國差（百分點）',
    'demand_gap': '推估需求減服務使用（人）',
    'a': 'A 社區整合型服務中心（處）', 'b': 'B 長照特約服務單位（處）',
    'c': 'C 巷弄長照站（處）', 'abc': 'A+B+C 布建合計（處）',
    'resource_density': '每千名高齡人口 A+B+C 布建數（處）',
    'registrations': '照服員登錄數（筆）', 'staff_density': '每千名高齡人口照服員登錄數（筆）',
    'facility_code': '機構代碼', 'facility_name': '機構名稱', 'institution_type': '機構種類代碼',
    'address': '地址', 'longitude': '經度', 'latitude': '緯度', 'services': '據點及特約服務',
    'category': '人力類別', 'scope': '人力口徑', 'unit': '單位', 'signal': '資源落差提示',
    'pop_date': '人口統計日期', 'coverage_date': '涵蓋率統計截止日',
    'resource_date': '布建統計日期', 'staff_date': '人力統計日期',
    'pop_source': '人口來源識別碼', 'coverage_source': '涵蓋率來源識別碼',
    'resource_source': '布建來源識別碼', 'staff_source': '人力來源識別碼',
}
METRICS = (
    'elderly_pct', 'elderly', 'total', 'coverage', 'demand', 'served', 'abc', 'a', 'b', 'c',
    'resource_density', 'registrations', 'staff_density', 'coverage_yoy', 'coverage_vs_national',
    'elderly_vs_national', 'demand_gap',
)
POP = {'total', 'elderly', 'elderly_pct', 'elderly_vs_national'}
COVERAGE = {'coverage', 'demand', 'served', 'coverage_yoy', 'coverage_vs_national', 'demand_gap'}
RESOURCES = {'a', 'b', 'c', 'abc', 'resource_density'}
WORKFORCE = {'registrations', 'staff_density'}
PERCENTAGES = {'elderly_pct', 'coverage'}
POINTS = {'coverage_yoy', 'coverage_vs_national', 'elderly_vs_national'}
DECIMALS = PERCENTAGES | POINTS | {'resource_density', 'staff_density'}
COUNTS = {'total', 'elderly', 'demand', 'served', 'abc', 'a', 'b', 'c', 'registrations', 'demand_gap'}


def ratio(numerator, denominator, scale):
    return numerator.div(denominator.where(denominator > 0)).mul(scale)


def period_frame(population, coverage, resources, workforce):
    pop = population.drop(columns='query_year').rename(columns={'stat_date': 'pop_date', 'source_id': 'pop_source'})
    cov = coverage.drop(columns=['query_year', 'county_name']).rename(
        columns={'stat_date': 'coverage_date', 'source_id': 'coverage_source'})
    cov = cov.sort_values(['county_code', 'year'])
    previous = cov.groupby(['county_code', 'definition'], sort=False)
    cov['coverage_yoy'] = previous.coverage.diff().where(previous.year.diff().eq(1)).round(2)
    cov['demand_gap'] = cov['demand'].sub(cov['served'])
    res = resources.drop(columns='county_name').rename(columns={'query_year': 'year', 'stat_date': 'resource_date',
                                                               'source_id': 'resource_source'})
    res['abc'] = res[['a', 'b', 'c']].sum(axis=1, min_count=3)
    staff = workforce.loc[workforce.category.eq('照顧服務員')].drop(columns=['county_name', 'category', 'unit'])
    staff = staff.rename(columns={'query_year': 'year', 'stat_date': 'staff_date', 'source_id': 'staff_source'})
    keys = ['year', 'county_code']
    frame = pop.merge(cov, on=keys, how='outer', validate='one_to_one')
    frame = frame.merge(res, on=keys, how='outer', validate='one_to_one')
    frame = frame.merge(staff, on=keys, how='outer', validate='one_to_one')
    frame['elderly_pct'] = ratio(frame.elderly, frame.total, 100)
    frame['resource_density'] = ratio(frame.abc, frame.elderly, 1000).where(frame.pop_date.eq(frame.resource_date))
    frame['staff_density'] = ratio(frame.registrations, frame.elderly, 1000).where(frame.pop_date.eq(frame.staff_date))
    national = frame.loc[frame.county_code.eq(NATIONAL), ['year', 'coverage', 'elderly_pct']].set_index('year')
    frame['coverage_vs_national'] = (frame.coverage - frame.year.map(national.coverage)).round(2)
    frame['elderly_vs_national'] = frame.elderly_pct - frame.year.map(national.elderly_pct)
    return frame.sort_values(keys)


def metric_date(metric):
    if metric in POP:
        return 'pop_date'
    if metric in COVERAGE:
        return 'coverage_date'
    if metric in RESOURCES:
        return 'resource_date'
    return 'staff_date'


def metric_source(metric):
    return metric_date(metric).replace('_date', '_source')


def value_text(value, metric):
    if pd.isna(value):
        return '無資料'
    if metric in PERCENTAGES:
        return f'{value:,.2f}%'
    if metric in POINTS:
        return f'{value:+,.2f} 百分點'
    if metric in DECIMALS:
        return f'{value:,.2f}'
    return f'{value:,.0f}'


def localized(frame):
    count_columns = COUNTS.intersection(frame.columns)
    return frame.astype({column: 'Int64' for column in count_columns}).rename(columns=LABELS)


def csv_bytes(frame):
    return localized(frame).to_csv(index=False, lineterminator='\r\n').encode('utf-8-sig')


def paired(frame, x, y):
    data = frame.dropna(subset=[x, y])
    return data, (data[x].corr(data[y], method='pearson')
                  if len(data) >= 3 and data[x].nunique() > 1 and data[y].nunique() > 1 else None)
