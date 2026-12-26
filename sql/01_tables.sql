/* Star schema for the uk_lagos database. Run by src/build_warehouse.py, which rebuilds everything from the ingested files.
   No address data: no postcode, PAON, SAON, street, locality, town, district or county column exists anywhere.
   Schemas: dw = star schema, agg = pre-calculated medians, etl = load procedures and log, stg = staging, pbi = views for Power BI. */

CREATE TABLE dw.dim_date (
    date_key          int         NOT NULL CONSTRAINT pk_dim_date PRIMARY KEY,   -- yyyymmdd
    full_date         date        NOT NULL,
    year_number       smallint    NOT NULL,
    quarter_number    tinyint     NOT NULL,
    month_number      tinyint     NOT NULL,
    month_name        varchar(9)  NOT NULL,
    month_label       char(8)     NOT NULL,   -- Sep 2026
    year_month        int         NOT NULL,   -- yyyymm
    month_start_key   int         NOT NULL,   -- first day of the month, used by all monthly facts
    year_ending_sept  smallint    NOT NULL,   -- ONS affordability years run October to September
    is_month_start    bit         NOT NULL,
    is_snapshot_month bit         NOT NULL);  -- September to November 2026 (version 1)

CREATE TABLE dw.dim_geography (
    geography_key   int          NOT NULL CONSTRAINT pk_dim_geography PRIMARY KEY,   -- -1 = Unknown
    geography_code  varchar(30)  NOT NULL CONSTRAINT uq_dim_geography_code UNIQUE,   -- ONS code, or NG- and the NPC area name
    geography_name  nvarchar(60) NOT NULL,
    geography_level varchar(20)  NOT NULL,
    market          varchar(20)  NOT NULL,   -- keeps Lagos areas out of England and Wales lists
    region_key      int          NULL,       -- for local authorities: their region, or Wales
    region_code     varchar(30)  NULL,
    region_name     nvarchar(60) NULL,
    country_name    varchar(20)  NULL,
    is_region_level bit          NOT NULL);  -- the 9 English regions and Wales

-- Every authority code used from 2011 to 2025, mapped to April 2023 boundaries
CREATE TABLE etl.geography_code_map (
    source_code   varchar(9)   NOT NULL CONSTRAINT pk_geography_code_map PRIMARY KEY,
    source_name   nvarchar(60) NOT NULL,
    geography_key int          NOT NULL CONSTRAINT fk_code_map_geography REFERENCES dw.dim_geography,
    is_2023_code  bit          NOT NULL);

CREATE TABLE dw.dim_property_type (
    property_type_key  smallint    NOT NULL CONSTRAINT pk_dim_property_type PRIMARY KEY,
    property_type_code char(1)     NOT NULL CONSTRAINT uq_dim_property_type_code UNIQUE,
    property_type_name varchar(30) NOT NULL,
    home_group         varchar(10) NOT NULL);  -- House, Flat, Other or All: the approximate link to Lagos home types

INSERT dw.dim_property_type VALUES
    (1, 'D', 'Detached', 'House'), (2, 'S', 'Semi-detached', 'House'), (3, 'T', 'Terraced', 'House'),
    (4, 'F', 'Flat or maisonette', 'Flat'), (5, 'O', 'Other', 'Other'), (6, 'A', 'All types', 'All'),
    (7, 'H', 'House, any type (Lagos)', 'House');

CREATE TABLE dw.dim_tenure_newbuild (
    tenure_newbuild_key smallint    NOT NULL CONSTRAINT pk_dim_tenure_newbuild PRIMARY KEY,
    tenure_code         char(1)     NOT NULL,
    tenure_name         varchar(10) NOT NULL,
    is_new_build        bit         NOT NULL,
    build_name          varchar(10) NOT NULL,
    CONSTRAINT uq_dim_tenure_newbuild UNIQUE (tenure_code, is_new_build));

INSERT dw.dim_tenure_newbuild VALUES
    (1, 'F', 'Freehold', 0, 'Existing'), (2, 'F', 'Freehold', 1, 'New build'),
    (3, 'L', 'Leasehold', 0, 'Existing'), (4, 'L', 'Leasehold', 1, 'New build'),
    (5, 'U', 'Unknown', 0, 'Existing'), (6, 'U', 'Unknown', 1, 'New build');

CREATE TABLE dw.dim_source_version (
    source_version_key int           NOT NULL CONSTRAINT pk_dim_source_version PRIMARY KEY,
    dataset            varchar(60)   NOT NULL,
    source_file        varchar(120)  NOT NULL,
    release_date       date          NULL,      -- NULL where the source gives a month only
    vintage            varchar(120)  NOT NULL,
    pull_date          date          NOT NULL,
    sha256             char(64)      NOT NULL,
    is_provisional     bit           NOT NULL,
    is_incomplete      bit           NOT NULL,  -- Price Paid 2026: too few registrations to use for prices
    provisional_note   varchar(200)  NOT NULL,
    CONSTRAINT uq_dim_source_version UNIQUE (dataset, source_file, sha256));

-- One row per transaction: category A sales from 2015
CREATE TABLE dw.fact_sale (
    transaction_id      uniqueidentifier NOT NULL,
    date_key            int              NOT NULL,
    geography_key       int              NOT NULL,
    property_type_key   smallint         NOT NULL,
    tenure_newbuild_key smallint         NOT NULL,
    source_version_key  int              NOT NULL,   -- the file that last set this row; etl.load_log records each load of it
    price_gbp           int              NOT NULL,
    record_status       char(1)          NOT NULL CONSTRAINT ck_fact_sale_status CHECK (record_status = 'A'),
    INDEX cci_fact_sale CLUSTERED COLUMNSTORE);

CREATE TABLE dw.fact_rent_pipr (
    date_key           int           NOT NULL CONSTRAINT fk_rent_date REFERENCES dw.dim_date,
    geography_key      int           NOT NULL CONSTRAINT fk_rent_geography REFERENCES dw.dim_geography,
    property_type_key  smallint      NOT NULL CONSTRAINT fk_rent_type REFERENCES dw.dim_property_type,
    bedrooms           varchar(3)    NOT NULL,   -- all, 1, 2, 3 or 4+
    source_version_key int           NOT NULL CONSTRAINT fk_rent_version REFERENCES dw.dim_source_version,
    rent_per_month_gbp int           NOT NULL,
    rent_index         decimal(12,6) NOT NULL,
    is_provisional     bit           NOT NULL,
    CONSTRAINT pk_fact_rent_pipr PRIMARY KEY (geography_key, property_type_key, bedrooms, date_key));

CREATE TABLE dw.fact_hpi (
    date_key           int          NOT NULL CONSTRAINT fk_hpi_date REFERENCES dw.dim_date,
    geography_key      int          NOT NULL CONSTRAINT fk_hpi_geography REFERENCES dw.dim_geography,
    property_type_key  smallint     NOT NULL CONSTRAINT fk_hpi_type REFERENCES dw.dim_property_type,
    source_version_key int          NOT NULL CONSTRAINT fk_hpi_version REFERENCES dw.dim_source_version,
    average_price_gbp  int          NOT NULL,
    price_index        decimal(8,1) NOT NULL,
    sales_volume       int          NULL,
    estimate_number    smallint     NOT NULL,
    is_provisional     bit          NOT NULL,
    CONSTRAINT pk_fact_hpi PRIMARY KEY (geography_key, property_type_key, date_key));

CREATE TABLE dw.fact_earnings_ratio (
    date_key            int          NOT NULL CONSTRAINT fk_earnings_date REFERENCES dw.dim_date,   -- 30 September
    geography_key       int          NOT NULL CONSTRAINT fk_earnings_geography REFERENCES dw.dim_geography,
    source_version_key  int          NOT NULL CONSTRAINT fk_earnings_version REFERENCES dw.dim_source_version,
    median_price_gbp    int          NOT NULL,
    median_earnings_gbp int          NULL,
    price_to_earnings   decimal(8,2) NULL,
    is_provisional      bit          NOT NULL,
    CONSTRAINT pk_fact_earnings_ratio PRIMARY KEY (geography_key, date_key));

CREATE TABLE dw.fact_npc_lagos (
    date_key              int           NOT NULL CONSTRAINT fk_npc_date REFERENCES dw.dim_date,
    geography_key         int           NOT NULL CONSTRAINT fk_npc_geography REFERENCES dw.dim_geography,
    property_type_key     smallint      NOT NULL CONSTRAINT fk_npc_type REFERENCES dw.dim_property_type,
    bedrooms              varchar(3)    NOT NULL,
    measure               varchar(24)   NOT NULL,   -- asking_price or asking_rent_per_year
    source_version_key    int           NOT NULL CONSTRAINT fk_npc_version REFERENCES dw.dim_source_version,
    value_ngn             bigint        NOT NULL,
    listing_count         int           NOT NULL,
    range_low_ngn         bigint        NOT NULL,
    range_high_ngn        bigint        NOT NULL,
    npc_gross_yield_pct   decimal(6,2)  NULL,       -- NPC's own figure, used only as a check
    rebuilt_from_archive  bit           NOT NULL,   -- September and October 2026
    is_three_month_figure bit           NOT NULL,
    small_sample          bit           NOT NULL,
    meets_min_20          bit           NOT NULL,
    meets_min_100         bit           NOT NULL,
    npc_release_date      date          NOT NULL,
    source_url            varchar(300)  NOT NULL,
    date_accessed         date          NOT NULL,
    CONSTRAINT pk_fact_npc_lagos PRIMARY KEY (geography_key, property_type_key, bedrooms, measure, date_key));

CREATE TABLE dw.fact_fx_monthly (
    date_key           int           NOT NULL CONSTRAINT fk_fx_date REFERENCES dw.dim_date,
    currency_code      char(3)       NOT NULL,
    source_version_key int           NOT NULL CONSTRAINT fk_fx_version REFERENCES dw.dim_source_version,
    ngn_per_unit       decimal(12,4) NOT NULL,   -- monthly median of the CBN daily central rate
    trading_days       tinyint       NOT NULL,
    is_part_month      bit           NOT NULL,
    CONSTRAINT pk_fact_fx_monthly PRIMARY KEY (currency_code, date_key));

-- UK consumer prices including housing costs. For England and Wales prices only: never used to adjust naira amounts
CREATE TABLE dw.fact_cpih (
    date_key            int          NOT NULL CONSTRAINT pk_fact_cpih PRIMARY KEY CONSTRAINT fk_cpih_date REFERENCES dw.dim_date,
    source_version_key  int          NOT NULL CONSTRAINT fk_cpih_version REFERENCES dw.dim_source_version,
    cpih_index_2015_100 decimal(6,1) NOT NULL,
    ons_year_average    decimal(6,1) NULL);   -- as published by ONS, on each month of a complete year

-- Medians cannot be added up, so each period, area and type is calculated from the sales
CREATE TABLE agg.sale_summary (
    period_type       varchar(8)    NOT NULL,   -- month, year, ye_sept, or ye_jun (12 months to the report cut-off)
    period_key        int           NOT NULL,   -- first day of the month or year; 30 September for ye_sept; the cut-off date for ye_jun
    geography_key     int           NOT NULL CONSTRAINT fk_summary_geography REFERENCES dw.dim_geography,
    property_type_key smallint      NOT NULL CONSTRAINT fk_summary_type REFERENCES dw.dim_property_type,
    build_type        char(1)       NOT NULL,   -- A all, N new build, E existing (N and E by calendar year, region and above only)
    sale_count        int           NOT NULL,
    median_price_gbp  decimal(12,1) NOT NULL,
    mean_price_gbp    decimal(14,2) NOT NULL,
    CONSTRAINT pk_sale_summary PRIMARY KEY (period_type, period_key, geography_key, property_type_key, build_type));

-- One row per screener period, local authority and home type: the sales, median and 12-month rent behind every dashboard page.
-- Stored so that Power BI can refresh when the PC is short of memory. Filled by etl.refresh_window. No setting is applied here
CREATE TABLE agg.la_period_input (
    period_key        int           NOT NULL,
    geography_key     int           NOT NULL CONSTRAINT fk_la_input_geography REFERENCES dw.dim_geography,
    property_type_key smallint      NOT NULL CONSTRAINT fk_la_input_type REFERENCES dw.dim_property_type,
    sale_count        int           NOT NULL,
    median_price_gbp  decimal(12,1) NULL,
    annual_rent_gbp   decimal(12,2) NULL,   -- only when all 12 months have a rent
    CONSTRAINT pk_la_period_input PRIMARY KEY (period_key, geography_key, property_type_key));

-- One row: the last day any dashboard page covers. Loaded from docs/dashboard_settings.json by src/load_settings.py
CREATE TABLE dw.report_window (
    only_row    tinyint NOT NULL CONSTRAINT pk_report_window PRIMARY KEY CONSTRAINT ck_report_window CHECK (only_row = 1),
    first_year  smallint NOT NULL,
    cutoff_date date     NOT NULL CONSTRAINT ck_report_cutoff CHECK (cutoff_date = EOMONTH(cutoff_date)));

-- Settings a reader can change in Power BI, with their defaults
CREATE TABLE dw.parameter (
    parameter_name varchar(30)   NOT NULL CONSTRAINT pk_parameter PRIMARY KEY,
    default_value  decimal(14,4) NOT NULL,
    min_value      decimal(14,4) NOT NULL,
    max_value      decimal(14,4) NOT NULL,
    step_value     decimal(14,4) NOT NULL,
    unit           varchar(20)   NOT NULL,
    note           varchar(300)  NOT NULL,
    CONSTRAINT ck_parameter_range CHECK (default_value BETWEEN min_value AND max_value));

-- Purchase tax for a buyer who already owns another home. Rates apply to the part of the price inside each band
CREATE TABLE dw.stamp_duty_band (
    country_name          varchar(20)   NOT NULL,
    band_from_gbp         int           NOT NULL,
    band_to_gbp           int           NULL,       -- NULL: no upper limit
    additional_home_pct   decimal(5,2)  NOT NULL,   -- higher rates for an additional home
    non_resident_extra_pct decimal(5,2) NOT NULL,   -- England 2, Wales none
    tax_name              varchar(40)   NOT NULL,
    valid_from            date          NOT NULL,
    source_url            varchar(200)  NOT NULL,
    checked_on            date          NOT NULL,
    confirmation          varchar(200)  NOT NULL,
    CONSTRAINT pk_stamp_duty_band PRIMARY KEY (country_name, band_from_gbp));

-- Phase 4 results and the sources used only for them. Loaded from docs/ by src/load_validation.py
CREATE TABLE dw.validation_check (
    check_id        varchar(2)    NOT NULL CONSTRAINT pk_validation_check PRIMARY KEY,
    sort_order      tinyint       NOT NULL,
    title           varchar(100)  NOT NULL,
    official_source varchar(100)  NOT NULL,
    tolerance       varchar(30)   NOT NULL,
    cells           int           NOT NULL,
    cells_outside   int           NOT NULL,
    lowest_gap_pct  decimal(8,3)  NULL,
    highest_gap_pct decimal(8,3)  NULL,
    status          varchar(24)   NOT NULL CONSTRAINT ck_validation_status CHECK (status IN
                    ('Pass', 'Fail-explained', 'Fail-partly explained', 'Fail-unexplained')),
    seen_before     bit           NOT NULL,   -- 1: a similar comparison was made in an earlier phase, so not a blind test
    reason          varchar(300)  NOT NULL,
    CONSTRAINT ck_validation_pass CHECK (IIF(status = 'Pass', 0, 1) = IIF(cells_outside = 0, 0, 1)));

CREATE TABLE dw.validation_source (
    dataset      varchar(80)  NOT NULL CONSTRAINT pk_validation_source PRIMARY KEY,
    release_date date         NOT NULL,
    vintage      varchar(120) NOT NULL,
    pull_date    date         NOT NULL);

-- Staging for Price Paid files. The loader finds the authority first, so no postcode or address arrives here.
CREATE TABLE stg.sale (
    transaction_id uniqueidentifier NOT NULL,
    price_gbp      int        NOT NULL,
    transfer_date  date       NOT NULL,
    la_code        varchar(9) NOT NULL,   -- UNKNOWN if the sale cannot be placed
    property_type  char(1)    NOT NULL,
    new_build      char(1)    NOT NULL,
    tenure         char(1)    NOT NULL,
    ppd_category   char(1)    NOT NULL,
    record_status  char(1)    NOT NULL);

-- Years whose sales changed and whose medians have not been recalculated yet. Normally empty
CREATE TABLE etl.pending_refresh (sale_year smallint NOT NULL CONSTRAINT pk_pending_refresh PRIMARY KEY);

CREATE TABLE etl.load_log (
    load_id            int IDENTITY  NOT NULL CONSTRAINT pk_load_log PRIMARY KEY,
    loaded_at          datetime2(0)  NOT NULL CONSTRAINT df_load_log_at DEFAULT SYSDATETIME(),
    load_type          varchar(10)   NOT NULL,   -- yearly or monthly
    file_month         date          NOT NULL,   -- month of the HM Land Registry release
    source_version_key int           NOT NULL CONSTRAINT fk_load_log_version REFERENCES dw.dim_source_version,
    rows_staged        int           NOT NULL,
    rows_inserted      int           NOT NULL,
    rows_updated       int           NOT NULL,
    rows_deleted       int           NOT NULL,
    rows_no_change     int           NOT NULL);
