"""Load the fixed window, the default settings and the purchase-tax rates from docs/dashboard_settings.json into the warehouse.

Usage: python src/load_settings.py      (also run by build_warehouse.py)
After changing the cut-off date, run `EXEC etl.refresh_window` or rebuild, so that the 12-month medians follow it.
"""
import json
import sys

from ingest_common import ROOT
from warehouse import connect, run

SETTINGS = json.loads((ROOT / "docs" / "dashboard_settings.json").read_text(encoding="utf-8"))


def load(c) -> None:
    run(c, "DELETE dw.report_window; DELETE dw.parameter; DELETE dw.stamp_duty_band")
    run(c, "INSERT dw.report_window VALUES (1, ?, ?)", SETTINGS["first_year"], SETTINGS["cutoff_date"])
    for p in SETTINGS["parameters"]:
        run(c, "INSERT dw.parameter VALUES (?,?,?,?,?,?,?)", p["name"], p["default"], p["min"], p["max"], p["step"], p["unit"], p["note"])
    for country in ("England", "Wales"):
        t = SETTINGS["stamp_duty"][country]
        for low, high, rate in t["bands"]:
            run(c, "INSERT dw.stamp_duty_band VALUES (?,?,?,?,?,?,?,?,?,?)", country, low, high, rate, t["non_resident_extra_pct"], t["tax"],
                t["valid_from"], t["source_url"], t["checked_on"], t["confirmation"])


if __name__ == "__main__":
    with connect() as connection:
        load(connection)
    sys.exit(0)
