PRAGMA foreign_keys = ON;
CREATE TABLE counties (
    county_code TEXT PRIMARY KEY CHECK(length(county_code)=5),
    county_name TEXT NOT NULL UNIQUE,
    is_national INTEGER NOT NULL CHECK(is_national IN (0,1))
);
CREATE TABLE data_sources (
    source_id TEXT PRIMARY KEY,
    title TEXT NOT NULL, agency TEXT NOT NULL, official_url TEXT NOT NULL,
    download_url TEXT NOT NULL, downloaded_at TEXT NOT NULL, period TEXT NOT NULL,
    format TEXT NOT NULL, raw_rows INTEGER NOT NULL, cleaned_rows INTEGER NOT NULL,
    counties INTEGER NOT NULL, fields TEXT NOT NULL, limitations TEXT NOT NULL,
    license TEXT NOT NULL, sha256 TEXT NOT NULL
);
CREATE TABLE population (
    year INTEGER NOT NULL, county_code TEXT NOT NULL REFERENCES counties,
    total INTEGER NOT NULL CHECK(total>0),
    elderly INTEGER NOT NULL CHECK(elderly BETWEEN 0 AND total),
    stat_date TEXT NOT NULL, full_year INTEGER NOT NULL CHECK(full_year IN (0,1)),
    source_id TEXT NOT NULL REFERENCES data_sources,
    PRIMARY KEY (year, county_code)
);
CREATE TABLE ltc_coverage (
    year INTEGER NOT NULL, county_code TEXT NOT NULL REFERENCES counties,
    demand INTEGER CHECK(demand>0), served INTEGER CHECK(served>=0),
    coverage REAL NOT NULL CHECK(coverage>=0),
    definition TEXT NOT NULL, stat_date TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES data_sources,
    PRIMARY KEY (year, county_code)
);
CREATE TABLE ltc_resources (
    stat_date TEXT NOT NULL, county_code TEXT NOT NULL REFERENCES counties,
    a INTEGER NOT NULL CHECK(a>=0), b INTEGER NOT NULL CHECK(b>=0), c INTEGER NOT NULL CHECK(c>=0),
    source_id TEXT NOT NULL REFERENCES data_sources,
    PRIMARY KEY (stat_date, county_code)
);
CREATE TABLE ltc_workforce (
    stat_date TEXT NOT NULL, county_code TEXT NOT NULL REFERENCES counties,
    scope TEXT NOT NULL, category TEXT NOT NULL,
    registrations INTEGER NOT NULL CHECK(registrations>=0),
    unit TEXT NOT NULL CHECK(unit='登錄數'), source_id TEXT NOT NULL REFERENCES data_sources,
    PRIMARY KEY (stat_date, county_code, scope, category)
);
CREATE TABLE ltc_facilities (
    facility_code TEXT PRIMARY KEY, facility_name TEXT NOT NULL,
    county_code TEXT NOT NULL REFERENCES counties, institution_type TEXT,
    address TEXT, longitude REAL, latitude REAL, stat_date TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES data_sources
);
CREATE TABLE facility_services (
    facility_code TEXT NOT NULL REFERENCES ltc_facilities,
    facility_type TEXT NOT NULL CHECK(facility_type IN ('A','B','C')),
    service_type TEXT NOT NULL,
    PRIMARY KEY (facility_code, facility_type, service_type)
);
CREATE INDEX population_county ON population(county_code, year);
CREATE INDEX coverage_county ON ltc_coverage(county_code, year);
CREATE INDEX resources_county ON ltc_resources(county_code, stat_date);
CREATE INDEX workforce_county ON ltc_workforce(county_code, stat_date);
CREATE INDEX facilities_county ON ltc_facilities(county_code, facility_name);
CREATE INDEX services_type ON facility_services(facility_type, facility_code);
