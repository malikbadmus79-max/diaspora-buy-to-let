"""Build the uk_lagos star schema from the ingested files. Safe to rerun: it rebuilds its own schemas from scratch.

Usage: python src/build_warehouse.py
Order: yearly Price Paid files, then every monthly update in docs/monthly_updates.csv, then the medians.
Nothing is dropped until the logged monthly files are checked. A missing one is skipped if the yearly files already include it.
Touches only the schemas dw, agg, etl, stg and pbi in the database uk_lagos. Stops if max server memory is not 1024 MB.
"""
import csv
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from ingest_common import INTERIM, VINTAGE
from load_settings import load as load_settings
from load_validation import load as load_validation
from monthly_updates import LOG, apply_all, checked_updates
from warehouse import Clock, bulk, connect, duck, one, pq, run, run_file

PPD = "HM Land Registry Price Paid"
YEARS = range(2015, 2027)
RELEASED = {"UK House Price Index": "2026-12-16", "ONS PIPR rents": "2026-12-16",
            "ONS house price to earnings": "2026-03-26", "ONS CPIH index (L522)": "2026-12-16",
            "NPC monthly index, Lagos": "2026-12-11", "CBN exchange rates": "2026-12-24"}
DATE_KEY = "CAST(strftime({}, '%Y%m%d') AS INTEGER)"


def ppd_release() -> tuple[str, str]:
    """Month covered by the yearly files, and their date, from the vintage log ("October 2026 data, files of 2026-11-27")."""
    with VINTAGE.open(encoding="utf-8", newline="") as f:
        releases = {r["release"] for r in csv.DictReader(f) if r["dataset"] == PPD}
    if len(releases) != 1:
        raise SystemExit(f"the yearly Price Paid files come from different releases: {releases}")
    month, released = re.fullmatch(r"(\w+ \d{4}) data, files of (\S+)", releases.pop()).groups()
    return datetime.strptime(month, "%B %Y").strftime("%Y-%m-%d"), released


def reset(c) -> None:
    """Drop and recreate this project's own objects."""
    for kind, word in (("V", "VIEW"), ("IF", "FUNCTION"), ("P", "PROCEDURE"), ("U", "TABLE")):
        if kind == "U":  # foreign keys first
            for schema, table, key in c.execute(
                    "SELECT SCHEMA_NAME(schema_id), OBJECT_NAME(parent_object_id), name FROM sys.foreign_keys "
                    "WHERE SCHEMA_NAME(schema_id) IN ('dw','agg','etl','stg')").fetchall():
                run(c, f"ALTER TABLE {schema}.{table} DROP CONSTRAINT {key}")
        for schema, name in c.execute("SELECT SCHEMA_NAME(schema_id), name FROM sys.objects WHERE type = ? AND "
                                      "SCHEMA_NAME(schema_id) IN ('dw','agg','etl','stg','pbi')", kind).fetchall():
            run(c, f"DROP {word} {schema}.{name}")
    for schema in ("dw", "agg", "etl", "stg", "pbi"):
        run(c, f"IF SCHEMA_ID('{schema}') IS NULL EXEC('CREATE SCHEMA {schema}')")


def dimensions(c, con) -> None:
    run(c, """INSERT dw.dim_date
        SELECT CONVERT(int, CONVERT(char(8), d, 112)), d, YEAR(d), DATEPART(quarter, d), MONTH(d), DATENAME(month, d),
               FORMAT(d, 'MMM yyyy', 'en-US'), YEAR(d) * 100 + MONTH(d), YEAR(d) * 10000 + MONTH(d) * 100 + 1,
               YEAR(d) + IIF(MONTH(d) >= 10, 1, 0), IIF(DAY(d) = 1, 1, 0), IIF(d BETWEEN '2026-09-01' AND '2026-11-30', 1, 0)
        FROM (SELECT DATEADD(day, value, CONVERT(date, '2001-01-01')) d FROM GENERATE_SERIES(0, 10956)) x""")
    geo, npc = pq("geography_codes.parquet"), f"read_csv({pq('npc_lagos.csv')}, header=true)"
    # Keys follow a fixed order of level and code, so they are the same after every rebuild
    con.execute(f"""CREATE OR REPLACE TABLE geography AS
        WITH g(code, name, level, market, region_code, region_name, country, is_region, ord) AS (
            SELECT 'K04000001', 'England and Wales', 'England and Wales', 'England and Wales', NULL, NULL, NULL, 0, 1
            UNION ALL SELECT 'E92000001', 'England', 'country', 'England and Wales', NULL, NULL, 'England', 0, 2
            UNION ALL SELECT 'W92000004', 'Wales', 'country', 'England and Wales', 'W92000004', 'Wales', 'Wales', 1, 3
            UNION ALL SELECT DISTINCT region_code, region_name, 'region', 'England and Wales', region_code, region_name,
                'England', 1, 4 FROM {geo} WHERE region_code LIKE 'E%'
            UNION ALL SELECT DISTINCT la_code, la_name, 'local authority', 'England and Wales', region_code, region_name,
                CASE WHEN la_code LIKE 'W%' THEN 'Wales' ELSE 'England' END, 0, 5 FROM {geo}
            UNION ALL SELECT DISTINCT 'NG-' || area_slug, area, CASE WHEN area_slug = 'lagos' THEN 'Lagos state'
                ELSE 'Lagos area' END, 'Lagos', NULL, NULL, 'Nigeria', 0, CASE WHEN area_slug = 'lagos' THEN 6 ELSE 7 END FROM {npc}),
        k AS (SELECT *, CAST(row_number() OVER (ORDER BY ord, code) AS INTEGER) AS key FROM g)
        SELECT -1 AS key, 'UNKNOWN' AS code, 'Unknown' AS name, 'unknown' AS level, 'England and Wales' AS market,
            NULL AS region_key, NULL AS region_code, NULL AS region_name, NULL AS country, 0 AS is_region
        UNION ALL SELECT k.key, k.code, k.name, k.level, k.market, r.key, k.region_code, k.region_name, k.country, k.is_region
        FROM k LEFT JOIN k r ON r.code = k.region_code AND r.is_region = 1""")
    bulk(c, con, "SELECT * FROM geography", "dw.dim_geography")
    bulk(c, con, f"SELECT source_code, source_name, key, CAST(is_2023_code AS INT) FROM {geo} JOIN geography ON code = la_code",
         "etl.geography_code_map")
    with VINTAGE.open(encoding="utf-8", newline="") as f:
        for key, r in enumerate(csv.DictReader(f), 1):
            run(c, "INSERT dw.dim_source_version VALUES (?,?,?,?,?,?,?,?,?,?)", key, r["dataset"], r["source_file"],
                ppd_release()[1] if r["dataset"] == PPD else RELEASED.get(r["dataset"]), r["release"], r["pull_date"], r["sha256"],
                not r["provisional"].lower().startswith("no"), "incomplete" in r["provisional"], r["provisional"])


def small_facts(c, con) -> None:
    def version(dataset: str) -> int:
        return one(c, "SELECT source_version_key FROM dw.dim_source_version WHERE dataset = ?", dataset)

    con.execute("CREATE OR REPLACE TABLE ptype AS SELECT * FROM (VALUES ('D',1),('S',2),('T',3),('F',4),('all',6),"
                "('flat',4),('house',7)) t(code, key)")
    con.execute(f"CREATE OR REPLACE TABLE codes AS SELECT source_code AS code, g.key FROM {pq('geography_codes.parquet')} "
                "JOIN geography g ON g.code = la_code UNION SELECT code, key FROM geography")
    bulk(c, con, f"""SELECT {DATE_KEY.format('month')}, g.key, p.key, CASE WHEN dimension = 'bedrooms' THEN category ELSE 'all' END,
        {version('ONS PIPR rents')}, rent_per_month_gbp, round(rent_index, 6), CAST(is_provisional AS INT)
        FROM {pq('pipr_rents.parquet')} JOIN codes g ON g.code = area_code
        JOIN ptype p ON p.code = CASE WHEN dimension = 'property_type' THEN category ELSE 'all' END""", "dw.fact_rent_pipr")
    bulk(c, con, f"""SELECT {DATE_KEY.format('month')}, g.key, p.key, {version('UK House Price Index')}, average_price_gbp,
        price_index, sales_volume, estimate_number, CAST(is_provisional AS INT)
        FROM {pq('uk_hpi.parquet')} JOIN codes g ON g.code = area_code JOIN ptype p ON p.code = property_type""", "dw.fact_hpi")
    bulk(c, con, f"""SELECT CAST(year AS INT) * 10000 + 930, g.key, {version('ONS house price to earnings')}, CAST(median_price_gbp AS INT),
        CAST(round(median_earnings_gbp) AS INT), price_to_earnings, CAST(is_provisional AS INT)
        FROM {pq('house_price_earnings.parquet')} JOIN codes g ON g.code = area_code""", "dw.fact_earnings_ratio")
    bulk(c, con, f"""SELECT {DATE_KEY.format("CAST(month || '-01' AS DATE)")}, g.key, p.key, bedrooms, measure,
        {version('NPC monthly index, Lagos')}, value_ngn, listing_count, range_low_ngn, range_high_ngn, npc_gross_yield_pct,
        CAST(rebuilt_from_archive AS INT), CAST(is_three_month_figure AS INT), CAST(small_sample AS INT), CAST(meets_min_20 AS INT),
        CAST(meets_min_100 AS INT), npc_release_date, source_url, date_accessed
        FROM read_csv({pq('npc_lagos.csv')}, header=true, types={{'month': 'VARCHAR', 'bedrooms': 'VARCHAR'}})
        JOIN codes g ON g.code = 'NG-' || area_slug JOIN ptype p ON p.code = home_type""", "dw.fact_npc_lagos")
    bulk(c, con, f"""SELECT {DATE_KEY.format('month')}, currency, {version('CBN exchange rates')}, round(ngn_per_unit, 4), days,
        CAST(is_part_month AS INT) FROM {pq('fx_monthly.parquet')}""", "dw.fact_fx_monthly")
    bulk(c, con, f"""SELECT {DATE_KEY.format('m.period_start')}, {version('ONS CPIH index (L522)')}, m.cpih_index_2015_100, y.cpih_index_2015_100
        FROM {pq('cpih.parquet')} m LEFT JOIN {pq('cpih.parquet')} y ON y.frequency = 'annual' AND year(y.period_start) = year(m.period_start)
        WHERE m.frequency = 'monthly' AND m.period_start >= '2015-01-01'""", "dw.fact_cpih")


def load_year(c, con, year: int) -> None:
    """Load, or load again, one yearly Price Paid file."""
    run(c, "TRUNCATE TABLE stg.sale")
    bulk(c, con, f"""SELECT transaction_id, price, transfer_date, la_code, property_type,
        CASE WHEN is_new_build THEN 'Y' ELSE 'N' END, tenure, ppd_category, record_status
        FROM {pq('price_paid.parquet')} WHERE file_year = {year}""", "stg.sale")
    version = one(c, "SELECT source_version_key FROM dw.dim_source_version WHERE dataset = ? AND source_file = ?",
                  PPD, f"pp-{year}.csv")
    run(c, "EXEC etl.load_sales_year ?, ?, ?", year, version, ppd_release()[0])
    run(c, "TRUNCATE TABLE stg.sale")


def main(update_log: Path = LOG) -> int:
    clock = Clock()
    with connect("master") as c:
        if one(c, "SELECT CAST(value_in_use AS int) FROM sys.configurations WHERE name = 'max server memory (MB)'") != 1024:
            print("max server memory is not 1024 MB; stopping")
            return 1
        run(c, "IF DB_ID('uk_lagos') IS NULL CREATE DATABASE uk_lagos")
        run(c, "ALTER DATABASE uk_lagos SET RECOVERY SIMPLE")
    con = duck()
    with connect() as c:
        updates = checked_updates(c, ppd_release()[0], update_log)  # stops here if a file is changed, or missing and needed
        t = time.perf_counter()
        reset(c)
        run_file(c, "01_tables.sql")
        run_file(c, "02_procedures.sql")
        load_settings(c)
        dimensions(c, con)
        small_facts(c, con)
        # Bulk loading skips foreign keys, so check every row now; SQL Server then trusts them
        for (name,) in c.execute("SELECT DISTINCT CONCAT(OBJECT_SCHEMA_NAME(parent_object_id), '.', OBJECT_NAME(parent_object_id)) "
                                 "FROM sys.foreign_keys").fetchall():
            run(c, f"ALTER TABLE {name} WITH CHECK CHECK CONSTRAINT ALL")
        clock.step("dimensions and small facts", t)
        t = time.perf_counter()
        for year in YEARS:
            load_year(c, con, year)
            print(" ", year, flush=True)
        clock.step("fact_sale, 12 yearly files", t)
        t = time.perf_counter()
        run(c, "ALTER INDEX cci_fact_sale ON dw.fact_sale REORGANIZE WITH (COMPRESS_ALL_ROW_GROUPS = ON)")
        run(c, "ALTER TABLE dw.fact_sale ADD CONSTRAINT pk_fact_sale PRIMARY KEY NONCLUSTERED (transaction_id)")
        for column, table in (("date_key", "date"), ("geography_key", "geography"), ("property_type_key", "property_type"),
                              ("tenure_newbuild_key", "tenure_newbuild"), ("source_version_key", "source_version")):
            run(c, f"ALTER TABLE dw.fact_sale WITH CHECK ADD CONSTRAINT fk_sale_{table} FOREIGN KEY ({column}) "
                   f"REFERENCES dw.dim_{table} ({column})")
        clock.step("fact_sale keys and foreign keys", t)
        t = time.perf_counter()
        run(c, "UPDATE STATISTICS dw.fact_sale")
        apply_all(c, con, updates)
        clock.step(f"monthly updates applied again: {len(updates)}", t)
        t = time.perf_counter()
        run(c, "INSERT etl.pending_refresh SELECT DISTINCT date_key / 10000 FROM dw.fact_sale "
               "EXCEPT SELECT sale_year FROM etl.pending_refresh; EXEC etl.refresh_pending")
        clock.step("medians and counts", t)
        load_validation(c)
        run_file(c, "03_views.sql")
        for (name,) in c.execute("SELECT CONCAT(SCHEMA_NAME(schema_id), '.', name) FROM sys.tables ORDER BY 1").fetchall():
            print(f"{name:28}{one(c, f'SELECT COUNT(*) FROM {name}'):>12,}")
    (INTERIM / "warehouse_timings.json").write_text(json.dumps(clock, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
