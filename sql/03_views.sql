/* Views for Power BI. Power BI imports these and nothing else: the role pbi_read_role can read this schema only.
   Prices based on fewer than 30 sales are blank, with the reason in price_status. Counts are always shown. */

CREATE OR ALTER VIEW pbi.dim_month AS
SELECT date_key AS month_key, full_date AS month_start, year_number, quarter_number, month_number, month_name, month_label,
       year_month, is_snapshot_month
FROM dw.dim_date WHERE is_month_start = 1;
GO
CREATE OR ALTER VIEW pbi.dim_geography AS
SELECT geography_key, geography_code, geography_name, geography_level, market, region_key, region_name, country_name, is_region_level
FROM dw.dim_geography;
GO
CREATE OR ALTER VIEW pbi.dim_property_type AS
SELECT property_type_key, property_type_code, property_type_name, home_group FROM dw.dim_property_type;
GO
CREATE OR ALTER VIEW pbi.dim_source_version AS
SELECT source_version_key, dataset, source_file, release_date, vintage, pull_date, is_provisional, is_incomplete, provisional_note
FROM dw.dim_source_version;
GO

/* Shared by the sales views: the only place where recent sales are labelled or left out.
   Month rules count back from the newest month of sales held, so they move forward with each Price Paid release.
   With data to October 2026 they mean:
     October 2026             left out
     August-September 2026    Incomplete
     March-July 2026          Provisional
     January 2025-Feb 2026    Provisional (the files for 2025 and 2026 are flagged provisional)
   Whole years: an unfinished year (2026) has no row. New builds have no row from 2026 on, because too few are registered;
   change that date only after checking a later release. Prices based on fewer than 30 sales are blank. */
CREATE OR ALTER VIEW agg.sale_summary_safe AS
SELECT s.period_type, s.period_key, s.geography_key, s.property_type_key, s.build_type, s.sale_count,
       IIF(s.sale_count < 30, NULL, s.median_price_gbp) AS median_price_gbp,
       IIF(s.sale_count < 30, NULL, s.mean_price_gbp) AS mean_price_gbp,
       IIF(s.sale_count < 30, 'Under 30 sales', 'Shown') AS price_status,
       x.data_status, CONVERT(bit, IIF(x.data_status = 'Settled', 0, 1)) AS is_provisional,
       CASE WHEN x.data_status = 'Incomplete' THEN 'Many sales are not registered yet. Count and median will change'
            WHEN x.data_status = 'Provisional' AND s.period_key >= 20260101 THEN 'Count will rise. Very few new builds are registered yet, which can lower the median'
            WHEN x.data_status = 'Provisional' THEN 'May still change. New builds are registered late'
            ELSE '' END AS status_note
FROM agg.sale_summary s
JOIN dw.dim_source_version v ON v.dataset = 'HM Land Registry Price Paid' AND v.source_file = CONCAT('pp-', s.period_key / 10000, '.csv')
CROSS JOIN (SELECT MAX(period_key) AS month_key FROM agg.sale_summary WHERE period_type = 'month') newest
CROSS APPLY (SELECT IIF(s.period_type = 'month', (newest.month_key / 10000 - s.period_key / 10000) * 12
                        + newest.month_key / 100 % 100 - s.period_key / 100 % 100, NULL) AS months_back) b
CROSS APPLY (SELECT CASE WHEN b.months_back <= 2 THEN 'Incomplete' WHEN b.months_back <= 7 OR v.is_provisional = 1 THEN 'Provisional'
                         ELSE 'Settled' END AS data_status) x
WHERE (s.period_type = 'month' AND b.months_back >= 1 OR s.period_type <> 'month' AND v.is_incomplete = 0)
  AND NOT (s.build_type = 'N' AND s.period_key >= 20260101);
GO
-- Local authority x month x property type (including all types, and the Unknown authority)
CREATE OR ALTER VIEW pbi.sales_la_month AS
SELECT s.period_key AS month_key, s.geography_key, s.property_type_key, s.sale_count, s.median_price_gbp, s.mean_price_gbp,
       s.price_status, s.data_status, s.is_provisional, s.status_note
FROM agg.sale_summary_safe s JOIN dw.dim_geography g ON g.geography_key = s.geography_key
WHERE s.period_type = 'month' AND g.geography_level IN ('local authority', 'unknown');
GO
-- Region (with Wales), England, and England and Wales x month x property type
-- Regions do not add up to England and Wales: sales with no known authority (key -1) count only in the national total
CREATE OR ALTER VIEW pbi.sales_region_month AS
SELECT s.period_key AS month_key, s.geography_key, s.property_type_key, s.sale_count, s.median_price_gbp, s.mean_price_gbp,
       s.price_status, s.data_status, s.is_provisional, s.status_note
FROM agg.sale_summary_safe s JOIN dw.dim_geography g ON g.geography_key = s.geography_key
WHERE s.period_type = 'month' AND g.geography_level NOT IN ('local authority', 'unknown');
GO
-- Every area x year x property type. New builds and existing homes separately for regions and above
CREATE OR ALTER VIEW pbi.sales_year AS
SELECT s.period_key AS month_key, s.period_key / 10000 AS year_number, s.geography_key, s.property_type_key,
       CASE s.build_type WHEN 'A' THEN 'All' WHEN 'N' THEN 'New build' ELSE 'Existing' END AS build_name,
       s.sale_count, s.median_price_gbp, s.mean_price_gbp, s.price_status, s.data_status, s.is_provisional, s.status_note
FROM agg.sale_summary_safe s WHERE s.period_type = 'year';
GO
-- Price-to-earnings ratio: our own, with the published ONS ratio as a check. Years ending September, 2016 to 2025
CREATE OR ALTER VIEW pbi.affordability AS
SELECT s.period_key / 10000 AS year_ending_sept, s.geography_key, s.sale_count, s.median_price_gbp, e.median_earnings_gbp,
       CONVERT(decimal(8,2), s.median_price_gbp / e.median_earnings_gbp) AS price_to_earnings,
       e.price_to_earnings AS ons_price_to_earnings, s.price_status, e.is_provisional
FROM agg.sale_summary_safe s
JOIN dw.fact_earnings_ratio e ON e.geography_key = s.geography_key AND e.date_key = s.period_key
WHERE s.period_type = 'ye_sept';
GO
CREATE OR ALTER VIEW pbi.rent_pipr AS
SELECT date_key AS month_key, geography_key, property_type_key, bedrooms, rent_per_month_gbp, rent_index, is_provisional, source_version_key
FROM dw.fact_rent_pipr;
GO
CREATE OR ALTER VIEW pbi.hpi AS
SELECT date_key AS month_key, geography_key, property_type_key, average_price_gbp, price_index, estimate_number,
       is_provisional, source_version_key
FROM dw.fact_hpi;   -- no sales volume: the dashboard uses our own counts. Volumes are in pbi.validation_hpi_volume only
GO
-- Lagos asking prices and rents. rebuilt_from_archive and month_note belong in every Lagos tooltip
CREATE OR ALTER VIEW pbi.npc_lagos AS
SELECT n.date_key AS month_key, n.geography_key, n.property_type_key, n.bedrooms, n.measure, n.value_ngn,
       CONVERT(decimal(19,2), n.value_ngn / gbp.ngn_per_unit) AS value_gbp, CONVERT(decimal(19,2), n.value_ngn / usd.ngn_per_unit) AS value_usd,
       n.listing_count, n.range_low_ngn, n.range_high_ngn, n.rebuilt_from_archive,
       IIF(n.rebuilt_from_archive = 1, 'Rebuilt by NPC from archived listings', 'Published at the time') AS month_note,
       n.is_three_month_figure, n.small_sample, n.meets_min_20, n.meets_min_100, n.npc_release_date, n.source_url, n.source_version_key
FROM dw.fact_npc_lagos n
JOIN dw.fact_fx_monthly gbp ON gbp.date_key = n.date_key AND gbp.currency_code = 'GBP'
JOIN dw.fact_fx_monthly usd ON usd.date_key = n.date_key AND usd.currency_code = 'USD';
GO
/* Lagos indicative gross yields: 100 or more listings for price and rent in every snapshot month, flats or houses only.
   Areas that miss the rule have no row. The November-only yield leaves out the two months NPC rebuilt. */
CREATE OR ALTER VIEW pbi.lagos_yield AS
SELECT geography_key, property_type_key, bedrooms,
       CONVERT(decimal(6,2), 100.0 * SUM(IIF(measure = 'asking_rent_per_year', value_ngn, 0))
                             / SUM(IIF(measure = 'asking_price', value_ngn, 0))) AS yield_avg_pct,
       CONVERT(decimal(6,2), 100.0 * SUM(IIF(measure = 'asking_rent_per_year' AND rebuilt_from_archive = 0, value_ngn, 0))
                             / SUM(IIF(measure = 'asking_price' AND rebuilt_from_archive = 0, value_ngn, 0))) AS yield_nov_only_pct,
       MIN(listing_count) AS min_listings, SUM(CONVERT(int, rebuilt_from_archive)) / 2 AS rebuilt_months
FROM dw.fact_npc_lagos n
JOIN dw.dim_date d ON d.date_key = n.date_key AND d.is_snapshot_month = 1
WHERE meets_min_100 = 1 AND property_type_key <> 6
GROUP BY geography_key, property_type_key, bedrooms
HAVING COUNT(*) = 2 * (SELECT COUNT(*) FROM dw.dim_date WHERE is_snapshot_month = 1 AND is_month_start = 1);
GO
CREATE OR ALTER VIEW pbi.fx_month AS
SELECT date_key AS month_key, currency_code, ngn_per_unit, trading_days, is_part_month, source_version_key FROM dw.fact_fx_monthly;
GO
-- UK inflation index, 2015 = 100, for the optional "real" view of England and Wales prices. Never join this to Lagos figures.
-- year_average is the ONS figure, blank until a year is complete. Real price = price x year_average for 2025 / year_average for its own year
CREATE OR ALTER VIEW pbi.cpih_month AS
SELECT c.date_key AS month_key, d.year_number, c.cpih_index_2015_100, c.ons_year_average AS year_average, c.source_version_key
FROM dw.fact_cpih c JOIN dw.dim_date d ON d.date_key = c.date_key;
GO
-- Validation page only: the 15 checks of Phase 4
CREATE OR ALTER VIEW pbi.validation_check AS
SELECT check_id, sort_order, title, official_source, tolerance, cells, cells_outside, lowest_gap_pct, highest_gap_pct, status, seen_before, reason
FROM dw.validation_check;
GO
-- Validation page only: UK HPI sales volumes beside our category A counts. UK HPI counts 2-3% more existing homes and stops revising after a year
CREATE OR ALTER VIEW pbi.validation_hpi_volume AS
SELECT h.date_key AS month_key, h.geography_key, s.sale_count AS our_sale_count, h.sales_volume AS uk_hpi_sales_volume,
       CONVERT(decimal(9,5), 100.0 * s.sale_count / h.sales_volume - 100) AS gap_pct, IIF(h.date_key < 20250101, 'S4', 'S5') AS check_id
FROM dw.fact_hpi h
JOIN agg.sale_summary s ON s.period_type = 'month' AND s.period_key = h.date_key AND s.geography_key = h.geography_key
     AND s.property_type_key = h.property_type_key AND s.build_type = 'A'
WHERE h.property_type_key = 6 AND h.sales_volume IS NOT NULL;
GO
-- One row per source: when it was released, when we downloaded it, and the last date it covers
CREATE OR ALTER VIEW pbi.data_as_of AS
SELECT v.dataset, MAX(v.release_date) AS release_date, IIF(MIN(v.vintage) = MAX(v.vintage), MAX(v.vintage), CONCAT(COUNT(*), ' files')) AS vintage,
       MAX(v.pull_date) AS pull_date, MAX(d.latest_date) AS latest_data_date,
       CASE WHEN v.dataset LIKE 'HM Land Registry Price Paid%' THEN EOMONTH(MAX(d.latest_date), -1) ELSE MAX(d.latest_date) END AS latest_date_shown,
       CONVERT(bit, MAX(CONVERT(int, v.is_provisional))) AS has_provisional_data, 'Dashboard' AS used_for
FROM dw.dim_source_version v
LEFT JOIN (SELECT 'HM Land Registry Price Paid' AS dataset, CONVERT(date, CONVERT(char(8), MAX(date_key))) AS latest_date FROM dw.fact_sale
           UNION ALL SELECT 'HM Land Registry Price Paid, monthly update', CONVERT(date, CONVERT(char(8), MAX(date_key))) FROM dw.fact_sale
           UNION ALL SELECT 'ONS PIPR rents', EOMONTH(CONVERT(char(8), MAX(date_key))) FROM dw.fact_rent_pipr
           UNION ALL SELECT 'UK House Price Index', EOMONTH(CONVERT(char(8), MAX(date_key))) FROM dw.fact_hpi
           UNION ALL SELECT 'ONS house price to earnings', CONVERT(date, CONVERT(char(8), MAX(date_key))) FROM dw.fact_earnings_ratio
           UNION ALL SELECT 'NPC monthly index, Lagos', EOMONTH(CONVERT(char(8), MAX(date_key))) FROM dw.fact_npc_lagos
           UNION ALL SELECT 'ONS CPIH index (L522)', EOMONTH(CONVERT(char(8), MAX(date_key))) FROM dw.fact_cpih) d ON d.dataset = v.dataset
GROUP BY v.dataset
UNION ALL
SELECT dataset, release_date, vintage, pull_date, NULL, NULL, CONVERT(bit, 0), 'Validation only' FROM dw.validation_source;
GO
-- All rights are given to the role pbi_read_role, never to a person: the pbi views and nothing else.
-- Any login can be given them, for example a Windows one:
--   CREATE LOGIN [PC\name] FROM WINDOWS; CREATE USER [PC\name] FOR LOGIN [PC\name]; ALTER ROLE pbi_read_role ADD MEMBER [PC\name];
IF DATABASE_PRINCIPAL_ID('pbi_views_only') IS NOT NULL ALTER ROLE pbi_views_only WITH NAME = pbi_read_role;   -- earlier name
GO
IF DATABASE_PRINCIPAL_ID('pbi_read_role') IS NULL CREATE ROLE pbi_read_role;
GO
GRANT SELECT ON SCHEMA::pbi TO pbi_read_role;
DENY SELECT, INSERT, UPDATE, DELETE, EXECUTE ON SCHEMA::dw TO pbi_read_role;
DENY SELECT, INSERT, UPDATE, DELETE, EXECUTE ON SCHEMA::agg TO pbi_read_role;
DENY SELECT, INSERT, UPDATE, DELETE, EXECUTE ON SCHEMA::etl TO pbi_read_role;
DENY SELECT, INSERT, UPDATE, DELETE, EXECUTE ON SCHEMA::stg TO pbi_read_role;
GO
