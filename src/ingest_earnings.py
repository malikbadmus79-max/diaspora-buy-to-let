"""ONS house price to residence-based earnings: median price, earnings and ratio by local authority, region and country."""
import sys

import openpyxl
import pandas as pd

from ingest_common import INTERIM, RAW, ensure, log_vintage, timed

PATH = RAW / "ons" / "ratio_residence.xlsx"
URL = ("https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/housing/datasets/"
       "ratioofhousepricetoresidencebasedearningslowerquartileandmedian/current/"
       "aff2ratioofhousepricetoresidencebasedearnings.xlsx")
SHEETS = {"median_price_gbp": ("1a", "5a"), "median_earnings_gbp": ("1b", "5b"), "price_to_earnings": ("1c", "5c")}
LEVELS = {"K04": "England and Wales", "E92": "country", "W92": "country", "E12": "region"}


def read(wb, sheet: str, measure: str) -> pd.DataFrame:
    rows = list(wb[sheet].iter_rows(values_only=True))
    code, name = ("Local authority code", "Local authority name") if sheet[0] == "5" else ("Code", "Name")
    h = next(i for i, r in enumerate(rows) if code in r)
    df = pd.DataFrame(rows[h + 1:], columns=[str(c) for c in rows[h]]).dropna(subset=[code])
    years = [c for c in df.columns if c[-4:].isdigit()]  # "2025" or "Year ending Sep 2025"; skips the 5-year average
    df = df.melt(id_vars=[code, name], value_vars=years, var_name="year", value_name=measure)
    df = df.rename(columns={code: "area_code", name: "area_name"})
    df["year"] = df["year"].str[-4:].astype("int16")
    df[measure] = pd.to_numeric(df[measure], errors="coerce")
    return df


def main() -> int:
    ensure(PATH, URL)
    with timed("earnings"):
        wb = openpyxl.load_workbook(PATH, read_only=True)
        merged = None
        for measure, sheets in SHEETS.items():
            part = pd.concat([read(wb, s, measure) for s in sheets], ignore_index=True)
            merged = part if merged is None else merged.merge(
                part.drop(columns="area_name"), on=["area_code", "year"], how="outer", validate="1:1")
        merged.insert(2, "area_level", merged["area_code"].str[:3].map(LEVELS).fillna("local authority"))
        merged["is_provisional"] = merged["year"] == 2025
        merged = merged.sort_values(["area_code", "year"])
        merged.to_parquet(INTERIM / "house_price_earnings.parquet", index=False, compression="zstd")
    log_vintage("ONS house price to earnings", PATH, URL, "2026-03-26 edition, to 2025", len(merged),
                "yes, 2025", "house_price_earnings.parquet")
    print(len(merged), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
