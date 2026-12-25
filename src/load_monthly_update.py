"""Apply an HM Land Registry monthly update file to the warehouse. Running the same file twice changes nothing.

Usage: python src/load_monthly_update.py <file.csv> <release month, e.g. 2026-10> <publication date, e.g. 2026-11-27>
The file is archived and added to docs/monthly_updates.csv, so build_warehouse.py applies it again after a rebuild.
Apply files in month order. If a month was missed, download the yearly files again and run build_warehouse.py.
"""
import sys
import time
from pathlib import Path

from monthly_updates import apply_update, archive, record
from warehouse import Clock, connect, duck


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    clock, t = Clock(), time.perf_counter()
    update = archive(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
    with connect() as c:
        print(f"{apply_update(c, duck(), update, refresh=True):,} rows staged")
        record(update)
        clock.step("monthly update", t)
        r = c.execute("SELECT TOP 1 rows_inserted, rows_updated, rows_deleted, rows_no_change FROM etl.load_log ORDER BY load_id DESC").fetchone()
        print("inserted {:,}, updated {:,}, deleted {:,}, no change {:,}".format(*r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
