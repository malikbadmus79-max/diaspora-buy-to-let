"""UK House Price Index: average price and index for England and Wales regions and totals, by property type, monthly."""
import sys

import duckdb

from ingest_common import INTERIM, RAW, ensure, log_vintage, timed, write_parquet

EDITION, RELEASED = "2026-10", "2026-12-16"  # latest month covered, publication date
FIRST = "2015-01-01"
PATH = RAW / "ukhpi" / f"UK-HPI-full-file-{EDITION}.csv"
URL = ("https://publicdata.landregistry.gov.uk/market-trend-data/house-price-index-data/"
       f"UK-HPI-full-file-{EDITION}.csv")
TYPES = {"all": ("AveragePrice", "Index"), "D": ("DetachedPrice", "DetachedIndex"),
         "S": ("SemiDetachedPrice", "SemiDetachedIndex"), "T": ("TerracedPrice", "TerracedIndex"),
         "F": ("FlatPrice", "FlatIndex")}


def main() -> int:
    ensure(PATH, URL)
    con = duckdb.connect()
    con.execute("SET memory_limit='600MB'; SET threads=2")
    with timed("ukhpi"):
        con.execute(f"""CREATE TEMP TABLE h AS SELECT * FROM read_csv('{PATH.as_posix()}', header=true,
            dateformat='%d/%m/%Y', sample_size=-1) WHERE Date >= '{FIRST}'
            AND (AreaCode LIKE 'E12%' OR AreaCode IN ('E92000001', 'W92000004', 'K04000001'))""")
        # Estimate 1 is the first published value for a month; HM Land Registry revises the latest 12 months
        query = " UNION ALL ".join(f"""SELECT Date AS month, AreaCode AS area_code, RegionName AS area_name,
            CASE left(AreaCode, 3) WHEN 'E12' THEN 'region' WHEN 'K04' THEN 'England and Wales' ELSE 'country' END
            AS area_level, '{t}' AS property_type, CAST({price} AS INTEGER) AS average_price_gbp,
            CAST({index} AS DOUBLE) AS price_index, {'CAST(SalesVolume AS INTEGER)' if t == 'all' else 'NULL::INTEGER'}
            AS sales_volume, date_diff('month', Date, DATE '{EDITION}-01') + 1 AS estimate_number,
            date_diff('month', Date, DATE '{EDITION}-01') < 12 AS is_provisional,
            '{EDITION}' AS edition, DATE '{RELEASED}' AS release_date FROM h""" for t, (price, index) in TYPES.items())
        rows = write_parquet(con, f"SELECT * FROM ({query}) ORDER BY area_code, property_type, month",
                             "uk_hpi.parquet")
    log_vintage("UK House Price Index", PATH, URL, f"{EDITION} edition, published {RELEASED}", rows,
                "yes, latest 12 months", "uk_hpi.parquet")
    print(rows, "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
