"""Price Paid 2015-2026 with local authority and region codes from the ONS postcode lookup.

Outputs (all local, git-ignored):
  postcode_lookup.parquet     postcode -> la_code, region_code
  price_paid.parquet          one row per sale, no address fields. Sales that cannot be placed have la_code and
                              region_code 'UNKNOWN' (geography key -1 in the warehouse)
  price_paid_address.parquet  address fields by transaction_id. LOCAL ONLY: never publish.
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

import duckdb

import download_ppd
from ingest_common import INTERIM, RAW, ensure, log_vintage, timed, write_parquet
from ppd_schema import read_csv_sql

YEARS = range(2015, 2027)
NSPL = RAW / "ons" / "NSPL_NOV_2026.zip"
NSPL_URL = "https://www.arcgis.com/sharing/rest/content/items/e1091ffdb7cd4755adf3d3fe48e4ebde/data"
WALES = "W92000004"


def connect():
    con = duckdb.connect()
    con.execute("SET memory_limit='1GB'; SET threads=4; SET preserve_insertion_order=false")
    con.execute(f"SET temp_directory='{(INTERIM / 'duckdb_tmp').as_posix()}'")
    return con


def lookup(con) -> None:
    ensure(NSPL, NSPL_URL)
    tmp = INTERIM / "nspl_tmp.csv"
    with zipfile.ZipFile(NSPL) as z:
        with z.open("Data/NSPL_NOV_2026_UK.csv") as src, tmp.open("wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
    # Wales has no region code in the lookup, so the country code is used
    rows = write_parquet(con, f"""SELECT pcds AS postcode, lad26cd AS la_code,
        CASE WHEN lad26cd LIKE 'W%' THEN '{WALES}' ELSE rgn26cd END AS region_code
        FROM read_csv('{tmp.as_posix()}', header=true, all_varchar=true)
        WHERE lad26cd LIKE 'E%' OR lad26cd LIKE 'W%'""", "postcode_lookup.parquet")
    tmp.unlink()
    log_vintage("ONS postcode lookup (NSPL)", NSPL, NSPL_URL, "November 2026", rows, "no", "postcode_lookup.parquet")


def main() -> int:
    raw = RAW / "ppd"
    files = [raw / f"pp-{y}.csv" for y in YEARS]
    missing = [f.name for f in files if not f.exists()]
    if missing:
        sys.argv = [sys.argv[0], "16", *missing]
        if download_ppd.main():
            return 1
    con = connect()
    with timed("postcode_lookup"):
        lookup(con)
    csv = read_csv_sql([f.as_posix() for f in files])
    key = "CAST(trim(transaction_id, '{}') AS UUID)"
    with timed("price_paid"):
        # Yearly files already have changes and deletions applied; anything but A means the layout changed
        rows = write_parquet(con, f"""SELECT {key} AS transaction_id, CAST(price AS INTEGER) AS price,
            CAST(transfer_date AS DATE) AS transfer_date,
            CAST(regexp_extract(p.filename, 'pp-(\\d{{4}})', 1) AS SMALLINT) AS file_year,
            property_type, new_build = 'Y' AS is_new_build, tenure, ppd_category,
            ppd_category = 'A' AS is_category_a,
            CASE WHEN record_status = 'A' THEN 'A' ELSE error('unexpected record status') END AS record_status,
            coalesce(p.postcode, '') <> '' AS has_postcode, coalesce(n.la_code, 'UNKNOWN') AS la_code,
            coalesce(n.region_code, 'UNKNOWN') AS region_code
            FROM {csv} p LEFT JOIN '{(INTERIM / 'postcode_lookup.parquet').as_posix()}' n USING (postcode)""",
            "price_paid.parquet")
    with timed("price_paid_address (local only)"):
        write_parquet(con, f"""SELECT {key} AS transaction_id, postcode, paon, saon, street, locality, town,
            district, county FROM {csv}""", "price_paid_address.parquet")
    with timed("price_paid_hashes"):
        per_year = dict(con.execute(f"SELECT file_year, count(*) FROM '{(INTERIM / 'price_paid.parquet').as_posix()}' "
                                    "GROUP BY 1").fetchall())
        for y, f in zip(YEARS, files):
            meta = json.loads(Path(f"{f}.meta.json").read_text())
            log_vintage("HM Land Registry Price Paid", f, meta["url"], "October 2026 data, files of 2026-11-27",
                        per_year[y], {2025: "yes", 2026: "yes; incomplete, sales to 2026-10-30"}.get(y, "no"),
                        "price_paid.parquet", meta["downloaded_utc"][:10])
    print(rows, "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
