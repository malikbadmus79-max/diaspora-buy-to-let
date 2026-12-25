"""Load the validation results and the list of validation-only sources into the warehouse, for the Power BI validation page.

Usage: python src/load_validation.py      (also run by build_warehouse.py and at the end of validate.py)
"""
import csv
import re
import sys

from ingest_common import ROOT
from warehouse import connect, run


def load(c) -> None:
    def read(name: str) -> list[dict]:
        with (ROOT / "docs" / name).open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    run(c, "DELETE dw.validation_check; DELETE dw.validation_source")
    for n, r in enumerate(read("validation_summary.csv"), 1):
        run(c, "INSERT dw.validation_check VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", r["check"], n, r["title"], r["official"], r["tolerance"],
            int(r["cells"]), int(r["outside"]), r["lowest_gap_pct"] or None, r["highest_gap_pct"] or None, r["status"],
            r["seen_before"] == "True", r["reason"])
    for r in read("validation_sources.csv"):
        run(c, "INSERT dw.validation_source VALUES (?,?,?,?)", r["dataset"], re.search(r"\d{4}-\d\d-\d\d", r["release"]).group(),
            r["release"], r["pull_date"])


if __name__ == "__main__":
    with connect() as connection:
        load(connection)
    sys.exit(0)
