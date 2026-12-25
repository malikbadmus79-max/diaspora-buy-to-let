"""Apply an HM Land Registry monthly update file to the warehouse. Running the same file twice changes nothing.

Usage: python src/load_monthly_update.py <file.csv> <release month, e.g. 2026-10> <publication date, e.g. 2026-11-27>
Apply files in month order. If a month was missed, download the yearly files again and run build_warehouse.py.
"""
import sys
import time
from pathlib import Path

from ingest_common import pull_date, sha256
from warehouse import Clock, connect, duck, run, stage_monthly


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    path, month, released = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    clock, t = Clock(), time.perf_counter()
    with connect() as c:
        print(f"{stage_monthly(c, duck(), path):,} rows staged")
        clock.step("staging", t)
        t = time.perf_counter()
        run(c, "EXEC etl.merge_sales_monthly ?, ?, ?, ?, ?", f"{month}-01", path.name, sha256(path), released, pull_date(path))
        clock.step("MERGE and medians", t)
        run(c, "TRUNCATE TABLE stg.sale")
        r = c.execute("SELECT TOP 1 rows_inserted, rows_updated, rows_deleted, rows_no_change FROM etl.load_log ORDER BY load_id DESC").fetchone()
        print("inserted {:,}, updated {:,}, deleted {:,}, no change {:,}".format(*r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
