/* Load procedures. Each batch is separated by GO. */

-- Load one yearly Price Paid file from stg.sale. Replaces that year, so it can be run again.
CREATE OR ALTER PROCEDURE etl.load_sales_year @year smallint, @source_version_key int, @file_month date
AS
BEGIN
    SET NOCOUNT, XACT_ABORT ON;
    DECLARE @staged int = (SELECT COUNT(*) FROM stg.sale), @deleted int, @inserted int;
    IF EXISTS (SELECT 1 FROM stg.sale WHERE record_status <> 'A' OR YEAR(transfer_date) <> @year)
        THROW 50010, 'Yearly file holds another year, or a status other than A', 1;
    BEGIN TRANSACTION;
    DELETE dw.fact_sale WHERE date_key BETWEEN @year * 10000 AND @year * 10000 + 9999;
    SET @deleted = @@ROWCOUNT;
    INSERT dw.fact_sale WITH (TABLOCK)
        (transaction_id, date_key, geography_key, property_type_key, tenure_newbuild_key, source_version_key, price_gbp, record_status)
    SELECT s.transaction_id, CONVERT(int, CONVERT(char(8), s.transfer_date, 112)), ISNULL(g.geography_key, -1),
           p.property_type_key, t.tenure_newbuild_key, @source_version_key, s.price_gbp, 'A'
    FROM stg.sale s
    LEFT JOIN etl.geography_code_map g ON g.source_code = s.la_code
    JOIN dw.dim_property_type p ON p.property_type_code = s.property_type
    JOIN dw.dim_tenure_newbuild t ON t.tenure_code = s.tenure AND t.is_new_build = IIF(s.new_build = 'Y', 1, 0)
    WHERE s.ppd_category = 'A';
    SET @inserted = @@ROWCOUNT;
    IF @inserted <> (SELECT COUNT(*) FROM stg.sale WHERE ppd_category = 'A')
        THROW 50011, 'Some category A rows have an unknown property type or tenure', 1;
    INSERT etl.load_log (load_type, file_month, source_version_key, rows_staged, rows_inserted, rows_updated, rows_deleted, rows_no_change)
    VALUES ('yearly', @file_month, @source_version_key, @staged, @inserted, 0, @deleted, @staged - @inserted);
    COMMIT;
END
GO

/* Recalculate counts, medians and means for the sales of one year.
   Levels: local authority (and Unknown), region or Wales, England, England and Wales.
   Unknown sales count towards England and Wales, but not towards any region or England.
   The temporary tables are columnstores and the steps are kept simple, so the work stays in batch mode. Single large
   statements fell back to row mode and took minutes for each year. */
CREATE OR ALTER PROCEDURE etl.refresh_sale_summary @year smallint
AS
BEGIN
    SET NOCOUNT, XACT_ABORT ON;
    DECLARE @y smallint, @first smallint, @last smallint, @kind tinyint, @level tinyint, @step tinyint, @all_types bit, @each_build bit, @period int, @name varchar(8),
            @england int = (SELECT geography_key FROM dw.dim_geography WHERE geography_code = 'E92000001'),
            @wales int = (SELECT geography_key FROM dw.dim_geography WHERE geography_code = 'W92000004'),
            @total int = (SELECT geography_key FROM dw.dim_geography WHERE geography_code = 'K04000001');
    SELECT @first = MIN(date_key) / 10000, @last = MAX(date_key) / 10000 FROM dw.fact_sale;

    CREATE TABLE #s (month_key int NOT NULL, geography_key int NOT NULL, region_key int NULL, property_type_key smallint NOT NULL,
                     build_type char(1) NOT NULL, price_gbp int NOT NULL, INDEX cci_s CLUSTERED COLUMNSTORE);
    CREATE TABLE #p (period_key int NOT NULL, area int NOT NULL, type_key smallint NOT NULL, build char(1) NOT NULL,
                     price_gbp int NOT NULL, n int NOT NULL, INDEX cci_p CLUSTERED COLUMNSTORE);
    CREATE TABLE #periods (y smallint NOT NULL, kind tinyint NOT NULL);   -- 1 months, 2 calendar year, 3 year ending September
    INSERT #periods VALUES (@year, 1), (@year, 2);
    INSERT #periods   -- October to December sales fall in the next year ending September; the first year is not complete
    SELECT v.y, 3 FROM (VALUES (@year), (CONVERT(smallint, @year + 1))) v(y)
    WHERE v.y BETWEEN @first + 1 AND @last
      AND (v.y = @year OR NOT EXISTS (SELECT 1 FROM etl.pending_refresh p WHERE p.sale_year = v.y));   -- its own turn is coming

    BEGIN TRANSACTION;
    DELETE s FROM agg.sale_summary s JOIN #periods p ON p.y = s.period_key / 10000
        AND s.period_type = CASE p.kind WHEN 1 THEN 'month' WHEN 2 THEN 'year' ELSE 'ye_sept' END;
    DECLARE periods CURSOR LOCAL STATIC FOR SELECT y, kind FROM #periods ORDER BY y, kind;
    OPEN periods;
    FETCH NEXT FROM periods INTO @y, @kind;
    WHILE @@FETCH_STATUS = 0
    BEGIN
        IF @kind <> 2   -- the calendar year uses the same sales as its months
        BEGIN
            TRUNCATE TABLE #s;
            INSERT #s WITH (TABLOCK)
            SELECT f.date_key / 100 * 100 + 1, f.geography_key, g.region_key, f.property_type_key, IIF(t.is_new_build = 1, 'N', 'E'), f.price_gbp
            FROM dw.fact_sale f
            JOIN dw.dim_geography g ON g.geography_key = f.geography_key
            JOIN dw.dim_tenure_newbuild t ON t.tenure_newbuild_key = f.tenure_newbuild_key
            WHERE f.date_key BETWEEN IIF(@kind = 1, @y * 10000, (@y - 1) * 10000 + 1001) AND @y * 10000 + IIF(@kind = 1, 1231, 930);
        END
        SET @period = CASE @kind WHEN 2 THEN @y * 10000 + 101 WHEN 3 THEN @y * 10000 + 930 END;   -- NULL for months
        SET @name = CASE @kind WHEN 1 THEN 'month' WHEN 2 THEN 'year' ELSE 'ye_sept' END;

        -- Local authorities: few sales share a price, so every sale is ranked
        WITH expanded AS (
            SELECT ISNULL(@period, s.month_key) AS period_key, s.geography_key, x.type_key, s.price_gbp
            FROM #s s CROSS JOIN (VALUES (0), (1)) every(is_all)
            CROSS APPLY (SELECT IIF(every.is_all = 1, CONVERT(smallint, 6), s.property_type_key)) x(type_key)
            WHERE every.is_all = 1 OR @kind <> 3),   -- all types only for years ending September
        ranked AS (
            SELECT *, ROW_NUMBER() OVER (PARTITION BY period_key, geography_key, type_key ORDER BY price_gbp) AS place,
                   COUNT(*) OVER (PARTITION BY period_key, geography_key, type_key) AS n,
                   SUM(CONVERT(bigint, price_gbp)) OVER (PARTITION BY period_key, geography_key, type_key) AS value_gbp
            FROM expanded)
        SELECT period_key, geography_key, type_key, MAX(n) AS n, MIN(price_gbp) AS low, MAX(price_gbp) AS high, MAX(value_gbp) AS value_gbp
        INTO #la
        FROM ranked WHERE place IN ((n + 1) / 2, (n + 2) / 2)   -- the middle sale, or the two middle sales
        GROUP BY period_key, geography_key, type_key
        OPTION (RECOMPILE);
        INSERT agg.sale_summary
        SELECT @name, period_key, geography_key, type_key, 'A', n, (low + CONVERT(decimal(12,1), high)) / 2, CONVERT(decimal(18,2), value_gbp) / n
        FROM #la;
        DROP TABLE #la;

        -- Larger areas together: many sales share a price, so each price is counted once and the counts are added up
        -- One small step for each level, all types or each type, and any build or each build: together they outgrow the memory
        TRUNCATE TABLE #p;
        SET @step = 0;
        WHILE @step < 12
        BEGIN
            SELECT @level = 2 + @step / 4, @all_types = @step % 2, @each_build = @step / 2 % 2;   -- level 2 region or Wales, 3 England, 4 England and Wales
            IF (@all_types = 1 OR @kind <> 3) AND (@each_build = 0 OR @kind = 2)   -- new and existing by calendar year only
                INSERT #p WITH (TABLOCK)
                SELECT x.period_key, x.area, x.type_key, x.build, s.price_gbp, COUNT(*)
                FROM #s s
                CROSS APPLY (SELECT ISNULL(@period, s.month_key),
                                    CASE @level WHEN 2 THEN s.region_key WHEN 3 THEN @england ELSE @total END,
                                    IIF(@all_types = 1, CONVERT(smallint, 6), s.property_type_key),
                                    IIF(@each_build = 1, s.build_type, 'A')) x(period_key, area, type_key, build)
                WHERE @level = 4 OR (@level = 2 AND s.region_key IS NOT NULL) OR (@level = 3 AND s.region_key <> @wales)
                GROUP BY x.period_key, x.area, x.type_key, x.build, s.price_gbp
                OPTION (RECOMPILE);
            SET @step += 1;
        END;

        WITH running AS (   -- upto = sales at or below each price
            SELECT *, SUM(n) OVER (PARTITION BY period_key, area, type_key, build ORDER BY price_gbp ROWS UNBOUNDED PRECEDING) AS upto
            FROM #p),
        totals AS (
            SELECT period_key, area, type_key, build, SUM(n) AS total, SUM(CONVERT(bigint, price_gbp) * n) AS value_gbp
            FROM #p GROUP BY period_key, area, type_key, build)
        SELECT t.period_key, t.area, t.type_key, t.build, t.total, t.value_gbp,
               MAX(IIF(r.upto - r.n < (t.total + 1) / 2 AND r.upto >= (t.total + 1) / 2, r.price_gbp, 0)) AS low,
               MAX(IIF(r.upto - r.n < (t.total + 2) / 2 AND r.upto >= (t.total + 2) / 2, r.price_gbp, 0)) AS high
        INTO #area
        FROM running r
        JOIN totals t ON t.period_key = r.period_key AND t.area = r.area AND t.type_key = r.type_key AND t.build = r.build
        GROUP BY t.period_key, t.area, t.type_key, t.build, t.total, t.value_gbp
        OPTION (RECOMPILE, HASH JOIN);
        INSERT agg.sale_summary
        SELECT @name, period_key, area, type_key, build, total, (low + CONVERT(decimal(12,1), high)) / 2, CONVERT(decimal(18,2), value_gbp) / total
        FROM #area;
        DROP TABLE #area;
        FETCH NEXT FROM periods INTO @y, @kind;
    END
    DELETE etl.pending_refresh WHERE sale_year = @year;
    COMMIT;
END
GO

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
/* Counts, medians and means for the 12 months to the report cut-off (dw.report_window), one row for each area and type.
   Each price is counted once and the counts are added up, as above.
   Then the inputs of the dashboard pages are stored again: see agg.la_period_input. */
CREATE OR ALTER PROCEDURE etl.refresh_window
AS
BEGIN
    SET NOCOUNT, XACT_ABORT ON;
    DECLARE @cutoff date = (SELECT cutoff_date FROM dw.report_window),
            @england int = (SELECT geography_key FROM dw.dim_geography WHERE geography_code = 'E92000001'),
            @wales int = (SELECT geography_key FROM dw.dim_geography WHERE geography_code = 'W92000004'),
            @total int = (SELECT geography_key FROM dw.dim_geography WHERE geography_code = 'K04000001');
    DECLARE @to int = CONVERT(char(8), @cutoff, 112), @from int = CONVERT(char(8), DATEADD(day, 1, EOMONTH(@cutoff, -12)), 112);
    CREATE TABLE #w (area int NOT NULL, type_key smallint NOT NULL, price_gbp int NOT NULL, n int NOT NULL);
    WITH base AS (
        SELECT f.geography_key, g.region_key, f.property_type_key, f.price_gbp, COUNT(*) AS n
        FROM dw.fact_sale f JOIN dw.dim_geography g ON g.geography_key = f.geography_key
        WHERE f.date_key BETWEEN @from AND @to
        GROUP BY f.geography_key, g.region_key, f.property_type_key, f.price_gbp)
    INSERT #w WITH (TABLOCK)
    SELECT a.area, t.type_key, b.price_gbp, SUM(b.n)
    FROM base b
    CROSS APPLY (VALUES (b.geography_key), (b.region_key), (IIF(b.region_key <> @wales, @england, NULL)), (@total)) a(area)
    CROSS APPLY (VALUES (b.property_type_key), (CONVERT(smallint, 6))) t(type_key)
    WHERE a.area IS NOT NULL
    GROUP BY a.area, t.type_key, b.price_gbp;

    BEGIN TRANSACTION;
    DELETE agg.sale_summary WHERE period_type = 'ye_jun';
    WITH running AS (
        SELECT *, SUM(n) OVER (PARTITION BY area, type_key ORDER BY price_gbp ROWS UNBOUNDED PRECEDING) AS upto,
               SUM(n) OVER (PARTITION BY area, type_key) AS total,
               SUM(CONVERT(bigint, price_gbp) * n) OVER (PARTITION BY area, type_key) AS value_gbp
        FROM #w)
    INSERT agg.sale_summary
    SELECT 'ye_jun', @to, area, type_key, 'A', MAX(total),
           (MAX(IIF(upto - n < (total + 1) / 2 AND upto >= (total + 1) / 2, price_gbp, 0))
            + CONVERT(decimal(12,1), MAX(IIF(upto - n < (total + 2) / 2 AND upto >= (total + 2) / 2, price_gbp, 0)))) / 2,
           CONVERT(decimal(18,2), MAX(value_gbp)) / MAX(total)
    FROM running GROUP BY area, type_key;

    DELETE agg.la_period_input;
    INSERT agg.la_period_input
    SELECT p.period_key, g.geography_key, t.property_type_key, ISNULL(s.sale_count, 0), s.median_price_gbp, r.annual_rent_gbp
    FROM dw.dim_geography g
    CROSS JOIN agg.report_period p
    CROSS JOIN (SELECT property_type_key FROM dw.dim_property_type WHERE property_type_key IN (1, 2, 3, 4, 6)) t
    LEFT JOIN agg.sale_summary s ON s.period_type = p.period_type AND s.period_key = p.period_key AND s.geography_key = g.geography_key
         AND s.property_type_key = t.property_type_key AND s.build_type = 'A'
    LEFT JOIN (SELECT q.period_key, f.geography_key, f.property_type_key, SUM(f.rent_per_month_gbp) AS annual_rent_gbp
               FROM dw.fact_rent_pipr f JOIN agg.report_period q ON f.date_key BETWEEN CONVERT(int, CONVERT(char(8), q.first_month, 112))
                    AND CONVERT(int, CONVERT(char(8), q.last_month, 112))
               WHERE f.bedrooms = 'all' GROUP BY q.period_key, f.geography_key, f.property_type_key HAVING COUNT(*) = 12) r   -- 12 full months or nothing
         ON r.period_key = p.period_key AND r.geography_key = g.geography_key AND r.property_type_key = t.property_type_key
    WHERE g.geography_level = 'local authority';
    COMMIT;
END
GO

/* Recalculate every year on the pending list, each in its own transaction: one long transaction got slower with each year.
   If a run is interrupted, the years still to do stay on the list, and running this again finishes the job. */
CREATE OR ALTER PROCEDURE etl.refresh_pending
AS
BEGIN
    SET NOCOUNT, XACT_ABORT ON;
    DECLARE @year smallint = (SELECT MIN(sale_year) FROM etl.pending_refresh);
    IF @year IS NULL RETURN;
    WHILE @year IS NOT NULL
    BEGIN
        EXEC etl.refresh_sale_summary @year;
        SET @year = (SELECT MIN(sale_year) FROM etl.pending_refresh);
    END
    EXEC etl.refresh_window;
END
GO

/* Apply one HM Land Registry monthly update file from stg.sale.
   A = added, C = changed (a full replacement row), D = deleted. Live rows are always stored as 'A', as in the yearly files.
   - A changed row that is no longer category A, or no longer dated from 2015, leaves the table.
   - A row that is already the same is not touched, so running a file twice changes nothing the second time.
   - Absence from a monthly file does not mean deletion.
   Apply files in month order. If a month was missed, rebuild from the yearly files, which hold all changes. */
CREATE OR ALTER PROCEDURE etl.merge_sales_monthly
    @file_month date, @source_file varchar(120), @sha256 char(64), @release_date date, @pull_date date,
    @refresh bit = 1   -- 0 leaves the changed years on the pending list
AS
BEGIN
    SET NOCOUNT, XACT_ABORT ON;
    DECLARE @from_date date = '2015-01-01', @version int, @staged int = (SELECT COUNT(*) FROM stg.sale),
            @dataset varchar(60) = 'HM Land Registry Price Paid, monthly update', @month_name varchar(20) = FORMAT(@file_month, 'MMMM yyyy', 'en-GB');
    IF @staged = 0
        THROW 50000, 'Staging table is empty', 1;
    IF EXISTS (SELECT 1 FROM stg.sale GROUP BY transaction_id HAVING COUNT(*) > 1)
        THROW 50001, 'Duplicate transaction_id in monthly file', 1;
    IF EXISTS (SELECT 1 FROM stg.sale WHERE record_status NOT IN ('A', 'C', 'D'))
        THROW 50002, 'Unknown record_status in monthly file', 1;
    IF @file_month < (SELECT MAX(file_month) FROM etl.load_log)
        THROW 50003, 'A later release is already loaded; applying an older file would undo changes', 1;

    BEGIN TRANSACTION;
    SELECT @version = source_version_key FROM dw.dim_source_version
    WHERE dataset = @dataset AND source_file = @source_file AND sha256 = @sha256;
    IF @version IS NULL
    BEGIN
        SELECT @version = MAX(source_version_key) + 1 FROM dw.dim_source_version WITH (TABLOCKX);
        INSERT dw.dim_source_version VALUES (@version, @dataset, @source_file, @release_date, CONCAT(@month_name, ' data'),
            @pull_date, @sha256, 1, 0, 'Holds recent sales; provisional by year of sale, as in the yearly files');
    END

    SELECT s.transaction_id, CONVERT(int, CONVERT(char(8), s.transfer_date, 112)) AS date_key, ISNULL(g.geography_key, -1) AS geography_key,
           p.property_type_key, t.tenure_newbuild_key, s.price_gbp,
           IIF(s.record_status <> 'D' AND s.ppd_category = 'A' AND s.transfer_date >= @from_date, 1, 0) AS is_live
    INTO #src
    FROM stg.sale s
    LEFT JOIN etl.geography_code_map g ON g.source_code = s.la_code
    LEFT JOIN dw.dim_property_type p ON p.property_type_code = s.property_type
    LEFT JOIN dw.dim_tenure_newbuild t ON t.tenure_code = s.tenure AND t.is_new_build = IIF(s.new_build = 'Y', 1, 0);
    CREATE UNIQUE CLUSTERED INDEX ix_src ON #src (transaction_id);

    CREATE TABLE #done (act nvarchar(10) NOT NULL, old_year smallint NULL, new_year smallint NULL);
    MERGE dw.fact_sale WITH (HOLDLOCK) AS t
    USING #src AS s ON t.transaction_id = s.transaction_id
    WHEN MATCHED AND s.is_live = 0 THEN DELETE
    WHEN MATCHED AND EXISTS (SELECT s.date_key, s.geography_key, s.property_type_key, s.tenure_newbuild_key, s.price_gbp
                             EXCEPT SELECT t.date_key, t.geography_key, t.property_type_key, t.tenure_newbuild_key, t.price_gbp)
        THEN UPDATE SET date_key = s.date_key, geography_key = s.geography_key, property_type_key = s.property_type_key,
                        tenure_newbuild_key = s.tenure_newbuild_key, price_gbp = s.price_gbp,
                        source_version_key = @version, record_status = 'A'
    WHEN NOT MATCHED BY TARGET AND s.is_live = 1 THEN
        INSERT (transaction_id, date_key, geography_key, property_type_key, tenure_newbuild_key, source_version_key, price_gbp, record_status)
        VALUES (s.transaction_id, s.date_key, s.geography_key, s.property_type_key, s.tenure_newbuild_key, @version, s.price_gbp, 'A')
    OUTPUT $action, deleted.date_key / 10000, inserted.date_key / 10000 INTO #done;

    INSERT etl.load_log (load_type, file_month, source_version_key, rows_staged, rows_inserted, rows_updated, rows_deleted, rows_no_change)
    SELECT 'monthly', @file_month, @version, @staged, COUNT(IIF(act = 'INSERT', 1, NULL)), COUNT(IIF(act = 'UPDATE', 1, NULL)),
           COUNT(IIF(act = 'DELETE', 1, NULL)), @staged - COUNT(*)
    FROM #done;

    INSERT etl.pending_refresh   -- medians are recalculated only for the years that changed
    SELECT y FROM (SELECT old_year FROM #done UNION SELECT new_year FROM #done) d(y)
    WHERE y IS NOT NULL AND y NOT IN (SELECT sale_year FROM etl.pending_refresh);
    COMMIT;
    IF @refresh = 1
        EXEC etl.refresh_pending;
END
GO
