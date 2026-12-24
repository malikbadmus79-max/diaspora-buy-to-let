"""Convert the ONS files (PIPR rents, earnings ratio, NSPL postcodes) to Parquet.

Usage: python src/build_ons_parquet.py [pipr] [ratio] [nspl]   (default: all)
"""
import datetime as dt
import shutil
import sys
import zipfile
from pathlib import Path

import duckdb
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "ons"
OUT = ROOT / "data" / "interim"


def snake(s: str) -> str:
    return "_".join("".join(ch if ch.isalnum() else " " for ch in s.lower()).split())


def number(v):
    """ONS marks missing values with codes such as [x] and [z]."""
    return v if isinstance(v, (int, float)) else None


def pipr() -> None:
    ws = openpyxl.load_workbook(RAW / "pipr_2026-12-16.xlsx", read_only=True)["Table 1"]
    rows = ws.iter_rows(min_row=3, values_only=True)
    header = [snake(str(h)) for h in next(rows)]
    keep = [i for i, h in enumerate(header) if i < 4 or h.startswith(("index", "rental_price"))]
    data = [[r[i] if i < 4 else number(r[i]) for i in keep] for r in rows if r[1]]
    df = pd.DataFrame(data, columns=[header[i] for i in keep])
    df["time_period"] = [t.date() if isinstance(t, dt.datetime) else dt.date(1899, 12, 30) + dt.timedelta(int(t))
                         for t in df["time_period"]]
    df.to_parquet(OUT / "pipr.parquet", index=False)
    print("pipr", df.shape)


def ratio() -> None:
    ws = openpyxl.load_workbook(RAW / "ratio_residence.xlsx", read_only=True)["5c"]
    rows = list(ws.iter_rows(values_only=True))
    h = next(i for i, r in enumerate(rows) if "Local authority code" in r)
    df = pd.DataFrame(rows[h + 1:], columns=[str(c) for c in rows[h]])
    years = [c for c in df.columns if c.isdigit()]
    df = df.melt(id_vars=["Local authority code", "Local authority name"], value_vars=years,
                 var_name="year", value_name="ratio").dropna(subset=["Local authority code"])
    df.columns = ["la_code", "la_name", "year", "ratio"]
    df["year"], df["ratio"] = df["year"].astype(int), pd.to_numeric(df["ratio"], errors="coerce")
    df.to_parquet(OUT / "earnings_ratio.parquet", index=False)
    print("ratio", df.shape, "title:", rows[0][0], rows[1][0])


def nspl() -> None:
    with zipfile.ZipFile(RAW / "NSPL_NOV_2026.zip") as z:
        member = max((i for i in z.infolist() if i.filename.lower().endswith(".csv")), key=lambda i: i.file_size)
        csv = OUT / "nspl_tmp.csv"
        with z.open(member) as src, csv.open("wb") as dst:
            shutil.copyfileobj(src, dst)
    con = duckdb.connect()
    con.execute("SET memory_limit='600MB'; SET threads=2; SET preserve_insertion_order=false")
    src = f"read_csv('{csv.as_posix()}', header=true, all_varchar=true)"
    cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()]
    print("nspl member", member.filename, member.file_size, cols)
    la = next(c for c in cols if c.lower() in ("laua", "oslaua") or
              (c.lower().startswith("lad") and c.lower().endswith("cd")))
    pcds = next(c for c in cols if c.lower() == "pcds")
    term = next(c for c in cols if c.lower() == "doterm")
    con.execute(f'COPY (SELECT "{pcds}" AS postcode, "{la}" AS la_code, "{term}" AS doterm FROM {src}) '
                f"TO '{(OUT / 'nspl.parquet').as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
    csv.unlink()
    print("la column", la, con.execute(f"SELECT count(*), count(la_code), count(DISTINCT la_code) "
                                       f"FROM '{(OUT / 'nspl.parquet').as_posix()}'").fetchone())


if __name__ == "__main__":
    for step in sys.argv[1:] or ["pipr", "ratio", "nspl"]:
        {"pipr": pipr, "ratio": ratio, "nspl": nspl}[step]()
