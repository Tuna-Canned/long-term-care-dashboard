"""驗證官方資料並建置部署用 SQLite。以 python -m scripts.build_database 執行。"""
import argparse
from collections import Counter
from contextlib import closing
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import shapefile
from pyproj import Transformer
from shapely import coverage_simplify, get_coordinates, make_valid, set_precision, transform
from shapely.geometry import MultiPolygon, Polygon, mapping, shape

from scripts.download_data import LTC, RAW, RIS
from src import data_processing as etl
from src.geography import AREAS, COUNTIES, NATIONAL

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
LICENSE = '政府資料開放授權條款第1版｜https://data.gov.tw/license'
ARCHIVE_DATE = '2020-08-01'
POP_API = ['pop26.json', *(f'pop26-{i}.json' for i in range(2, 5))]


def boundaries(path):
    with ZipFile(path) as archive:
        files = {ext: [n for n in archive.namelist() if n.lower().endswith('.' + ext)]
                 for ext in ('shp', 'shx', 'dbf')}
        with shapefile.Reader(**{ext: BytesIO(archive.read(names[0])) for ext, names in files.items()},
                              encoding='utf-8') as reader:
            entries = list(reader.iterShapeRecords())
    convert = Transformer.from_crs(3824, 4326, always_xy=True).transform
    features = []
    geometries = []
    for entry in entries:
        code, name = entry.record['COUNTYCODE'], etl.compact(entry.record['COUNTYNAME'])
        if COUNTIES[code] != name:
            raise ValueError(f'界線縣市名稱與代碼不符：{code} {name}')
        geometry = make_valid(transform(shape(entry.shape.__geo_interface__), convert, interleaved=False))
        if geometry.geom_type == 'GeometryCollection':
            geometry = MultiPolygon([part for part in geometry.geoms if isinstance(part, Polygon)])
        geometries.append(geometry)
        features.append({'type': 'Feature', 'id': code, 'properties': {'name': name}})
    etl.assert_areas((feature['id'] for feature in features), COUNTIES)
    for feature, geometry in zip(features, coverage_simplify(geometries, 0.001)):
        geometry = set_precision(geometry, 0.00001)
        if geometry.is_empty or not geometry.is_valid or len(get_coordinates(geometry)) < 4:
            raise ValueError(f'簡化後界線異常：{feature["id"]}')
        feature['geometry'] = mapping(geometry)
    return {'type': 'FeatureCollection', 'features': features}


def build(raw, output):
    manifest = json.loads((raw / 'manifest.json').read_text(encoding='utf-8'))
    for name, entry in manifest.items():
        if hashlib.sha256((raw / name).read_bytes()).hexdigest() != entry['sha256']:
            raise ValueError(f'原始檔雜湊不符：{name}')
    pop, pop_raw = etl.population_ods(raw / 'pop.ods')
    partial, pop_partial_raw = etl.population_api([raw / name for name in POP_API])
    if next(row[2:4] for row in partial if row[1] == NATIONAL) != (23_224_721, 4_790_071):
        raise ValueError('2026 年 8 月全國人口與戶政司月報不符')
    rates, annual_raw, conflicts, rounding = etl.coverage(raw / 'plan.pdf', raw / 'old.pdf')
    if conflicts:
        raise ValueError(f'兩份官方涵蓋率發布值不同，請查明版本：{conflicts}')
    annual_resources = etl.resources(raw / 'resources.pdf', '2025-12-31', 'resources_2025')
    partial_resources = etl.resources(raw / 'resources26.pdf', '2026-08-31', 'resources_2026')
    resource_history = etl.national_resources(raw / 'plan.pdf')
    workforce, workforce_history = etl.registrations(raw / 'staff24.csv', raw / 'staff.pdf')
    facilities, services, facilities_raw, invalid_coordinates = etl.facilities(raw / 'abc-archive.csv', ARCHIVE_DATE, 'facilities_archive')
    map_data = boundaries(raw / 'boundaries.zip')
    sources = []

    def source(source_id, title, agency, official_url, files, period, raw_rows, cleaned_rows, counties, fields, limitations):
        entries = [manifest[name] for name in files]
        sources.append((source_id, title, agency, official_url, '\n'.join(entry['download_url'] for entry in entries),
                        max(entry['downloaded_at'] for entry in entries), period, Path(files[0]).suffix[1:].upper(),
                        raw_rows, cleaned_rows, counties, fields, limitations, LICENSE,
                        '\n'.join(entry['sha256'] for entry in entries)))

    home, health = '內政部戶政司', '衛生福利部'
    source('population', '縣市三階段人口及扶養比', home, RIS + 'toMain_panel', ['pop.ods'],
           '2007–2025 年各年 12 月底', pop_raw, len(pop), 22, '區域、全年齡總人口、0–14／15–64／65+ 人口',
           '2007–2009 按現行縣市邊界合併原臺中、臺南、高雄縣市。原桃園縣及臺北縣以現行名稱呈現。')
    source('population_partial', '村里戶數、單一年齡人口', home, 'https://data.gov.tw/dataset/77132', POP_API,
           '2026-08-31（未滿年度）', pop_partial_raw, len(partial), 22, '村里、行政區碼、人口總數、各年齡性別人口',
           '採與最新布建表相同的 8 月底。縣市加總後與戶政司全國月報比對。')
    source('coverage_plan', '長照十年計畫 3.0 核定本（表 2.1、2.5）', health, LTC + 'cp-6572-85008-207.html',
           ['plan.pdf'], '2017 全國、2018–2024 各縣市', 169,
           sum(row[-1] == 'coverage_plan' for row in rates), 22, '表 2.5 涵蓋率，表 2.1 全國需求與服務數',
           '年度統計表優先。2018 表 2.1 人數口徑與表 2.5 不同，故涵蓋率對應人數留空。')
    source('coverage_annual', '長照服務涵蓋率年度表', health, LTC + 'lp-6485-207-1-60.html', ['old.pdf'],
           '2021–2025 各年 1–12 月', annual_raw, annual_raw, 22, '各縣市及全國推估需求、服務使用、公布涵蓋率',
           '2021 全國公布 56.60%，原人數回算 56.6229%。跨縣市服務可使公布比率超過 100%。')
    for source_id, file, date, official in (
        ('resources_2025', 'resources.pdf', '2025-12-31', 'lp-6485-207.html'),
        ('resources_2026', 'resources26.pdf', '2026-08-31（未滿年度）', 'lp-7438-207.html'),
    ):
        source(source_id, '各縣市長照資源布建情形', health, LTC + official, [file],
               date, 23, 23, 22, 'A 社區整合型服務中心、B 長照特約服務單位、C 巷弄長照站的實際布建數',
               'A+B+C 為官方布建加總。三類可能重疊，B 依特約單位統計。')
    source('resources_plan', '長照十年計畫 3.0 核定本（第二章）', health, LTC + 'cp-6572-85008-207.html',
           ['plan.pdf'], '2017、2024 年底全國', 2, 2, 0, '全國 A、B、C 布建數',
           '官方段落只列兩個比較時間點，沒有逐年縣市值。')
    source('workforce_county', '113年長期照顧十年計畫2.0－照顧服務員人數', health,
           'https://data.gov.tw/dataset/173368', ['staff24.csv'], '2024 全年', len(workforce), len(workforce), 22,
           '照顧服務員男、女及總登錄數', '不歸人統計，排除 C 據點。原 CSV 無全國列。')
    source('workforce_history', '歷年照顧服務員人數（全國各執業場域）', health, LTC + 'lp-6485-207-1-60.html',
           ['staff.pdf'], '2021–2025 各年 12 月底', len(workforce_history) // 5, len(workforce_history), 0,
           '全國居家式、社區式、住宿式、C 據點及總登錄數',
           '2024 年起納入榮民之家。2021–2023 年四類加總與原表總計不同，保留公布總計與分項。')
    source('facilities_archive', '長照ABC據點（國網中心封存原始檔）', health,
           'https://scidm.nchc.org.tw/dataset/best_wish88270', ['abc-archive.csv'], f'{ARCHIVE_DATE} 封存',
           facilities_raw, len(facilities), 22, '機構代碼、名稱、縣市、地址、經緯度、機構種類、O_ABC、特約服務',
           f'封存日期使用國網中心資源時間。即時下載網址於取用時回傳 404。去重後 {len(services):,} 種機構與服務關聯。')
    source('boundaries', '最新直轄市、縣市界線（TWD97 經緯度）', '內政部國土測繪中心',
           'https://data.gov.tw/dataset/7441', ['boundaries.zip'], '原始圖檔 2020-08-20 版',
           len(map_data['features']), len(map_data['features']), 22, '縣市代碼、縣市名稱、多邊形',
           '由 EPSG:3824 轉至 WGS84，簡化界線供展示。')

    tables = {
        'counties': [(code, name, int(code == NATIONAL)) for code, name in AREAS.items()],
        'data_sources': sources,
        'population': pop + partial,
        'ltc_coverage': rates,
        'ltc_resources': resource_history + annual_resources + partial_resources,
        'ltc_workforce': workforce + workforce_history,
        'ltc_facilities': facilities,
        'facility_services': services,
    }
    output.mkdir(parents=True, exist_ok=True)
    processed = output / 'processed'
    processed.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output) as temporary:
        temp = Path(temporary)
        with closing(sqlite3.connect(temp / 'dashboard.db')) as connection, connection:
            connection.executescript((ROOT / 'src' / 'schema.sql').read_text(encoding='utf-8'))
            for table, rows in tables.items():
                marks = ','.join('?' for _ in rows[0])
                connection.executemany(f'INSERT INTO {table} VALUES({marks})', rows)
            if connection.execute('PRAGMA foreign_key_check').fetchall() or connection.execute('PRAGMA integrity_check').fetchone() != ('ok',):
                raise ValueError('SQLite 完整性檢查失敗')
        metadata = {
            'tables': {table: len(rows) for table, rows in tables.items()},
            'source_files': manifest,
            'coverage_overlap': 92,
            'coverage_rounding_exceptions': rounding,
            'coverage_national_only': [2017],
            'resources_national_only': [2017, 2024],
            'workforce_county_only_years': [2024],
            'facility_archive_missing_coordinates_raw': invalid_coordinates,
            'facility_archive_missing_coordinates_clean': sum(row[5] is None for row in facilities),
            'county_facility_counts': dict(Counter(row[2] for row in facilities)),
        }
        (temp / 'validation.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        (temp / 'counties.geojson').write_text(json.dumps(map_data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
        for filename in ('validation.json', 'counties.geojson'):
            (temp / filename).replace(processed / filename)
        (temp / 'dashboard.db').replace(output / 'dashboard.db')
    print(json.dumps(metadata['tables'], ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, default=RAW)
    parser.add_argument('--output', type=Path, default=DATA)
    args = parser.parse_args()
    build(args.raw, args.output)
