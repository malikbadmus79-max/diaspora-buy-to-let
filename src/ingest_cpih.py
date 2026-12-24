"""ONS CPIH index, all items, 2015 = 100 (series L522): annual and monthly values."""
import csv
import datetime as dt
import sys

import pandas as pd

from ingest_common import INTERIM, RAW, ensure, log_vintage, timed

PATH = RAW / "ons" / "cpih_l522_2026-12-16.csv"
URL = ("https://www.ons.gov.uk/generator?format=csv&uri=/economy/inflationandpriceindices/timeseries/l522/mm23")


def main() -> int:
    ensure(PATH, URL)
    with timed("cpih"):
        with PATH.open(encoding="utf-8-sig", newline="") as f:
            lines = list(csv.reader(f))
        info = {r[0]: r[1] for r in lines if len(r) == 2}
        if info["CDID"] != "L522":
            raise SystemExit("unexpected CPIH series")
        out = []
        for period, value in ((r[0], r[1]) for r in lines if len(r) == 2 and r[0][:4].isdigit()):
            if len(period) == 4:
                out.append(("annual", dt.date(int(period), 1, 1), float(value)))
            elif "Q" not in period:
                out.append(("monthly", dt.datetime.strptime(period.title(), "%Y %b").date(), float(value)))
        df = pd.DataFrame(out, columns=["frequency", "period_start", "cpih_index_2015_100"])
        df.to_parquet(INTERIM / "cpih.parquet", index=False, compression="zstd")
    log_vintage("ONS CPIH index (L522)", PATH, URL, f"released {info['Release date']}", len(df), "no", "cpih.parquet")
    print(len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
