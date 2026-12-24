"""Phase 0 checks: postcode -> local authority match rate, PIPR code match, coverage, monthly file, price sanity.

Usage: python src/check_joins.py geo rows monthly
"""
import sys
from pathlib import Path

import duckdb

from ppd_schema import read_csv_sql

ROOT = Path(__file__).resolve().parents[1]
I = (ROOT / "data" / "interim").as_posix()
RAW = (ROOT / "data" / "raw" / "ppd").as_posix()
con = duckdb.connect()
con.execute("SET memory_limit='1GB'; SET threads=2; SET preserve_insertion_order=false")
con.execute(f"SET temp_directory='{I}/duckdb_tmp'")


def show(title, sql):
    print(f"\n## {title}")
    con.sql(sql).show(max_rows=60, max_width=200)


def geo(year=2024):
    con.execute(f"CREATE TEMP TABLE p AS SELECT postcode, district, county, property_type, ppd_category "
                f"FROM {read_csv_sql([f'{RAW}/pp-{year}.csv'])}")
    con.execute(f"CREATE VIEW n AS SELECT * FROM '{I}/nspl.parquet'")
    con.execute(f"CREATE VIEW r AS SELECT * FROM '{I}/pipr.parquet'")
    con.execute("CREATE TEMP TABLE j AS SELECT p.*, n.la_code, n.doterm FROM p LEFT JOIN n USING (postcode)")
    show(f"PPD {year} to NSPL", """SELECT count(*) sales, count(postcode) FILTER (postcode <> '') with_postcode,
        count(la_code) matched, round(100.0*count(la_code)/count(*),3) pct_of_sales,
        round(100.0*count(la_code)/count(*) FILTER (postcode <> ''),3) pct_of_postcoded,
        count(DISTINCT postcode) FILTER (postcode <> '') distinct_pc,
        count(DISTINCT postcode) FILTER (la_code IS NOT NULL) distinct_pc_matched,
        count(*) FILTER (doterm <> '') sales_on_terminated_pc, count(DISTINCT la_code) las FROM j""")
    show("Unmatched by category", "SELECT ppd_category, coalesce(postcode,'')='' AS blank, count(*) FROM j "
         "WHERE la_code IS NULL GROUP BY ALL ORDER BY ALL")
    show("PIPR shape", "SELECT count(*), min(time_period), max(time_period), count(DISTINCT area_code) FROM r")
    show("PIPR areas by code prefix, latest month, with rents present", """SELECT left(area_code,3) prefix, count(*) areas,
        count(rental_price) rent, count(rental_price_two_bed) bed2, count(rental_price_detached) detached,
        count(rental_price_flat_maisonette) flat, min(area_name) example
        FROM r WHERE time_period=(SELECT max(time_period) FROM r) GROUP BY 1 ORDER BY 1""")
    show("PPD LA codes missing from PIPR", """SELECT la_code, any_value(district) district, count(*) sales FROM j
        WHERE la_code IS NOT NULL AND la_code NOT IN (SELECT area_code FROM r) GROUP BY 1 ORDER BY 3 DESC""")
    show("PIPR E06-E09/W06 codes with no PPD sales", f"""SELECT DISTINCT area_code, area_name FROM r
        WHERE left(area_code,3) IN ('E06','E07','E08','E09','W06')
        AND area_code NOT IN (SELECT la_code FROM j WHERE la_code IS NOT NULL)""")
    show("Share of sales reaching a PIPR rent", """SELECT round(100.0*count(*) FILTER (la_code IN
        (SELECT area_code FROM r))/count(*),3) pct FROM j""")
    show("PIPR months per LA (min/max) and missing rents", """SELECT min(c), max(c), sum(miss) FROM (SELECT area_code,
        count(*) c, count(*) - count(rental_price) miss FROM r
        WHERE left(area_code,3) IN ('E06','E07','E08','E09','W06') GROUP BY 1)""")
    show("Earnings-ratio codes vs PPD codes", f"""WITH e AS (SELECT DISTINCT la_code FROM '{I}/earnings_ratio.parquet'),
        k AS (SELECT DISTINCT la_code FROM j WHERE la_code IS NOT NULL)
        SELECT (SELECT count(*) FROM e) ratio_codes, (SELECT count(*) FROM k) ppd_codes,
        (SELECT count(*) FROM k JOIN e USING (la_code)) both_codes,
        (SELECT string_agg(la_code, ' ') FROM (FROM k ANTI JOIN e USING (la_code))) ppd_only,
        (SELECT string_agg(la_code, ' ') FROM (FROM e ANTI JOIN k USING (la_code))) ratio_only""")


def rows():
    show("Rows per year", f"""SELECT file_year, count(*) n, count(*) FILTER (ppd_category='A') cat_a,
        count(*) FILTER (ppd_category='B') cat_b, count(*) FILTER (property_type='O') type_o,
        count(*) FILTER (coalesce(postcode,'')='') no_postcode, min(transfer_date) lo, max(transfer_date) hi,
        median(price)::BIGINT median_all, (median(price) FILTER (ppd_category='A'))::BIGINT median_a,
        string_agg(DISTINCT record_status) st, string_agg(DISTINCT tenure) ten
        FROM '{I}/ppd_2015_2026.parquet' GROUP BY 1 ORDER BY 1""")


def monthly():
    con.execute(f"CREATE TEMP TABLE m AS SELECT transaction_id, price, record_status, year(transfer_date) y "
                f"FROM {read_csv_sql([f'{RAW}/pp-monthly-update-new-version.csv'])}")
    show("Monthly file against the same-release yearly files (2015+)", f"""SELECT m.record_status, count(*) n,
        count(p.transaction_id) in_yearly, count(*) FILTER (p.price = m.price) same_price FROM m
        LEFT JOIN '{I}/ppd_2015_2026.parquet' p USING (transaction_id) WHERE y >= 2015 GROUP BY 1 ORDER BY 1""")


if __name__ == "__main__":
    for step in sys.argv[1:]:
        {"geo": geo, "rows": rows, "monthly": monthly}[step]()
