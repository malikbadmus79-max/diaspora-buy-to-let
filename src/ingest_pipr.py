"""ONS Price Index of Private Rents: monthly rents for England and Wales areas, one row per area, month and category."""
import datetime as dt
import sys

import openpyxl
import pandas as pd

from ingest_common import INTERIM, RAW, ensure, log_vintage, timed

EDITION = "2026-12-16"
PATH = RAW / "ons" / f"pipr_{EDITION}.xlsx"
URL = ("https://www.ons.gov.uk/file?uri=/economy/inflationandpriceindices/datasets/"
       "priceindexofprivaterentsukmonthlypricestatistics/16december2026/"
       "priceindexofprivaterentsukmonthlypricestatistics.xlsx")
CATEGORIES = {  # source column suffix -> (dimension, category)
    "": ("all", "all"), " one bed": ("bedrooms", "1"), " two bed": ("bedrooms", "2"),
    " three bed": ("bedrooms", "3"), " four or more bed": ("bedrooms", "4+"),
    " detached": ("property_type", "D"), " semidetached": ("property_type", "S"),
    " terraced": ("property_type", "T"), " flat maisonette": ("property_type", "F")}
LEVELS = {"E92": "country", "W92": "country", "E12": "region"}


def main() -> int:
    ensure(PATH, URL)
    with timed("pipr"):
        ws = openpyxl.load_workbook(PATH, read_only=True)["Table 1"]
        rows = ws.iter_rows(min_row=3, values_only=True)
        col = {name: i for i, name in enumerate(next(rows))}
        out = []
        for r in rows:
            code = r[col["Area code"]]
            if not code or code[0] not in "EW":
                continue
            month = r[col["Time period"]]
            month = month.date() if isinstance(month, dt.datetime) else month
            for suffix, (dimension, category) in CATEGORIES.items():
                rent, index = r[col["Rental price" + suffix]], r[col["Index" + suffix]]
                out.append((month, code, r[col["Area name"]], LEVELS.get(code[:3], "local authority"), dimension,
                            category, rent if isinstance(rent, (int, float)) else None,
                            index if isinstance(index, (int, float)) else None))
        df = pd.DataFrame(out, columns=["month", "area_code", "area_name", "area_level", "dimension", "category",
                                        "rent_per_month_gbp", "rent_index"])
        latest = sorted(df["month"].unique())[-3:]
        df["is_provisional"] = df["month"].isin(latest)  # project rule: latest three months
        df["release_date"] = dt.date.fromisoformat(EDITION)
        df.to_parquet(INTERIM / "pipr_rents.parquet", index=False, compression="zstd")
    log_vintage("ONS PIPR rents", PATH, URL, f"{EDITION} edition, to {latest[-1]:%Y-%m}", len(df),
                "yes, latest three months", "pipr_rents.parquet")
    print(len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
