"""Convert the yearly Price Paid CSVs to one Parquet file; print time, size and peak memory."""
import json
import sys
import time
from pathlib import Path

import duckdb
import psutil

from ppd_schema import COLUMNS, read_csv_sql

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "ppd"
OUT = ROOT / "data" / "interim" / "ppd_2015_2026.parquet"


def main() -> int:
    files = [RAW / f"pp-{y}.csv" for y in range(2015, 2027)]
    missing = [f.name for f in files if not f.exists()]
    if missing:
        print("missing:", missing)
        return 1
    con = duckdb.connect()
    con.execute("SET memory_limit='1GB'; SET threads=4; SET preserve_insertion_order=false")
    con.execute(f"SET temp_directory='{(ROOT / 'data' / 'interim' / 'duckdb_tmp').as_posix()}'")
    select = ", ".join("CAST(transfer_date AS DATE) AS transfer_date" if c == "transfer_date" else c
                       for c in COLUMNS)
    t = time.perf_counter()
    con.execute(
        f"COPY (SELECT {select}, CAST(regexp_extract(filename, 'pp-(\\d{{4}})', 1) AS SMALLINT) AS file_year "
        f"FROM {read_csv_sql([f.as_posix() for f in files])}) "
        f"TO '{OUT.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
    seconds = time.perf_counter() - t
    print(json.dumps({
        "seconds": round(seconds, 1),
        "csv_mb": round(sum(f.stat().st_size for f in files) / 1e6, 1),
        "parquet_mb": round(OUT.stat().st_size / 1e6, 1),
        "peak_process_mb": round(psutil.Process().memory_info().peak_wset / 1e6, 1),
        "rows": con.execute(f"SELECT count(*) FROM '{OUT.as_posix()}'").fetchone()[0],
        "duckdb": duckdb.__version__,
    }, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
