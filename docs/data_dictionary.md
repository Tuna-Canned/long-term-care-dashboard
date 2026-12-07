# 資料字典

資料庫使用 SQLite。點位與地圖皆採經緯度，縣市代碼以 TEXT 保留前導零。年度為西元，統計日期為 ISO 8601。每張事實表參照 `counties` 和 `data_sources`，缺失數值為 SQL NULL。

| 資料表 | 主鍵 | 欄位 |
|---|---|---|
| `counties` | `county_code` | 現行縣市代碼與 `county_name`。系統以 `00000` 及 `is_national=1` 識別全國列。 |
| `population` | `year, county_code` | `total` 總人口、`elderly` 滿 65 歲人口、`stat_date` 統計日和 `full_year` 年底旗標。 |
| `ltc_coverage` | `year, county_code` | `demand` 官方推估需求、`served` 依口徑的官方服務使用、`coverage` 公布百分值、`definition` 口徑標籤及 `stat_date` 截止日。 |
| `ltc_resources` | `stat_date, county_code` | `a, b, c` 各類官方布建實際數，單位為處。 |
| `ltc_workforce` | `stat_date, county_code, scope, category` | `scope` 口徑、`category` 人力或執業場域類別、`registrations` 登錄數、`unit` 固定為登錄數。 |
| `ltc_facilities` | `facility_code` | 機構代碼、`facility_name` 營運名稱、`county_code` 機構所在地、`institution_type` 官方原始機構種類代碼、`address` 地址、`longitude`、`latitude`、`stat_date` 名冊封存日期。 |
| `facility_services` | `facility_code, facility_type, service_type` | 機構對應 A／B／C 與特約服務項目。查詢以機構為列，同一機構可對應多個類型或服務。 |
| `data_sources` | `source_id` | 資料集、機關、官方頁面、實際下載網址、下載日、統計期間、檔案格式、原始／清理後筆數、縣市數、定義、限制、授權和 SHA-256。多分頁逐行列出下載網址與雜湊。 |

欄位限制檢查非負數、正數分母、人口有效範圍及有效參照。縣市代碼與年度、統計日、機構名和服務類型有查詢索引。應用程式按固定清單決定可查詢表與排序欄位，以唯讀模式開啟資料庫，並使用 SQL 參數傳入縣市、年度、搜尋名稱與據點類型。

派生指標放在 `src/indicators.py`。App、CSV、研究文件和圖表沿用共同來源列及運算定義。網頁四捨五入顯示，CSV 保留計算值並以空白表示缺值。
