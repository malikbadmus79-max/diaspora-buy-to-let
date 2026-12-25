/* Views for Power BI. Power BI imports these and nothing else: the role pbi_read_role can read this schema only.
   One cut-off date for every dashboard page: dw.report_window (30 June 2026). Three kinds of view may go past it, by design:
     trust_ and validation_ views and data_as_of   trust and validation pages only
     lagos_card                                    one labelled card on the Naira page (September-November 2026)
   Prices based on fewer than 30 sales are blank, with the reason in price_status. The screener needs 100. Counts are always shown. */

DROP VIEW IF EXISTS pbi.hpi, pbi.npc_lagos, pbi.lagos_yield;   -- earlier names, no longer for the dashboard
GO

CREATE OR ALTER VIEW pbi.dim_month AS
SELECT date_key AS month_key, full_date AS month_start, year_number, quarter_number, month_number, month_name, month_label,
       year_month
FROM dw.dim_date CROSS JOIN dw.report_window w
WHERE is_month_start = 1 AND year_number >= w.first_year AND full_date <= w.cutoff_date;
GO
CREATE OR ALTER VIEW pbi.dim_geography AS
SELECT geography_key, geography_code, geography_name, geography_level, market, region_key, region_name, country_name, is_region_level
FROM dw.dim_geography WHERE market = 'England and Wales';
GO
CREATE OR ALTER VIEW pbi.dim_property_type AS
SELECT property_type_key, property_type_code, property_type_name, home_group FROM dw.dim_property_type;
GO
CREATE OR ALTER VIEW pbi.dim_source_version AS
SELECT source_version_key, dataset, source_file, release_date, vintage, pull_date, is_provisional, is_incomplete, provisional_note
FROM dw.dim_source_version;
GO

/* Shared by the sales views: the only place where the cut-off is applied to sales. A period is kept only if it ends by the cut-off,
   so 2026 has months but no year. Sales from 2025 on are provisional, because their files are. Labels do not move with new releases;
   the rolling labels are in pbi.trust_month. New builds have no row from 2026 on, because too few are registered. */
CREATE OR ALTER VIEW agg.sale_summary_safe AS
SELECT s.period_type, s.period_key, s.geography_key, s.property_type_key, s.build_type, s.sale_count,
       IIF(s.sale_count < 30, NULL, s.median_price_gbp) AS median_price_gbp,
       IIF(s.sale_count < 30, NULL, s.mean_price_gbp) AS mean_price_gbp,
       IIF(s.sale_count < 30, 'Under 30 sales', 'Shown') AS price_status,
       IIF(v.is_provisional = 1, 'Provisional', 'Settled') AS data_status, v.is_provisional,
       CASE WHEN v.is_provisional = 1 AND s.period_key >= 20260101 THEN 'Count will rise. Very few new builds are registered yet, which can lower the median'
            WHEN v.is_provisional = 1 THEN 'May still change. New builds are registered late' ELSE '' END AS status_note
FROM agg.sale_summary s
CROSS JOIN dw.report_window w
JOIN dw.dim_source_version v ON v.dataset = 'HM Land Registry Price Paid' AND v.source_file = CONCAT('pp-', s.period_key / 10000, '.csv')
WHERE CASE s.period_type WHEN 'month' THEN EOMONTH(CONVERT(char(8), s.period_key))
                         WHEN 'year' THEN DATEFROMPARTS(s.period_key / 10000, 12, 31)
                         ELSE CONVERT(date, CONVERT(char(8), s.period_key)) END <= w.cutoff_date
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
-- Tooltip only. Price-to-earnings ratio: our own, with the published ONS ratio as a check. Years ending September, 2016 to 2025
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
FROM dw.fact_rent_pipr CROSS JOIN dw.report_window w WHERE date_key <= CONVERT(int, CONVERT(char(8), w.cutoff_date, 112));
GO
-- Validation page only
CREATE OR ALTER VIEW pbi.validation_hpi_price AS
SELECT date_key AS month_key, geography_key, property_type_key, average_price_gbp, price_index, estimate_number,
       is_provisional, source_version_key
FROM dw.fact_hpi;   -- no sales volume: the dashboard uses our own counts. Volumes are in pbi.validation_hpi_volume only
GO
-- Lagos asking prices and rents. Not for the dashboard, which shows pbi.lagos_card only
CREATE OR ALTER VIEW agg.npc_lagos AS
SELECT n.date_key AS month_key, n.geography_key, n.property_type_key, n.bedrooms, n.measure, n.value_ngn,
       CONVERT(decimal(19,2), n.value_ngn / gbp.ngn_per_unit) AS value_gbp, CONVERT(decimal(19,2), n.value_ngn / usd.ngn_per_unit) AS value_usd,
       n.listing_count, n.range_low_ngn, n.range_high_ngn, n.rebuilt_from_archive,
       IIF(n.rebuilt_from_archive = 1, 'Rebuilt by NPC from archived listings', 'Published at the time') AS month_note,
       n.is_three_month_figure, n.small_sample, n.meets_min_20, n.meets_min_100, n.npc_release_date, n.source_url, n.source_version_key
FROM dw.fact_npc_lagos n
JOIN dw.fact_fx_monthly gbp ON gbp.date_key = n.date_key AND gbp.currency_code = 'GBP'
JOIN dw.fact_fx_monthly usd ON usd.date_key = n.date_key AND usd.currency_code = 'USD';
GO
/* Not for the dashboard. Lagos indicative gross yields: 100 or more listings for price and rent in every snapshot month, flats or houses only.
   Areas that miss the rule have no row. The November-only yield leaves out the two months NPC rebuilt. */
CREATE OR ALTER VIEW agg.lagos_yield AS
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
SELECT date_key AS month_key, currency_code, ngn_per_unit, trading_days, is_part_month, source_version_key
FROM dw.fact_fx_monthly CROSS JOIN dw.report_window w
WHERE date_key BETWEEN w.first_year * 10000 AND CONVERT(int, CONVERT(char(8), w.cutoff_date, 112));
GO
-- UK inflation index, 2015 = 100, for the optional "real" view of England and Wales prices. Never join this to Lagos figures.
-- year_average is the ONS figure, blank until a year is complete. Real price in 2025 prices = price x year_average for 2025 / year_average for its own year
CREATE OR ALTER VIEW pbi.cpih_month AS
SELECT c.date_key AS month_key, d.year_number, c.cpih_index_2015_100, c.ons_year_average AS year_average, c.source_version_key
FROM dw.fact_cpih c JOIN dw.dim_date d ON d.date_key = c.date_key CROSS JOIN dw.report_window w WHERE d.full_date <= w.cutoff_date;
GO
/* ---------- Phase 5a: the screener ---------- */

-- The periods the screener uses: each full year, and the 12 months to the cut-off
CREATE OR ALTER VIEW agg.report_period AS
SELECT 'year' AS period_type, y.value * 10000 + 101 AS period_key, CONVERT(varchar(30), y.value) AS period_label, y.value AS sort_order,
       DATEFROMPARTS(y.value, 1, 1) AS first_month, DATEFROMPARTS(y.value, 12, 1) AS last_month,
       CONVERT(bit, 0) AS is_latest_12_months, y.value + 0.5 AS mid_point_year
FROM dw.report_window w CROSS APPLY GENERATE_SERIES(CONVERT(int, w.first_year), YEAR(DATEADD(day, 1, w.cutoff_date)) - 1) y
UNION ALL
SELECT 'ye_jun', CONVERT(int, CONVERT(char(8), cutoff_date, 112)), CONCAT('12 months to ', FORMAT(cutoff_date, 'MMM yyyy', 'en-US')), 9999,
       DATEADD(day, 1, EOMONTH(cutoff_date, -12)), DATEFROMPARTS(YEAR(cutoff_date), MONTH(cutoff_date), 1), CONVERT(bit, 1),
       YEAR(cutoff_date) + MONTH(cutoff_date) / 12.0 - 0.5
FROM dw.report_window;
GO
CREATE OR ALTER VIEW pbi.dim_period AS
SELECT period_key, period_label, sort_order, is_latest_12_months, first_month, EOMONTH(last_month) AS last_day, mid_point_year FROM agg.report_period;
GO
-- The default of every setting, in one row
CREATE OR ALTER VIEW agg.default_setting AS
SELECT MAX(IIF(parameter_name = 'mortgage_rate_pct', default_value, NULL)) AS mortgage_rate_pct,
       MAX(IIF(parameter_name = 'rent_uplift_pct', default_value, NULL)) AS rent_uplift_pct,
       MAX(IIF(parameter_name = 'voids_management_pct', default_value, NULL)) AS voids_management_pct,
       MAX(IIF(parameter_name = 'ltv_pct', default_value, NULL)) AS ltv_pct,
       MAX(IIF(parameter_name = 'icr_required', default_value, NULL)) AS icr_required,
       MAX(IIF(parameter_name = 'budget_gbp', default_value, NULL)) AS budget_gbp,
       MAX(IIF(parameter_name = 'net_yield_threshold_pct', default_value, NULL)) AS net_yield_threshold_pct,
       MAX(IIF(parameter_name = 'service_charge_flat_gbp', default_value, NULL)) AS service_charge_flat_gbp,
       MAX(IIF(parameter_name = 'min_sales_shown', default_value, NULL)) AS min_sales_shown,
       MAX(IIF(parameter_name = 'min_sales_unflagged', default_value, NULL)) AS min_sales_unflagged
FROM dw.parameter;
GO
CREATE OR ALTER VIEW pbi.parameter AS
SELECT parameter_name, default_value, min_value, max_value, step_value, unit, note FROM dw.parameter;
GO
CREATE OR ALTER VIEW pbi.stamp_duty_band AS
SELECT country_name, band_from_gbp, band_to_gbp, additional_home_pct, non_resident_extra_pct, tax_name, valid_from, source_url, checked_on, confirmation
FROM dw.stamp_duty_band;
GO
/* Local authority x period x property type: one row for every combination, so an area with no sales or no rent still shows a reason.
   Rent is the ONS average for all current tenancies (PIPR), added up over the 12 months. It is lower than rent on a new let, so the
   yield is conservative. Below the minimum sample, the price and everything worked out from it are blank. */
CREATE OR ALTER VIEW agg.la_period AS
SELECT g.geography_key, g.country_name, p.period_type, p.period_key, p.period_label, p.is_latest_12_months, p.mid_point_year, t.property_type_key,
       ISNULL(s.sale_count, 0) AS sale_count, x.sample_status, IIF(x.shown = 1, s.median_price_gbp, NULL) AS median_price_gbp,
       r.annual_rent_gbp, CONVERT(decimal(9,4), IIF(x.shown = 1, 100.0 * r.annual_rent_gbp / s.median_price_gbp, NULL)) AS gross_yield_pct,
       IIF(p.is_latest_12_months = 1 OR p.period_key >= 20250101, 'Provisional', 'Settled') AS data_status
FROM dw.dim_geography g
CROSS JOIN agg.report_period p
CROSS JOIN (SELECT property_type_key FROM dw.dim_property_type WHERE property_type_key IN (1, 2, 3, 4, 6)) t
CROSS JOIN agg.default_setting d
LEFT JOIN agg.sale_summary s ON s.period_type = p.period_type AND s.period_key = p.period_key AND s.geography_key = g.geography_key
     AND s.property_type_key = t.property_type_key AND s.build_type = 'A'
LEFT JOIN (SELECT q.period_key, f.geography_key, f.property_type_key, SUM(f.rent_per_month_gbp) AS annual_rent_gbp
           FROM dw.fact_rent_pipr f JOIN agg.report_period q ON f.date_key BETWEEN CONVERT(int, CONVERT(char(8), q.first_month, 112))
                AND CONVERT(int, CONVERT(char(8), q.last_month, 112))
           WHERE f.bedrooms = 'all' GROUP BY q.period_key, f.geography_key, f.property_type_key HAVING COUNT(*) = 12) r   -- 12 full months or nothing
     ON r.period_key = p.period_key AND r.geography_key = g.geography_key AND r.property_type_key = t.property_type_key
CROSS APPLY (SELECT IIF(ISNULL(s.sale_count, 0) >= d.min_sales_shown, 1, 0) AS shown,
                    CASE WHEN ISNULL(s.sale_count, 0) < d.min_sales_shown THEN 'Hidden: too few sales'
                         WHEN s.sale_count < d.min_sales_unflagged THEN 'Shown with care: small sample' ELSE 'Shown' END AS sample_status) x
WHERE g.geography_level = 'local authority';
GO
-- Average CPIH for each screener period: the ONS yearly figure, or the mean of the 12 months to the cut-off. Prices in pounds only
CREATE OR ALTER VIEW agg.period_cpih AS
SELECT p.period_key, CONVERT(decimal(9,4), IIF(p.is_latest_12_months = 1, AVG(c.cpih_index_2015_100), MAX(c.ons_year_average))) AS cpih_average
FROM agg.report_period p JOIN dw.fact_cpih c ON c.date_key BETWEEN CONVERT(int, CONVERT(char(8), p.first_month, 112)) AND CONVERT(int, CONVERT(char(8), p.last_month, 112))
GROUP BY p.period_key, p.is_latest_12_months;
GO
-- Main table for Power BI. real_price_gbp is in the prices of the latest 12 months, so real growth over any window = last / first - 1
CREATE OR ALTER VIEW pbi.la_yield AS
SELECT a.geography_key, a.period_key, a.property_type_key, a.sale_count, a.sample_status, a.median_price_gbp, a.annual_rent_gbp, a.gross_yield_pct,
       CONVERT(decimal(12,1), a.median_price_gbp * latest.cpih_average / c.cpih_average) AS real_price_gbp, a.data_status,
       IIF(a.annual_rent_gbp IS NULL, 'No ONS rent for this area', 'Conservative: average rent of all current tenancies, not new lets') AS rent_note
FROM agg.la_period a
JOIN agg.period_cpih c ON c.period_key = a.period_key
CROSS JOIN (SELECT x.cpih_average FROM agg.period_cpih x JOIN agg.report_period p ON p.period_key = x.period_key AND p.is_latest_12_months = 1) latest;
GO

/* Net rent, net yield and interest cover on an interest-only loan.
   Net rent = rent x (1 + uplift) x (1 - voids and management) - service charge (flats only; the caller passes 0 for houses).
   Net yield and interest cover both use it. Cover passes when net rent >= required cover x LTV x price x rate.
   Percentages are whole numbers: 5.5 means 5.5%. Everything is kept in ten-thousandths until the end, so the tests are exact. */
DROP FUNCTION IF EXISTS agg.interest_cover;   -- earlier name
GO
CREATE OR ALTER FUNCTION agg.net_return (@annual_rent decimal(12,2), @price decimal(12,1), @rate_pct decimal(7,4), @ltv_pct decimal(7,4),
    @uplift_pct decimal(7,4), @voids_pct decimal(7,4), @service_charge decimal(9,2), @required decimal(5,3), @net_yield_pct decimal(7,4))
RETURNS TABLE AS RETURN
SELECT CONVERT(decimal(12,2), n.net / 10000) AS net_rent_gbp, CONVERT(decimal(9,4), n.net / 100 / NULLIF(@price, 0)) AS net_yield_pct,
       CONVERT(decimal(12,2), @price * @ltv_pct * @rate_pct / 10000) AS annual_interest_gbp,
       CONVERT(decimal(9,4), n.net / NULLIF(@price * @ltv_pct * @rate_pct, 0)) AS cover_ratio,
       CONVERT(decimal(9,4), n.net / NULLIF(@required * @ltv_pct * @price, 0)) AS highest_rate_pct,
       CONVERT(bit, IIF(n.net >= @net_yield_pct * 100 * @price, 1, 0)) AS meets_yield,
       CONVERT(bit, IIF(n.net >= @required * @ltv_pct * @price * @rate_pct, 1, 0)) AS meets_cover
FROM (SELECT @annual_rent * (100 + @uplift_pct) * (100 - @voids_pct) - @service_charge * 10000 AS net) n;
GO
/* Purchase tax for a buyer who already owns another home, anywhere in the world: SDLT in England, LTT in Wales.
   @non_resident = 1 adds the 2% surcharge, which exists in England only. Below 40,000 pounds no higher rates apply. */
CREATE OR ALTER FUNCTION agg.stamp_duty (@price decimal(12,1), @country varchar(20), @non_resident bit)
RETURNS TABLE AS RETURN
SELECT CONVERT(decimal(12,2), CASE WHEN @price IS NULL THEN NULL WHEN @price < 40000 THEN 0
       ELSE SUM((LEAST(@price, ISNULL(band_to_gbp, @price)) - band_from_gbp) * (additional_home_pct + @non_resident * non_resident_extra_pct) / 100) END) AS tax_gbp
FROM dw.stamp_duty_band WHERE country_name = @country AND band_from_gbp < ISNULL(@price, 1);
GO
/* Every screen for the latest 12 months. Power BI repeats the same steps as measures, so that a reader can move the settings.
   One row is one area and one home type, so passes_all means the SAME home type passes every screen:
     enough sales and a rent figure; price within budget; net yield; interest cover; real price growth above 0 since the start year.
   Real growth is blank, and not passed, if the start year had too few sales. */
CREATE OR ALTER FUNCTION agg.screen (@rate_pct decimal(7,4), @uplift_pct decimal(7,4), @voids_pct decimal(7,4), @service_charge_flat decimal(9,2),
    @ltv_pct decimal(7,4), @required decimal(5,3), @budget decimal(12,1), @net_yield_pct decimal(7,4), @start_year int)
RETURNS TABLE AS RETURN
SELECT a.geography_key, a.property_type_key, a.sale_count, a.sample_status, a.data_status, a.median_price_gbp, a.annual_rent_gbp,
       CONVERT(decimal(9,4), a.gross_yield_pct * (100 + @uplift_pct) / 100) AS gross_yield_pct, c.service_charge_gbp,
       i.net_rent_gbp, i.net_yield_pct, i.annual_interest_gbp, i.cover_ratio, i.highest_rate_pct,
       CONVERT(decimal(9,4), 100 * (a.median_price_gbp / b.median_price_gbp - 1)) AS price_growth_pct,
       CONVERT(decimal(9,4), 100 * (g.real_multiple - 1)) AS real_growth_pct,
       CONVERT(decimal(9,4), 100 * (POWER(CONVERT(float, g.real_multiple), 1.0 / (a.mid_point_year - b.mid_point_year)) - 1)) AS real_growth_per_year_pct,
       s.has_data, s.within_budget, s.meets_yield, s.meets_cover, s.meets_growth,
       CONVERT(bit, s.has_data * s.within_budget * s.meets_yield * s.meets_cover * s.meets_growth) AS passes_all,
       nr.tax_gbp AS stamp_duty_non_resident_gbp, uk.tax_gbp AS stamp_duty_uk_resident_gbp,
       CONVERT(decimal(12,2), a.median_price_gbp * (100 - @ltv_pct) / 100) AS deposit_gbp,
       CONVERT(decimal(12,2), a.median_price_gbp * (100 - @ltv_pct) / 100 + nr.tax_gbp) AS cash_needed_non_resident_gbp,
       CONVERT(bit, IIF(a.median_price_gbp + nr.tax_gbp <= @budget, 1, 0)) AS within_budget_with_duty,
       CASE WHEN a.property_type_key = 4 AND g.real_multiple < 1 THEN 'Flat prices here fell in real terms since the start year. The service charge is one national assumption: check the real one'
            WHEN a.property_type_key = 4 THEN 'The service charge is one national assumption: check the real one'
            WHEN a.property_type_key = 6 THEN 'Mixes home types. Not used in the headline, and no service charge is taken off'
            WHEN g.real_multiple < 1 THEN 'Prices here fell in real terms since the start year' ELSE '' END AS warning
FROM agg.la_period a
JOIN agg.la_period b ON b.geography_key = a.geography_key AND b.property_type_key = a.property_type_key AND b.period_key = @start_year * 10000 + 101
JOIN agg.period_cpih ca ON ca.period_key = a.period_key
JOIN agg.period_cpih cb ON cb.period_key = b.period_key
CROSS APPLY (SELECT IIF(a.property_type_key = 4, @service_charge_flat, 0) AS service_charge_gbp) c
CROSS APPLY agg.net_return(a.annual_rent_gbp, a.median_price_gbp, @rate_pct, @ltv_pct, @uplift_pct, @voids_pct, c.service_charge_gbp, @required, @net_yield_pct) i
CROSS APPLY agg.stamp_duty(a.median_price_gbp, a.country_name, 1) nr
CROSS APPLY agg.stamp_duty(a.median_price_gbp, a.country_name, 0) uk
CROSS APPLY (SELECT (CONVERT(float, a.median_price_gbp) / b.median_price_gbp) / (CONVERT(float, ca.cpih_average) / cb.cpih_average) AS real_multiple) g
CROSS APPLY (SELECT IIF(a.gross_yield_pct IS NULL, 0, 1) AS has_data, IIF(a.median_price_gbp <= @budget, 1, 0) AS within_budget,
                    IIF(i.meets_yield = 1, 1, 0) AS meets_yield, IIF(i.meets_cover = 1, 1, 0) AS meets_cover, IIF(g.real_multiple > 1, 1, 0) AS meets_growth) s
WHERE a.is_latest_12_months = 1;
GO
-- The screener at the default settings
CREATE OR ALTER VIEW pbi.screener_default AS
SELECT s.* FROM agg.default_setting d CROSS JOIN dw.report_window w
CROSS APPLY agg.screen(d.mortgage_rate_pct, d.rent_uplift_pct, d.voids_management_pct, d.service_charge_flat_gbp, d.ltv_pct, d.icr_required, d.budget_gbp,
                       d.net_yield_threshold_pct, w.first_year) s;
GO
-- The headline at the default settings: areas where at least one single home type passes every screen. "All types" is never counted
CREATE OR ALTER VIEW pbi.headline_default AS
SELECT (SELECT COUNT(*) FROM dw.dim_geography WHERE geography_level = 'local authority') AS local_authorities,
       COUNT(DISTINCT IIF(passes_all = 1, geography_key, NULL)) AS passing,
       COUNT(DISTINCT IIF(passes_all = 1 AND within_budget_with_duty = 1, geography_key, NULL)) AS passing_budget_includes_duty,
       COUNT(DISTINCT IIF(has_data * within_budget * meets_yield * meets_cover = 1, geography_key, NULL)) AS passing_without_growth_screen,
       COUNT(DISTINCT IIF(has_data * within_budget * meets_growth * meets_cover = 1, geography_key, NULL)) AS passing_without_yield_screen
FROM pbi.screener_default WHERE property_type_key <> 6;
GO
-- Shown directly under the headline: home types that pass everything except the net yield, closest first
CREATE OR ALTER VIEW pbi.near_miss_default AS
SELECT ROW_NUMBER() OVER (ORDER BY s.net_yield_pct DESC, s.geography_key) AS miss_rank, s.geography_key, s.property_type_key, s.sale_count, s.sample_status, s.median_price_gbp,
       s.net_yield_pct, CONVERT(decimal(9,4), d.net_yield_threshold_pct - s.net_yield_pct) AS gap_to_pass_pp, s.cover_ratio, s.highest_rate_pct, s.real_growth_pct,
       s.stamp_duty_non_resident_gbp, s.cash_needed_non_resident_gbp
FROM pbi.screener_default s CROSS JOIN agg.default_setting d
WHERE s.property_type_key <> 6 AND s.has_data * s.within_budget * s.meets_cover * s.meets_growth = 1 AND s.meets_yield = 0;
GO
/* What has to give: for each setting on its own, the value at which a home type starts to pass every screen, the rest staying at the defaults.
   needed_pct is the net yield that meets both the yield and the cover screen. No row means no value of that setting is enough. */
CREATE OR ALTER VIEW agg.break_even AS
WITH h AS (
    SELECT s.geography_key, s.property_type_key, s.within_budget, s.meets_yield, s.meets_cover, CONVERT(float, s.median_price_gbp) AS price, CONVERT(float, s.annual_rent_gbp) AS rent,
           CONVERT(float, s.service_charge_gbp) AS charge, 1 + CONVERT(float, d.rent_uplift_pct) / 100 AS uplift, 1 - CONVERT(float, d.voids_management_pct) / 100 AS kept,
           CONVERT(float, IIF(d.net_yield_threshold_pct > d.icr_required * d.ltv_pct * d.mortgage_rate_pct / 100, d.net_yield_threshold_pct,
                              d.icr_required * d.ltv_pct * d.mortgage_rate_pct / 100)) / 100 AS needed, CONVERT(float, d.icr_required * d.ltv_pct) / 100 AS cover_factor
    FROM pbi.screener_default s CROSS JOIN agg.default_setting d WHERE s.property_type_key <> 6 AND s.has_data * s.meets_growth = 1)
SELECT v.parameter_name, h.geography_key, h.property_type_key, v.break_even, v.goes_up
FROM h CROSS APPLY (VALUES
    ('voids_management_pct',    IIF(within_budget = 1, 100 * (1 - (needed * price + charge) / (rent * uplift)), NULL), 0),
    ('net_yield_threshold_pct', IIF(within_budget * meets_cover = 1, 100 * (rent * uplift * kept - charge) / price, NULL), 0),
    ('rent_uplift_pct',         IIF(within_budget = 1, 100 * ((needed * price + charge) / (rent * kept) - 1), NULL), 1),
    ('mortgage_rate_pct',       IIF(within_budget * meets_yield = 1, 100 * (rent * uplift * kept - charge) / (price * cover_factor), NULL), 0),
    ('budget_gbp',              IIF(meets_yield * meets_cover = 1, price, NULL), 1),
    ('service_charge_flat_gbp', IIF(within_budget = 1 AND property_type_key = 4, rent * uplift * kept - needed * price, NULL), 0)) v (parameter_name, break_even, goes_up)
WHERE v.break_even >= 0;
GO
-- One row per setting. Values are rounded to the side that still passes. fifth_area_value: where five local authorities pass
CREATE OR ALTER VIEW pbi.break_even_default AS
WITH best AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY parameter_name, geography_key ORDER BY IIF(goes_up = 1, break_even, -break_even)) AS home_type_rank FROM agg.break_even),
ranked AS (
    SELECT parameter_name, geography_key, property_type_key, ROW_NUMBER() OVER (PARTITION BY parameter_name ORDER BY IIF(goes_up = 1, break_even, -break_even)) AS area_rank,
           CONVERT(decimal(12,2), IIF(goes_up = 1, CEILING(ROUND(break_even * 100, 6)), FLOOR(ROUND(break_even * 100, 6))) / 100) AS break_even
    FROM best WHERE home_type_rank = 1)
SELECT p.parameter_name, p.default_value, p.unit, a.break_even AS first_area_value, a.geography_key AS first_geography_key, a.property_type_key AS first_property_type_key,
       e.break_even AS fifth_area_value, IIF(a.break_even IS NULL, 'No value of this setting alone is enough', '') AS note
FROM dw.parameter p LEFT JOIN ranked a ON a.parameter_name = p.parameter_name AND a.area_rank = 1
LEFT JOIN ranked e ON e.parameter_name = p.parameter_name AND e.area_rank = 5
WHERE p.parameter_name IN ('voids_management_pct', 'net_yield_threshold_pct', 'rent_uplift_pct', 'mortgage_rate_pct', 'budget_gbp', 'service_charge_flat_gbp');
GO

/* ---------- Naira page ---------- */

/* A multiple in naira = price multiple in pounds x change in the pound's price in naira. Logs add up, so they split it exactly.
   The share is blank unless both parts are gains, because a share of a gain and a loss has no clear meaning. */
CREATE OR ALTER FUNCTION agg.naira_split (@price_then float, @price_now float, @fx_then float, @fx_now float)
RETURNS TABLE AS RETURN
SELECT @price_now / @price_then AS price_multiple, @fx_now / @fx_then AS fx_multiple, @price_now / @price_then * @fx_now / @fx_then AS naira_multiple,
       LOG(@price_now / @price_then) AS ln_price, LOG(@fx_now / @fx_then) AS ln_fx, LOG(@price_now / @price_then * @fx_now / @fx_then) AS ln_naira,
       IIF(@price_now >= @price_then AND @fx_now > @fx_then, 100 * LOG(@price_now / @price_then) / LOG(@price_now / @price_then * @fx_now / @fx_then), NULL) AS property_share_pct;
GO
/* Bought at the area's median for the year of purchase, valued at its median for the 12 months to the cut-off.
   Price only: no rent, tax, fees, mortgage or running costs. Rates are CBN official monthly medians. Never adjusted for inflation. */
CREATE OR ALTER FUNCTION agg.naira_lens (@purchase_month date)
RETURNS TABLE AS RETURN
SELECT a.geography_key, a.property_type_key, @purchase_month AS purchase_month, b.median_price_gbp AS price_then_gbp, a.median_price_gbp AS price_now_gbp,
       f0.ngn_per_unit AS fx_then, f1.ngn_per_unit AS fx_now, CONVERT(decimal(19,0), b.median_price_gbp * f0.ngn_per_unit) AS price_then_ngn,
       CONVERT(decimal(19,0), a.median_price_gbp * f1.ngn_per_unit) AS price_now_ngn,
       n.price_multiple, n.fx_multiple, n.naira_multiple, n.ln_price, n.ln_fx, n.ln_naira, n.property_share_pct,
       IIF(b.sample_status = 'Shown', a.sample_status, b.sample_status) AS sample_status
FROM agg.la_period a
JOIN agg.la_period b ON b.geography_key = a.geography_key AND b.property_type_key = a.property_type_key AND b.period_key = YEAR(@purchase_month) * 10000 + 101
CROSS JOIN dw.report_window w
JOIN dw.fact_fx_monthly f0 ON f0.currency_code = 'GBP' AND f0.date_key = YEAR(@purchase_month) * 10000 + MONTH(@purchase_month) * 100 + 1
JOIN dw.fact_fx_monthly f1 ON f1.currency_code = 'GBP' AND f1.date_key = YEAR(w.cutoff_date) * 10000 + MONTH(w.cutoff_date) * 100 + 1
CROSS APPLY agg.naira_split(b.median_price_gbp, a.median_price_gbp, f0.ngn_per_unit, f1.ngn_per_unit) n
WHERE a.is_latest_12_months = 1;
GO
-- Default: bought in June 2015, the middle of the year whose median is used. Other months: use fx_month in Power BI
CREATE OR ALTER VIEW pbi.naira_lens AS
SELECT n.* FROM dw.report_window w CROSS APPLY agg.naira_lens(DATEFROMPARTS(w.first_year, 6, 1)) n;
GO
-- Naira page: the budget at the rate of the cut-off month, and the typical (middle) area's 2015 purchase, all home types
CREATE OR ALTER VIEW pbi.naira_headline AS
SELECT f.date_key AS month_key, f.ngn_per_unit AS ngn_per_gbp, d.budget_gbp, CONVERT(decimal(19,0), d.budget_gbp * f.ngn_per_unit) AS budget_ngn,
       t.naira_multiple AS typical_naira_multiple, t.price_multiple AS typical_price_multiple, t.fx_multiple,
       CONCAT(FORMAT(t.naira_multiple, 'N1'), NCHAR(215), ', of which ', FORMAT(t.fx_multiple, 'N2'), NCHAR(215), ' is the exchange rate alone') AS headline_text,
       'Exchange-rate effect, not a real return' AS label,
       'Price only. Not adjusted for inflation in Nigeria. CBN official rate, monthly median' AS note
FROM dw.report_window w JOIN dw.fact_fx_monthly f ON f.currency_code = 'GBP' AND f.date_key = YEAR(w.cutoff_date) * 10000 + MONTH(w.cutoff_date) * 100 + 1
CROSS JOIN agg.default_setting d
LEFT JOIN (SELECT TOP 1 PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY naira_multiple) OVER () AS naira_multiple,
                   PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price_multiple) OVER () AS price_multiple, fx_multiple
            FROM pbi.naira_lens WHERE property_type_key = 6 AND naira_multiple IS NOT NULL) t ON 1 = 1;
GO
/* The only Lagos figures in the dashboard: one card. Average asking price over the three snapshot months, all homes and sizes, for the
   12 areas with at least 100 listings for sale and for rent (agg.lagos_yield). No yield, no ranking, no comparison with England and Wales. */
CREATE OR ALTER VIEW pbi.lagos_card AS
SELECT 'Asking prices, 3-month snapshot, 12 areas, not comparable' AS label, COUNT(*) AS areas, MIN(avg_ngn) AS lowest_area_ngn,
       SUM(IIF(place = (areas + 1) / 2, avg_ngn, 0) + IIF(place = (areas + 2) / 2, avg_ngn, 0)) / 2 AS middle_area_ngn,
       MAX(avg_ngn) AS highest_area_ngn, SUM(listings) AS listings_latest_month, MIN(first_key) AS first_month_key, MAX(last_key) AS last_month_key,
       'Nigeria Property Centre monthly index, CC BY 4.0. September and October were rebuilt by NPC from archived listings' AS credit
FROM (SELECT AVG(value_ngn) AS avg_ngn, MIN(date_key) AS first_key, MAX(date_key) AS last_key, SUM(IIF(rebuilt_from_archive = 0, listing_count, 0)) AS listings,
             ROW_NUMBER() OVER (ORDER BY AVG(value_ngn)) AS place, COUNT(*) OVER () AS areas
      FROM dw.fact_npc_lagos n
      WHERE measure = 'asking_price' AND bedrooms = 'all' AND property_type_key = 6 AND meets_min_100 = 1
        AND geography_key IN (SELECT y.geography_key FROM agg.lagos_yield y JOIN dw.dim_geography g ON g.geography_key = y.geography_key AND g.geography_level = 'Lagos area')
      GROUP BY geography_key) x;
GO

/* ---------- Trust and validation pages ---------- */

/* Rolling labels, counted back from the newest month of sales held, so they move with each release. With data to October 2026:
   October 2026 left out, August-September incomplete, March-July provisional, January 2025-February 2026 provisional. */
CREATE OR ALTER VIEW pbi.trust_month AS
SELECT s.period_key AS month_key, CONVERT(date, CONVERT(char(8), s.period_key)) AS month_start, s.geography_key,
       IIF(b.months_back = 0, NULL, s.sale_count) AS sale_count, IIF(b.months_back = 0, NULL, s.median_price_gbp) AS median_price_gbp,
       CASE WHEN b.months_back = 0 THEN 'Left out' WHEN b.months_back <= 2 THEN 'Incomplete' WHEN b.months_back <= 7 OR v.is_provisional = 1 THEN 'Provisional'
            ELSE 'Settled' END AS data_status,
       CONVERT(bit, IIF(EOMONTH(CONVERT(char(8), s.period_key)) <= w.cutoff_date, 1, 0)) AS is_in_dashboard
FROM agg.sale_summary s
JOIN dw.dim_geography g ON g.geography_key = s.geography_key AND g.geography_level NOT IN ('local authority', 'unknown')
JOIN dw.dim_source_version v ON v.dataset = 'HM Land Registry Price Paid' AND v.source_file = CONCAT('pp-', s.period_key / 10000, '.csv')
CROSS JOIN dw.report_window w
CROSS JOIN (SELECT MAX(period_key) AS month_key FROM agg.sale_summary WHERE period_type = 'month') newest
CROSS APPLY (SELECT (newest.month_key / 10000 - s.period_key / 10000) * 12 + newest.month_key / 100 % 100 - s.period_key / 100 % 100 AS months_back) b
WHERE s.period_type = 'month' AND s.property_type_key = 6;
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
-- One row per source: when it was released, when we downloaded it, the last full month held, and the last date any page shows
CREATE OR ALTER VIEW pbi.data_as_of AS
SELECT v.dataset, MAX(v.release_date) AS release_date, IIF(MIN(v.vintage) = MAX(v.vintage), MAX(v.vintage), CONCAT(COUNT(*), ' files')) AS vintage,
       MAX(v.pull_date) AS pull_date, MAX(d.latest_date) AS latest_data_date,
       CASE WHEN v.dataset LIKE 'NPC%' THEN MAX(d.latest_date) ELSE LEAST(MAX(d.latest_date), MAX(w.cutoff_date)) END AS latest_date_shown,
       CONVERT(bit, MAX(CONVERT(int, v.is_provisional))) AS has_provisional_data,
       CASE WHEN v.dataset LIKE 'NPC%' THEN 'One card, Naira page' WHEN v.dataset = 'UK House Price Index' THEN 'Validation only'
            WHEN v.dataset = 'ONS house price to earnings' THEN 'Tooltip only' ELSE 'Dashboard' END AS used_for
FROM dw.dim_source_version v CROSS JOIN dw.report_window w
LEFT JOIN (SELECT 'HM Land Registry Price Paid' AS dataset, CONVERT(date, CONVERT(char(8), MAX(date_key))) AS latest_date FROM dw.fact_sale
           UNION ALL SELECT 'HM Land Registry Price Paid, monthly update', CONVERT(date, CONVERT(char(8), MAX(date_key))) FROM dw.fact_sale
           UNION ALL SELECT 'ONS PIPR rents', EOMONTH(CONVERT(char(8), MAX(date_key))) FROM dw.fact_rent_pipr
           UNION ALL SELECT 'UK House Price Index', EOMONTH(CONVERT(char(8), MAX(date_key))) FROM dw.fact_hpi
           UNION ALL SELECT 'ONS house price to earnings', CONVERT(date, CONVERT(char(8), MAX(date_key))) FROM dw.fact_earnings_ratio
           UNION ALL SELECT 'CBN exchange rates', IIF(MAX(date_key) = MAX(IIF(is_part_month = 1, date_key, 0)), EOMONTH(CONVERT(char(8), MAX(date_key)), -1), EOMONTH(CONVERT(char(8), MAX(date_key)))) FROM dw.fact_fx_monthly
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
