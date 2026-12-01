"""Playwright 瀏覽器驗收。先啟動 Streamlit，另安裝 playwright 和 Chromium。"""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


def select(page, label, option):
    widget = page.get_by_role('combobox', name=label, exact=True)
    widget.scroll_into_view_if_needed()
    widget.click()
    page.get_by_text(option, exact=True).last.click()


def navigate(page, name):
    page.get_by_test_id('stSidebar').get_by_text(name, exact=True).click()
    expect(page.get_by_role('heading', name=name, exact=True)).to_be_visible()


def run(base_url, chromium):
    with sync_playwright() as playwright:
        options = {'executable_path': chromium} if chromium else {}
        browser = playwright.chromium.launch(
            args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'], **options
        )
        page = browser.new_page(viewport={'width': 1440, 'height': 1050}, accept_downloads=True)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.set_default_timeout(10000)
        page.goto(base_url)
        expect(page.get_by_role('heading', name='臺灣各縣市長照資源與服務涵蓋率分析')).to_be_visible()
        expect(page.get_by_text('94.52%', exact=True)).to_be_visible()
        select(page, '統計年度', '2026 年（部分資料，截至 8 月）')
        expect(page.get_by_text('16,564', exact=True)).to_be_visible()
        expect(page.get_by_text('無資料', exact=True)).to_have_count(3)
        select(page, '統計年度', '2025 年')
        expect(page.get_by_text('94.52%', exact=True)).to_be_visible()
        page.get_by_role('tab', name='縣市地圖').click()
        canvas = page.locator('.maplibregl-canvas')
        expect(canvas).to_be_visible()
        canvas.scroll_into_view_if_needed()
        page.wait_for_function('''() => {
            const plot = [...document.querySelectorAll('.js-plotly-plot')].find(e => e.data?.[0]?.type === 'choroplethmap');
            return plot?.data[0].locations.length === 22 && plot?._fullLayout.map._subplot.map.loaded();
        }''')


        navigate(page, '縣市詳細分析')
        select(page, '縣市', '連江縣')
        expect(page.get_by_role('heading', name='連江縣 · 2025 年')).to_be_visible()
        expect(page.get_by_text('41.04%', exact=True)).to_be_visible()

        navigate(page, '縣市比較')
        select(page, '比較指標', '長照服務涵蓋率（%）')
        with page.expect_download() as download:
            page.get_by_role('button', name='下載 CSV（Excel）').click()
        with TemporaryDirectory() as temporary:
            exported = Path(temporary) / 'compare.csv'
            download.value.save_as(exported)
            assert exported.read_bytes().startswith(b'\xef\xbb\xbf')
            text = exported.read_text(encoding='utf-8-sig')
            assert '臺北市' in text and '連江縣' in text and '41.04' in text

        navigate(page, '歷年趨勢')
        select(page, '趨勢指標', '長照服務涵蓋率（%）')
        page.wait_for_function('''() => [...document.querySelectorAll('.js-plotly-plot')]
            .some(e => e.data?.length === 3 && e.layout?.shapes?.length === 2)''')
        navigate(page, '長照資源與需求落差分析')
        expect(page.get_by_text('Pearson 線性相關係數', exact=False)).to_be_visible()

        navigate(page, '資料查詢系統')
        select(page, '資料類型', '據點封存名冊')
        select(page, '據點類型', 'B')
        page.get_by_role('textbox', name='據點名稱關鍵字').fill('衛生福利部')
        page.get_by_role('textbox', name='據點名稱關鍵字').press('Enter')
        expect(page.get_by_text('查詢結果共 89 筆', exact=True)).to_be_visible()
        page.get_by_role('textbox', name='據點名稱關鍵字').fill('查無據點測試名稱')
        page.get_by_role('textbox', name='據點名稱關鍵字').press('Enter')
        expect(page.get_by_text('沒有符合條件的資料。')).to_be_visible()

        navigate(page, '資料來源與研究方法')
        expect(page.get_by_text('2021 年全國公布 56.60%', exact=False)).to_be_visible()
        expect(page.locator('[data-testid="stException"]')).to_have_count(0)

        for width in (1024, 768):
            tablet = browser.new_page(viewport={'width': width, 'height': 1024})
            tablet.goto(base_url)
            expect(tablet.get_by_role('heading', name='臺灣各縣市長照資源與服務涵蓋率分析')).to_be_visible()
            expect(tablet.get_by_text('94.52%', exact=True)).to_be_visible()
            assert tablet.evaluate('document.documentElement.scrollWidth <= innerWidth')
            tablet.close()

        browser.close()
        assert not errors, errors
        print('Chromium 通過七頁導覽、22 縣市地圖、年度、比較、口徑分段、搜尋、CSV 與兩個平板尺寸。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:8501')
    parser.add_argument('--chromium')
    options = parser.parse_args()
    run(options.url, options.chromium)
