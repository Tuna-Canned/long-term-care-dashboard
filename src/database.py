"""唯讀 SQLite 與固定查詢欄位。所有使用者輸入一律綁定參數。"""
from contextlib import closing
from pathlib import Path
import sqlite3

import pandas as pd

DATA = Path(__file__).resolve().parents[1] / 'data'
DB = DATA / 'dashboard.db'
TABLES = {
    'population': ('p.year', ('total', 'elderly')),
    'ltc_coverage': ('p.year', ('coverage', 'demand', 'served')),
    'ltc_resources': ('CAST(substr(p.stat_date, 1, 4) AS INTEGER)', ('a', 'b', 'c')),
    'ltc_workforce': ('CAST(substr(p.stat_date, 1, 4) AS INTEGER)', ('registrations',)),
    'ltc_facilities': ('CAST(substr(p.stat_date, 1, 4) AS INTEGER)', ('facility_name', 'facility_code')),
}


def read(sql, params=(), db=DB):
    with closing(sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True)) as connection:
        return pd.read_sql_query(sql, connection, params=tuple(params))


def sources():
    return read('SELECT * FROM data_sources ORDER BY source_id')


def query(table, counties=(), years=(), search='', facility_type='', sort=None, descending=False):
    year, fields = TABLES[table]
    sql = f'SELECT p.*, n.county_name, {year} AS query_year FROM {table} p JOIN counties n USING(county_code) WHERE 1=1'
    params = []
    for field, values in (('p.county_code', counties), (year, [int(y) for y in years])):
        if values:
            sql += f' AND {field} IN ({",".join("?" for _ in values)})'
            params.extend(values)
    if table == 'ltc_facilities':
        if search.strip():
            value = search.strip().replace('台', '臺')
            sql += " AND instr(replace(p.facility_name, '台', '臺'), ?) > 0"
            params.append(value)
        if facility_type:
            sql += ''' AND EXISTS (SELECT 1 FROM facility_services s
                                  WHERE s.facility_code=p.facility_code AND s.facility_type=?)'''
            params.append(facility_type)
        columns = '''(SELECT group_concat(facility_type || ' · ' || service_type, '｜')
                     FROM (SELECT facility_type, service_type FROM facility_services s
                           WHERE s.facility_code=p.facility_code ORDER BY 1,2)) AS services'''
        sql = sql.replace('SELECT p.*,', f'SELECT p.*, {columns},', 1)
    order = 'p.' + sort if sort in fields else year
    direction = 'DESC' if descending else 'ASC'
    unique = ', p.facility_code' if table == 'ltc_facilities' else ''
    return read(f'{sql} ORDER BY ({order}) IS NULL, {order} {direction}, p.county_code{unique}', params)
