"""政府 ODS、PDF、CSV 及戶政 API 的資料轉換與檢查。"""
from collections import defaultdict
import csv
import json
import re
import unicodedata
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from pypdf import PdfReader

from src.geography import AREAS, AREA_CODES, COUNTIES, NATIONAL

ODS_TABLE = '{urn:oasis:names:tc:opendocument:xmlns:table:1.0}'
ODS_OFFICE = '{urn:oasis:names:tc:opendocument:xmlns:office:1.0}'
ODS_TEXT = '{urn:oasis:names:tc:opendocument:xmlns:text:1.0}'


def compact(value):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', str(value))).replace('台', '臺')


def integer(value):
    return int(str(value).replace(',', '').strip())


def roc_year(value):
    year = integer(value)
    if not 1 <= year <= 200:
        raise ValueError(f'民國年無效：{value}')
    return year + 1911


def assert_areas(codes, expected=AREAS):
    codes = list(codes)
    if len(codes) != len(expected) or set(codes) != set(expected):
        raise ValueError(f'區域主鍵或完整度異常：缺少 {set(expected) - set(codes)}，額外 {set(codes) - set(expected)}')


def ods_rows(path):
    with ZipFile(path) as archive:
        document = ET.fromstring(archive.read('content.xml'))
    for sheet in document.iter(ODS_TABLE + 'table'):
        name = sheet.get(ODS_TABLE + 'name')
        if not name.isdecimal():
            continue
        for row in sheet.iter(ODS_TABLE + 'table-row'):
            cells = []
            for cell in list(row)[:5]:
                text = ''.join(''.join(p.itertext()) for p in cell.iter(ODS_TEXT + 'p'))
                number = cell.get(ODS_OFFICE + 'value')
                repeat = min(5, int(cell.get(ODS_TABLE + 'number-columns-repeated', '1')))
                cells.extend([number if number is not None else text] * repeat)
            if len(cells) >= 5 and all(str(item).replace(',', '').isdecimal() for item in cells[1:5]):
                yield roc_year(name), compact(cells[0]), [integer(value) for value in cells[1:5]]


def population_ods(path):
    groups = defaultdict(lambda: defaultdict(list))
    raw_count = 0
    for year, label, values in ods_rows(path):
        raw_count += 1
        if label in ('臺中縣', '臺南縣', '高雄縣') and year < 2010:
            label = label.replace('縣', '市')
        code = AREA_CODES.get(label)
        if code:
            total, child, working, elderly = values
            if total != child + working + elderly:
                raise ValueError(f'{year} {label} 年齡加總異常')
            groups[year][code].append((total, elderly))
    rows = []
    for year, group in sorted(groups.items()):
        assert_areas(group)
        counts = {code: tuple(map(sum, zip(*values))) for code, values in group.items()}
        expected_double = {'66000', '67000', '64000'} if year < 2010 else set()
        if any(len(v) != (2 if k in expected_double else 1) for k, v in group.items()):
            raise ValueError(f'{year} 縣市合併或重複筆數異常')
        if tuple(map(sum, zip(*(counts[code] for code in COUNTIES)))) != counts[NATIONAL]:
            raise ValueError(f'{year} 全國人口加總不符')
        rows.extend((year, code, *values, f'{year}-12-31', 1, 'population')
                    for code, values in counts.items())
    return rows, raw_count


def population_api(paths):
    groups = defaultdict(lambda: [0, 0])
    keys = set()
    age_columns = [f'people_age_{age:03}_{sex}' for age in range(65, 100) for sex in 'mf']
    age_columns.extend(['people_age_100up_m', 'people_age_100up_f'])
    for page, path in enumerate(paths, start=1):
        dataset = json.loads(path.read_text(encoding='utf-8-sig'))
        if int(dataset['page']) != page or int(dataset['totalPage']) != len(paths):
            raise ValueError('村里人口 API 分頁不完整')
        for row in dataset['responseData']:
            if str(row['statistic_yyymm']) != '11508':
                raise ValueError('村里人口 API 統計年月不符')
            key = (row['district_code'], row['village'])
            if key in keys:
                raise ValueError('村里人口有重複鍵')
            keys.add(key)
            code = row['district_code'][:5]
            total = integer(row['people_total'])
            elderly = sum(integer(row[col]) for col in age_columns)
            if not 0 <= elderly <= total:
                raise ValueError('村里人口數值異常')
            groups[code][0] += total
            groups[code][1] += elderly
    if len(keys) != int(dataset['totalDataSize']):
        raise ValueError('村里人口 API 筆數不符')
    assert_areas(groups, COUNTIES)
    groups[NATIONAL] = list(map(sum, zip(*groups.values())))
    return [(2026, code, *values, '2026-08-31', 0, 'population_partial')
            for code, values in groups.items()], len(keys)


def pdf_layout(path, pages=None):
    reader = PdfReader(path)
    return [reader.pages[index].extract_text(extraction_mode='layout')
            for index in (range(len(reader.pages)) if pages is None else pages)]


def definition(year):
    if year <= 2018:
        return '2015–2018'
    if year <= 2021:
        return '2019–2021'
    return '2022起（長照2.0）'


def coverage(plan_path, annual_path):
    plan_rows = {}
    for page in pdf_layout(plan_path, (18, 19)):
        for line in page.splitlines():
            fields = line.split()
            if len(fields) != 8 or fields[0] not in AREA_CODES or not all(x.endswith('%') for x in fields[1:]):
                continue
            code = AREA_CODES[fields[0]]
            for year, value in enumerate(fields[1:], start=2018):
                plan_rows[year, code] = (None, None, float(value.rstrip('%')), 'coverage_plan')
    for year in range(2018, 2025):
        assert_areas(code for y, code in plan_rows if y == year)
    narrative = pdf_layout(plan_path, (14, 17, 18))
    if not re.search(r'2017\s*年\s*20\.30%', ' '.join(narrative)):
        raise ValueError('無法核對 2017 年全國涵蓋率')
    plan_rows[2017, NATIONAL] = (None, None, 20.30, 'coverage_plan')
    table21 = {}
    for page in pdf_layout(plan_path, (15, 16, 17)):
        for line in page.splitlines():
            match = re.fullmatch(r'\s*(10[789]|11[0-3])\s+(20\d{2})\s+([\d,]+)\s+([\d,]+)\s*', line)
            if match:
                roc, year, demand, served = match.groups()
                if roc_year(roc) != int(year):
                    raise ValueError('計畫表 2.1 民國年與西元年不一致')
                table21[int(year)] = integer(demand), integer(served)
    if set(table21) != set(range(2018, 2025)):
        raise ValueError('計畫表 2.1 筆數不足')
    # 2018 表 2.1 的給支付人數與總需求不是表 2.5 分子和分母。
    for year in (2019, 2020):
        k = (year, NATIONAL)
        demand, served = table21[year]
        if abs(100 * served / demand - plan_rows[k][2]) > 0.01:
            raise ValueError(f'{year} 全國計畫表 2.1 / 表 2.5 不符')
        plan_rows[k] = (demand, served, *plan_rows[k][2:])
    conflicts = []
    rounding_notes = []
    annual_count = 0
    for page in pdf_layout(annual_path):
        match = re.search(r'中華民國\s*(\d{3})\s*年\s*1\s*-\s*12\s*月', page)
        if not match:
            raise ValueError('涵蓋率年度表未辨識到全年統計期間')
        year = roc_year(match.group(1))
        codes = []
        for line in page.splitlines():
            match = re.fullmatch(r'\s*([\u4e00-\u9fff ]+?)\s+([\d,]+(?:\s+[\d,]+){3,4})\s+(\d+(?:\.\d+)?)%\s*', line)
            if not match:
                continue
            label, counts, rate = match.groups()
            code = AREA_CODES[compact(label)]
            parts = [integer(x) for x in counts.split()]
            demand, served = parts[0], parts[-1]
            rate = float(rate)
            if len(parts) != (4 if year == 2021 else 5) or sum(parts[1:-1]) != served:
                raise ValueError(f'{year} {label} 年度表服務人數分項不符')
            if abs(100 * served / demand - rate) > 0.00501:
                if (year, code, demand, served, rate) != (2021, NATIONAL, 855253, 484269, 56.60):
                    raise ValueError(f'{year} {label} 年度表率與人數不符')
                rounding_notes.append((year, code, rate, round(100 * served / demand, 4)))
            previous = plan_rows.get((year, code))
            if previous and previous[2] != rate:
                conflicts.append((year, code, previous[2], rate))
            if code == NATIONAL and year in table21 and table21[year] != (demand, served):
                raise ValueError(f'{year} 計畫與年度表全國人數不符')
            plan_rows[year, code] = (demand, served, rate, 'coverage_annual')
            codes.append(code)
        assert_areas(codes)
        annual_count += len(codes)
    rows = [(year, code, demand, served, rate, definition(year), f'{year}-12-31', source)
            for (year, code), (demand, served, rate, source) in sorted(plan_rows.items())]
    return rows, annual_count, conflicts, rounding_notes


def resources(path, date, source):
    rows = []
    for line in pdf_layout(path)[0].splitlines():
        cells = line.split()
        if not cells or cells[0] not in AREA_CODES:
            continue
        if len(cells) == 10:
            indices = (2, 5, 8)
        elif len(cells) == 4:
            indices = (1, 2, 3)
        else:
            continue
        rows.append((date, AREA_CODES[cells[0]], *(integer(cells[i]) for i in indices), source))
    assert_areas(row[1] for row in rows)
    for column in (2, 3, 4):
        if sum(row[column] for row in rows if row[1] != NATIONAL) != next(row[column] for row in rows if row[1] == NATIONAL):
            raise ValueError(f'{date} 資源布建合計不符')
    return rows


def national_resources(path):
    page = pdf_layout(path, (12,))[0]
    text = re.sub(r'\s+', ' ', page)
    early = re.search(r'2017年 (\d+)處社區整合型服務中心.*?A單位\)-(\d+)處長照特約服務單位.*?B單位\)-(\d+)處巷弄長照站', text)
    recent = re.search(r'(\d+)A-([\d,]+)B-([\d,]+)C', text)
    matches = [match.groups() for match in (early, recent) if match]
    if len(matches) != 2:
        raise ValueError('計畫資源布建段落辨識失敗')
    return [(f'{year}-12-31', NATIONAL, *map(integer, match), 'resources_plan')
            for year, match in zip((2017, 2024), matches)]


def registrations(csv_path, pdf_path):
    local = []
    with csv_path.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            count = integer(row['總計'])
            if integer(row['男']) + integer(row['女']) != count:
                raise ValueError('照服員登錄數男女加總不符')
            local.append(('2024-12-31', AREA_CODES[compact(row['區域別'])], '縣市表（不含 C）',
                          '照顧服務員', count, '登錄數', 'workforce_county'))
    assert_areas((row[1] for row in local), COUNTIES)
    history = []
    for line in pdf_layout(pdf_path)[0].splitlines():
        fields = line.split()
        if len(fields) != 6 or not re.fullmatch(r'11[0-4]', fields[0]):
            continue
        year = roc_year(fields[0])
        for category, value in zip(('居家式', '社區式', '住宿式', 'C據點', '照顧服務員'), fields[1:]):
            scope = '全國表（113年起含榮家）' if year >= 2024 else '全國表（未含榮家）'
            history.append((f'{year}-12-31', NATIONAL, scope, category, integer(value),
                            '登錄數', 'workforce_history'))
    if len(history) != 25:
        raise ValueError('照服員全國歷年表筆數異常')
    return local, history


def facilities(path, date, source):
    entities, services = {}, set()
    raw_rows = bad_coords = 0
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for raw in csv.DictReader(stream):
            raw_rows += 1
            code = raw['機構代碼'].strip()
            county = raw['縣市'].strip()
            name = raw['機構名稱'].strip()
            if not code or county not in COUNTIES or not name:
                raise ValueError(f'據點主鍵或縣市無效：第 {raw_rows} 筆')
            lng, lat = (float(raw[k]) if raw[k].strip() else None for k in ('經度', '緯度'))
            if lng is None or lat is None or not (116 <= lng <= 124 and 20 <= lat <= 27):
                lng = lat = None
                bad_coords += 1
            entity = (code, name, county, raw['機構種類'].strip() or None, raw['地址全址'].strip() or None,
                      lng, lat, date, source)
            if code in entities and entities[code] != entity:
                raise ValueError(f'同一機構代碼有不一致的機構屬性：{code}')
            entities[code] = entity
            services.add((code, raw['O_ABC'].strip(), raw['特約服務項目'].strip() or '未填報'))
    return sorted(entities.values()), sorted(services), raw_rows, bad_coords
