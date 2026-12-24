"""CBN official exchange rates: monthly medians of the daily central rate. The daily file stays local."""
import json
import sys

import pandas as pd

from ingest_common import INTERIM, RAW, ensure, log_vintage, timed

PATH = RAW / "cbn" / "cbn_all_exchange_rates.json"
URL = "https://www.cbn.gov.ng/api/GetAllExchangeRates"
CODES = {"US DOLLAR": "USD", "POUNDS STERLING": "GBP", "POUND STERLING": "GBP"}


def monthly_medians(df: pd.DataFrame) -> pd.DataFrame:
    """One rate per day (the latest entry wins, as repeats can be corrections), then the median of each month."""
    df = df.assign(currency=df["currency"].str.strip().str.upper().map(CODES),
                   day=pd.to_datetime(df["ratedate"].str[:10]), rate=pd.to_numeric(df["centralrate"]))
    df = df[df["currency"].notna() & (df["rate"] > 0)].sort_values("id").drop_duplicates(["currency", "day"], keep="last")
    df = df.assign(month=df["day"].dt.to_period("M").dt.to_timestamp())
    out = df.groupby(["currency", "month"])["rate"].agg(ngn_per_unit="median", days="count").reset_index()
    last_day = df["day"].max()
    out["is_part_month"] = out["month"] == last_day.to_period("M").to_timestamp()
    if (last_day + pd.offsets.BDay(1)).month != last_day.month:
        out["is_part_month"] = False
    out["month"] = out["month"].dt.date
    return out


def main() -> int:
    ensure(PATH, URL)
    with timed("fx"):
        raw = pd.DataFrame(json.loads(PATH.read_text(encoding="utf-8-sig")))
        out = monthly_medians(raw)
        out.to_parquet(INTERIM / "fx_monthly.parquet", index=False, compression="zstd")
    log_vintage("CBN exchange rates", PATH, URL, f"daily rates to {raw['ratedate'].max()[:10]}", len(out),
                "no; December 2026 is a part-month", "fx_monthly.parquet")
    print(len(out), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
