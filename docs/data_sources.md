# 資料來源

下載日期為 2026-12-01。採政府資料開放授權條款第 1 版，依各來源列示機關。本專案附清理後 SQLite 與圖資。原始政府檔保存在本機資料目錄，正式版的來源位址、下載紀錄、檔案大小及 SHA-256 可由驗證 JSON 取得。 [授權條款](https://data.gov.tw/license) [衛福部資料開放宣告](https://www.mohw.gov.tw/www/cp-81-155-1.html) [戶政司網站資料開放宣告](https://www.ris.gov.tw/app/portal/133) [下載紀錄](../data/processed/validation.json)

## 最新直轄市、縣市界線（TWD97 經緯度）

boundaries · 內政部國土測繪中心 · ZIP · 統計期間 原始圖檔 2020-08-20 版 · 下載 2026-12-01。

原始 22 筆，匯入 22 筆。地理範圍為 22 縣市。

欄位為縣市代碼、縣市名稱、多邊形。由 EPSG:3824 轉至 WGS84，簡化界線供展示。

[官方來源](https://data.gov.tw/dataset/7441) [下載 1](https://maps.nlsc.gov.tw/download/%E7%B8%A3%E5%B8%82%E7%95%8C%E7%B7%9A%28TWD97%E7%B6%93%E7%B7%AF%E5%BA%A6%29.zip)

## 長照服務涵蓋率年度表

coverage_annual · 衛生福利部 · PDF · 統計期間 2021–2025 各年 1–12 月 · 下載 2026-12-01。

原始 115 筆，匯入 115 筆。地理範圍為 22 縣市。

欄位為各縣市及全國推估需求、服務使用、公布涵蓋率。2021 全國公布 56.60%，原人數回算 56.6229%。跨縣市服務可使公布比率超過 100%。

[官方來源](https://1966.gov.tw/LTC/lp-6485-207-1-60.html) [下載 1](https://www.mohw.gov.tw/dl-88608-9d7a650b-ac63-43cb-a469-7d1cb37a2d77.html)

## 長照十年計畫 3.0 核定本（表 2.1、2.5）

coverage_plan · 衛生福利部 · PDF · 統計期間 2017 全國、2018–2024 各縣市 · 下載 2026-12-01。

原始 169 筆，匯入 70 筆。地理範圍為 22 縣市。

欄位為表 2.5 涵蓋率，表 2.1 全國需求與服務數。年度統計表優先。2018 表 2.1 人數口徑與表 2.5 不同，故涵蓋率對應人數留空。

[官方來源](https://1966.gov.tw/LTC/cp-6572-85008-207.html) [下載 1](https://www.mohw.gov.tw/dl-98526-31ea7422-1b07-414b-a2a4-51e38c070ee4.html)

## 長照ABC據點（國網中心封存原始檔）

facilities_archive · 衛生福利部 · CSV · 統計期間 2020-08-01 封存 · 下載 2026-12-01。

原始 9,946 筆，匯入 7,531 筆。地理範圍為 22 縣市。

欄位為機構代碼、名稱、縣市、地址、經緯度、機構種類、O_ABC、特約服務。封存日期使用國網中心資源時間。即時下載網址於取用時回傳 404。去重後 9,445 種機構與服務關聯。

[官方來源](https://scidm.nchc.org.tw/dataset/best_wish88270) [下載 1](https://scidm.nchc.org.tw/dataset/e97231a3-6479-4ee8-8e9b-56709abcb148/resource/ec2e7dff-7f11-42c6-8783-e4a9f533055b/nchcproxy/%E9%95%B7%E7%85%A7ABC%E6%93%9A%E9%BB%9E)

## 縣市三階段人口及扶養比

population · 內政部戶政司 · ODS · 統計期間 2007–2025 年各年 12 月底 · 下載 2026-12-01。

原始 487 筆，匯入 437 筆。地理範圍為 22 縣市。

欄位為區域、全年齡總人口、0–14／15–64／65+ 人口。2007–2009 按現行縣市邊界合併原臺中、臺南、高雄縣市。原桃園縣及臺北縣以現行名稱呈現。

[官方來源](https://www.ris.gov.tw/info-popudata/app/awFastDownload/toMain_panel) [下載 1](https://www.ris.gov.tw/info-popudata/app/awFastDownload/file/y0s5-00000.ods/y0s5/00000/)

## 村里戶數、單一年齡人口

population_partial · 內政部戶政司 · JSON · 統計期間 2026-08-31（未滿年度） · 下載 2026-12-01。

原始 7,781 筆，匯入 23 筆。地理範圍為 22 縣市。

欄位為村里、行政區碼、人口總數、各年齡性別人口。採與最新布建表相同的 8 月底。縣市加總後與戶政司全國月報比對。

[官方來源](https://data.gov.tw/dataset/77132) [下載 1](https://www.ris.gov.tw/rs-opendata/api/v1/datastore/ODRP014/11508) [下載 2](https://www.ris.gov.tw/rs-opendata/api/v1/datastore/ODRP014/11508?page=2) [下載 3](https://www.ris.gov.tw/rs-opendata/api/v1/datastore/ODRP014/11508?page=3) [下載 4](https://www.ris.gov.tw/rs-opendata/api/v1/datastore/ODRP014/11508?page=4)

## 各縣市長照資源布建情形

resources_2025 · 衛生福利部 · PDF · 統計期間 2025-12-31 · 下載 2026-12-01。

原始 23 筆，匯入 23 筆。地理範圍為 22 縣市。

欄位為A 社區整合型服務中心、B 長照特約服務單位、C 巷弄長照站的實際布建數。A+B+C 為官方布建加總。三類可能重疊，B 依特約單位統計。

[官方來源](https://1966.gov.tw/LTC/lp-6485-207.html) [下載 1](https://www.mohw.gov.tw/dl-89795-52476cf8-4945-4713-9053-80ea95723d9d.html)

## 各縣市長照資源布建情形

resources_2026 · 衛生福利部 · PDF · 統計期間 2026-08-31（未滿年度） · 下載 2026-12-01。

原始 23 筆，匯入 23 筆。地理範圍為 22 縣市。

欄位為A 社區整合型服務中心、B 長照特約服務單位、C 巷弄長照站的實際布建數。A+B+C 為官方布建加總。三類可能重疊，B 依特約單位統計。

[官方來源](https://1966.gov.tw/LTC/lp-7438-207.html) [下載 1](https://www.mohw.gov.tw/dl-100155-aa1e7bc3-0c2a-4b3b-bdd5-c24b57461eaf.html)

## 長照十年計畫 3.0 核定本（第二章）

resources_plan · 衛生福利部 · PDF · 統計期間 2017、2024 年底全國 · 下載 2026-12-01。

原始 2 筆，匯入 2 筆。地理範圍為 全國。

欄位為全國 A、B、C 布建數。官方段落只列兩個比較時間點，沒有逐年縣市值。

[官方來源](https://1966.gov.tw/LTC/cp-6572-85008-207.html) [下載 1](https://www.mohw.gov.tw/dl-98526-31ea7422-1b07-414b-a2a4-51e38c070ee4.html)

## 113年長期照顧十年計畫2.0－照顧服務員人數

workforce_county · 衛生福利部 · CSV · 統計期間 2024 全年 · 下載 2026-12-01。

原始 22 筆，匯入 22 筆。地理範圍為 22 縣市。

欄位為照顧服務員男、女及總登錄數。不歸人統計，排除 C 據點。原 CSV 無全國列。

[官方來源](https://data.gov.tw/dataset/173368) [下載 1](https://www.opendata.mohw.gov.tw/dataset/opendata/lc/173368/113%E5%B9%B4%E9%95%B7%E6%9C%9F%E7%85%A7%E9%A1%A7%E5%8D%81%E5%B9%B4%E8%A8%88%E7%95%AB2.0-%E7%85%A7%E9%A1%A7%E6%9C%8D%E5%8B%99%E5%93%A1%E4%BA%BA%E6%95%B8.csv)

## 歷年照顧服務員人數（全國各執業場域）

workforce_history · 衛生福利部 · PDF · 統計期間 2021–2025 各年 12 月底 · 下載 2026-12-01。

原始 5 筆，匯入 25 筆。地理範圍為 全國。

欄位為全國居家式、社區式、住宿式、C 據點及總登錄數。2024 年起納入榮民之家。2021–2023 年四類加總與原表總計不同，保留公布總計與分項。

[官方來源](https://1966.gov.tw/LTC/lp-6485-207-1-60.html) [下載 1](https://www.mohw.gov.tw/dl-94417-d3eff46f-c0ab-4976-9e76-7499c0855779.html)

## 候選來源與取用結果

- 縣市年底人口採戶政司同介面提供的 ODS，資料自 2007 年起。以 2026 年 8 月村里 API 補充同日人口快照。2015–2017 村里舊版資料集內容屬已涵蓋的年份，避免雙重計數。 [新村里資料](https://data.gov.tw/dataset/77132) [舊村里資料](https://data.gov.tw/dataset/32973)
- 長照 ABC 即時 CSV 入口於下載時回應 404，官方資料目錄亦一度回應 500。使用國網中心留存的衛福部原始 CSV，現行名冊連至官方地圖。封存日期使用國網資源的 2020-08-01 最後修改時間，不能當作 2025 或 2026 的名冊。 [官方資料目錄](https://data.gov.tw/dataset/88270) [即時 CSV 入口](https://ltcpap.mohw.gov.tw/publish/abc.csv) [國網中心原始資源](https://scidm.nchc.org.tw/dataset/best_wish88270) [官方即時地圖](https://ltcpgis.mohw.gov.tw/)
- 2026 年尚未完成全年，長照 3.0 統計專區提供 8 月布建快照。2025 涵蓋率已併入「長照服務涵蓋率年度表」檔案首頁，該檔網址不變但內容會更新。 [長照 2.0 統計表](https://1966.gov.tw/LTC/lp-6485-207.html) [長照 3.0 統計表](https://1966.gov.tw/LTC/lp-7438-207.html)

原始列以資料列計數，PDF 表頭、註解及 ODS 空白列排除。表 2.5 的原始列包括每個縣市與年度的一筆比例、表 2.1 的七筆全國年度人數及單一 2017 全國值。照服員 PDF 將年份資料拆成場域明細。名冊由 9,946 服務列清成 7,531 個機構和 9,445 筆服務關聯，輸出未使用機構負責人、電子郵件等欄位。
