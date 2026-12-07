import codecs
import json
from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest

from src import charts, database as db
from src.geography import AREAS, COUNTIES, NATIONAL
from src.indicators import LABELS, csv_bytes, period_frame


class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.population, cls.coverage, cls.resources, cls.workforce = (
            db.query(table) for table in db.TABLES if table != 'ltc_facilities'
        )
        cls.metrics = period_frame(cls.population, cls.coverage, cls.resources, cls.workforce)

    def test_codes_match_all_official_shapes(self):
        counties = db.read('SELECT county_code, county_name FROM counties ORDER BY county_code')
        self.assertEqual(dict(counties.itertuples(index=False, name=None)), AREAS)
        self.assertEqual(len(COUNTIES), 22)
        geo = json.loads((db.DATA / 'processed' / 'counties.geojson').read_text(encoding='utf-8'))
        self.assertEqual({x['id']: x['properties']['name'] for x in geo['features']}, COUNTIES)
        self.assertTrue(all(x['geometry']['type'] in ('Polygon', 'MultiPolygon') for x in geo['features']))

    def test_integrity_and_provenance(self):
        self.assertEqual(db.read('PRAGMA integrity_check').iloc[0, 0], 'ok')
        self.assertTrue(db.read('PRAGMA foreign_key_check').empty)
        for name, size in {'population': 460, 'ltc_coverage': 185, 'ltc_resources': 48,
                           'ltc_workforce': 47, 'ltc_facilities': 7531, 'facility_services': 9445}.items():
            self.assertEqual(db.read(f'SELECT count(*) FROM {name}').iloc[0, 0], size)
        manifest = json.loads((db.DATA / 'processed' / 'validation.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest['source_files']), 13)
        self.assertTrue(all(x['download_url'].startswith('https://') and len(x['sha256']) == 64
                            for x in manifest['source_files'].values()))
        self.assertEqual(manifest['coverage_overlap'], 92)

    def test_population_by_year(self):
        self.assertEqual(set(self.population.year), set(range(2007, 2027)))
        for year, rows in self.population.groupby('year'):
            with self.subTest(year=year):
                self.assertEqual(set(rows.county_code), set(AREAS))
                national = rows.loc[rows.county_code.eq(NATIONAL)].iloc[0]
                local = rows.loc[rows.county_code.ne(NATIONAL)]
                self.assertEqual(local.total.sum(), national.total)
                self.assertEqual(local.elderly.sum(), national.elderly)
                self.assertTrue((local.total >= local.elderly).all())
                self.assertEqual(national.stat_date, f'{year}-12-31' if year < 2026 else '2026-08-31')
        result = self.metrics.query('year == 2025 and county_code == @NATIONAL').iloc[0]
        self.assertEqual(result.elderly, 4_673_155)
        self.assertAlmostEqual(result.elderly_pct, 100 * 4_673_155 / 23_299_132)

    def test_coverage_accuracy_and_missing_values(self):
        national = self.coverage[self.coverage.county_code.eq(NATIONAL)].set_index('year')
        self.assertEqual(national.coverage.tolist(), [20.30, 37.82, 47.26, 54.69, 56.60, 69.51, 80.19, 84.86, 94.52])
        counties = self.coverage[self.coverage.county_code.ne(NATIONAL)]
        self.assertTrue(counties[counties.year.lt(2021)].demand.isna().all())
        for year, rows in counties.groupby('year'):
            self.assertEqual(set(rows.county_code), set(COUNTIES))
            self.assertGreaterEqual(year, 2018)
        known = self.coverage.dropna(subset=['demand'])
        recomputed = known.served / known.demand * 100
        exception = known.county_code.eq(NATIONAL) & known.year.eq(2021)
        self.assertTrue(((recomputed - known.coverage).abs()[~exception] < .00501).all())
        self.assertAlmostEqual(recomputed[exception].iloc[0], 56.6228936, places=5)
        self.assertEqual(self.coverage.query('year == 2025 and county_code == "10010"').coverage.iloc[0], 129.00)
        self.assertTrue(self.metrics[self.metrics.year.isin([2019, 2022])].coverage_yoy.isna().all())

    def test_resource_density_and_workforce_scope(self):
        for date, data in self.resources.groupby('stat_date'):
            expected = AREAS if date in ('2025-12-31', '2026-08-31') else [NATIONAL]
            self.assertEqual(set(data.county_code), set(expected))
        row = self.metrics.query('year == 2025 and county_code == @NATIONAL').iloc[0]
        self.assertEqual(row.abc, 15962)
        self.assertAlmostEqual(row.resource_density, 15962 / 4673155 * 1000)
        local = self.workforce[self.workforce.county_code.ne(NATIONAL)]
        self.assertEqual(set(local.county_code), set(COUNTIES))
        self.assertEqual(set(local.query_year), {2024})
        self.assertEqual(set(self.workforce.unit), {'登錄數'})

    def test_archive_filters_deduplication_and_excel(self):
        all_facilities = db.query('ltc_facilities')
        self.assertTrue(all_facilities.facility_code.is_unique)
        self.assertEqual(set(all_facilities.county_code), set(COUNTIES))
        self.assertEqual(set(all_facilities.query_year), {2020})
        self.assertTrue(db.query('ltc_facilities', search='此名稱確定無匹配').empty)
        self.assertTrue(db.query('ltc_facilities', years=[2025]).empty)
        b = db.query('ltc_facilities', counties=['63000'], years=[2020], facility_type='B', search='台北')
        self.assertGreater(len(b), 0)
        self.assertTrue(b.services.str.contains('B · ', regex=False).all())
        self.assertTrue(b.facility_name.str.replace('台', '臺').str.contains('臺北').all())
        export = csv_bytes(b[['facility_code', 'facility_name']])
        self.assertTrue(export.startswith(codecs.BOM_UTF8))
        self.assertIn('機構代碼,機構名稱', export.decode('utf-8-sig'))

    def test_chart_values_and_breaks(self):
        counties = self.metrics[self.metrics.county_code.ne(NATIONAL)]
        latest = counties[counties.year.eq(2025)]
        bars = charts.ranking(latest, 'coverage').data[0]
        self.assertEqual(dict(zip(bars.y, bars.x)), dict(zip(latest.county_name, latest.coverage)))
        national = self.metrics[self.metrics.county_code.eq(NATIONAL)]
        self.assertEqual([list(trace.x) for trace in charts.trend(national, 'coverage').data],
                         [[2017, 2018], [2019, 2020, 2021], [2022, 2023, 2024, 2025]])
        for trace in charts.trend(national, 'abc').data:
            self.assertFalse(any(abs(a - b) > 1 for a, b in zip(trace.x, trace.x[1:])))


class StreamlitTests(unittest.TestCase):
    def test_seven_pages_and_filter_interactions(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py'), default_timeout=15).run()
        pages = ('全臺總覽', '縣市詳細分析', '縣市比較', '歷年趨勢', '長照資源與需求落差分析',
                 '資料查詢系統', '資料來源與研究方法')
        self.assertEqual(tuple(app.sidebar.radio[0].options), pages)
        for page in pages:
            with self.subTest(page=page):
                app.sidebar.radio[0].set_value(page).run()
                self.assertFalse(app.exception)
                self.assertTrue(app.title)

        app.sidebar.radio[0].set_value('縣市詳細分析').run()
        self.assertEqual(set(app.selectbox[0].options), set(COUNTIES.values()))
        for county in COUNTIES:
            app.selectbox[0].set_value(county).run()
            self.assertFalse(app.exception)
        app.selectbox(key='county_year').set_value(2018).run()
        self.assertFalse(app.exception)
        self.assertEqual([item.label for item in app.metric],
                         [LABELS[key] for key in ('total', 'elderly', 'elderly_pct', 'coverage')])
        self.assertNotIn(LABELS['abc'], app.dataframe[0].value.columns)
        app.selectbox[0].set_value('09007').run()
        app.selectbox(key='county_year').set_value(2025).run()
        self.assertEqual(next(item.value for item in app.metric if item.label == LABELS['a']), '0')

        app.sidebar.radio[0].set_value('縣市比較').run()
        app.multiselect(key='comparison_counties').set_value(['63000', '09007', '09020']).run()
        app.selectbox(key='compare_year').set_value(2024).run()
        next(box for box in app.selectbox if box.label == '比較指標').set_value('coverage').run()
        self.assertFalse(app.exception)
        result = app.dataframe[0].value
        self.assertEqual(set(result['縣市／全國']), {'臺北市', '連江縣', '金門縣'})
        self.assertEqual(set(result['長照服務涵蓋率（%）']), {58.10, 33.50, 43.25})

        app.sidebar.radio[0].set_value('歷年趨勢').run()
        app.selectbox[0].set_value('coverage').run()
        app.slider[0].set_value((2019, 2022)).run()
        years = app.dataframe[0].value['年度']
        self.assertEqual(set(years), {2019, 2020, 2021, 2022})
        self.assertFalse(app.exception)

        app.sidebar.radio[0].set_value('資料查詢系統').run()
        app.selectbox[0].set_value('ltc_facilities').run()
        app.text_input[0].set_value('衛生福利部').run()
        self.assertGreater(len(app.dataframe[0].value), 0)
        app.text_input[0].set_value('此名稱確定無匹配').run()
        self.assertTrue(app.dataframe[0].value.empty)
        self.assertFalse(app.exception)


if __name__ == '__main__':
    unittest.main()
