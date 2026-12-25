"""Phase 4: compare the warehouse with published official figures, using the tolerances in docs/validation_rules.json.

Usage: python src/validate.py
Outputs: docs/validation_summary.csv (one line per check), docs/validation_mismatches.csv (every cell outside its rule, with the
evidence and cause from validate_causes.py), docs/validation_sources.csv (files used only here, so they stay out of the warehouse)
and data/interim/validation_cells.parquet (every cell compared).
"""
import csv
import json
import re
import sys

import openpyxl
import pandas as pd
import xlrd

from ingest_common import INTERIM, RAW, ROOT, ensure, log_vintage
from load_validation import load
from validate_causes import REASON, STATUS, explain, report
from warehouse import connect, duck, pq

RULES = json.loads((ROOT / "docs" / "validation_rules.json").read_text(encoding="utf-8"))
SITE = "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/housing/datasets/"
HPSSA = {
    "count": ("hpssadataset6numberofresidentialpropertysalesforadministrativegeographies.xls",
              "numberofresidentialpropertysalesfornationalandsubnationalgeographiesquarterlyrollingyearhpssadataset06"),
    "median": ("hpssadataset9medianpricepaidforadministrativegeographies.xls",
               "medianhousepricefornationalandsubnationalgeographiesquarterlyrollingyearhpssadataset09"),
    # Evidence for the causes only, never used for pass or fail
    "count_new": ("hpssadataset7numberofresidentialpropertysalesforadministrativegeographiesnewlybuiltdwellings.xls",
                  "numberofresidentialpropertysalesfornationalandsubnationalgeographiesnewlybuiltdwellingsquarterlyrollingyearhpssadataset07"),
    "median_existing": ("hpssadataset11medianpricepaidforadministrativegeographiesexistingdwellings.xls",
                        "medianhousepricefornationalandsubnationalgeographiesexistingdwellingsquarterlyrollingyearhpssadataset11")}
LABELS = {"count": "sales counts (dataset 6)", "median": "median prices (dataset 9)", "count_new": "sales counts, new homes (dataset 7)",
          "median_existing": "median prices, existing homes (dataset 11)"}
SOURCES = ROOT / "docs" / "validation_sources.csv"
SHEETS = {"1a": "A", "1b": "D", "1c": "S", "1d": "T", "1e": "F"}  # checked against each sheet's own title
TITLES = {"A": "by region and country", "D": "detached", "S": "semi-detached", "T": "terraced", "F": "flats"}
NATIONAL = ("K04000001", "E92000001")
BASE = "https://nigeriapropertycentre.com/market-trends/average-prices/"


def official_hpssa(measure: str) -> pd.DataFrame:
    name, dataset = HPSSA[measure]
    path = ensure(RAW / "ons" / name, f"{SITE}{dataset}/current/{name}")
    book, rows = xlrd.open_workbook(path), []
    for sheet, kind in SHEETS.items():
        s = book.sheet_by_name(sheet)
        title = s.cell_value(2, 0).lower()
        if TITLES[kind] not in title or (kind == "D" and "semi" in title):
            raise SystemExit(f"{name} {sheet}: unexpected title: {title}")
        head = s.row_values(6)
        for r in range(7, s.nrows):
            v = s.row_values(r)
            if re.match(r"[EWK]\d{8}$", str(v[0])):
                rows += [(v[0], kind, pd.Period(h.replace("Year ending ", ""), "M"), float(x)) for h, x in zip(head[2:], v[2:])]
    log_vintage(f"ONS HPSSA {LABELS[measure]}", path,
                f"{SITE}{dataset}/current/{name}", "2023-09-20 release, to year ending March 2023", len(rows), "no; validation only",
                "docs/validation_summary.csv" if measure in ("count", "median") else "docs/validation_mismatches.csv", log=SOURCES)
    return pd.DataFrame(rows, columns=["area", "type", "period", "official"])


def own_rolling_years(con) -> pd.DataFrame:
    """Counts and medians for years ending each quarter, from the same category A sales as the warehouse."""
    con.execute(f"""CREATE OR REPLACE TEMP TABLE sale AS SELECT transfer_date AS d, price, property_type AS type, is_new_build, c.region_code AS region
        FROM {pq('price_paid.parquet')} s LEFT JOIN {pq('geography_codes.parquet')} c ON c.source_code = s.la_code WHERE is_category_a""")
    out = []
    for end in pd.period_range("2015-12", "2023-03", freq="Q-DEC"):
        last = end.asfreq("M")
        # One scan per quarter: regions, England and the England and Wales total, for all homes and each type
        out += [(*r, last) for r in con.execute("""SELECT CASE WHEN grouping(region) = 0 THEN region WHEN grouping(england) = 0 THEN 'E92000001'
                    ELSE 'K04000001' END, coalesce(type, 'A'), count(*), median(price), count(*) FILTER (is_new_build),
                    median(price) FILTER (NOT is_new_build)
                FROM (SELECT *, coalesce(region LIKE 'E%', false) AS england FROM sale WHERE d >= ? AND d < ?)
                GROUP BY GROUPING SETS ((region), (region, type), (england), (england, type), (), (type))
                HAVING (grouping(region) = 1 OR region IS NOT NULL) AND (grouping(england) = 1 OR england)""",
            [(last - 11).start_time.date(), (last + 1).start_time.date()]).fetchall()]
    return pd.DataFrame(out, columns=["area", "type", "count", "median", "count_new", "median_existing", "period"])


def warehouse(c, sql: str, names: list[str]) -> pd.DataFrame:
    return pd.DataFrame([tuple(r) for r in c.execute(sql).fetchall()], columns=names)


def compare(check: str, frame: pd.DataFrame, expected: int) -> pd.DataFrame:
    """Gaps for one check. Stops if any cell the rule covers is missing from either side."""
    if len(frame) != expected or frame[["ours", "official"]].isna().any().any():
        raise SystemExit(f"{check}: {len(frame)} cells compared, {expected} expected, or a blank value")
    rule = RULES["checks"][check]
    out = frame.assign(check=check, gap_pct=100 * (frame.ours / frame.official - 1))
    if rule["min_pct"] == rule["max_pct"] == 0:
        out["ok"] = out.ours == out.official
    else:
        out["ok"] = out.gap_pct.between(rule["min_pct"], rule["max_pct"])
    return out[["check", "area", "type", "period", "ours", "official", "gap_pct", "ok"]].astype({"period": str})


def sales_and_prices(c, own: pd.DataFrame) -> list[pd.DataFrame]:
    parts = []
    settled = pd.Period("2021-09", "M")
    quarters, recent = 24, 6
    for measure in ("count", "median"):
        both = official_hpssa(measure).merge(own.rename(columns={measure: "ours"})[["area", "type", "period", "ours"]], on=["area", "type", "period"])
        a, old = both.type == "A", both.period <= settled
        if measure == "count":
            parts += [compare("S1", both[a & old], 12 * quarters), compare("S2", both[~a & old], 12 * 4 * quarters),
                      compare("S3", both[a & ~old], 12 * recent)]
        else:
            n = both.area.isin(NATIONAL)
            parts += [compare("M1", both[a & old & n], 2 * quarters), compare("M2", both[a & old & ~n], 10 * quarters),
                      compare("M3", both[~a & old], 12 * 4 * quarters), compare("M4", both[a & ~old], 12 * recent)]
    month = warehouse(c, """SELECT g.geography_code, h.date_key, s.sale_count, h.sales_volume FROM dw.fact_hpi h
        JOIN dw.dim_geography g ON g.geography_key = h.geography_key
        JOIN agg.sale_summary s ON s.period_type = 'month' AND s.period_key = h.date_key AND s.geography_key = h.geography_key
             AND s.property_type_key = 6 WHERE h.property_type_key = 6 AND h.sales_volume IS NOT NULL""", ["area", "key", "ours", "official"])
    month["period"] = pd.to_datetime(month.key.astype(str)).dt.to_period("M")
    month["type"] = "A"
    old = month.period <= pd.Period("2024-12", "M")
    parts += [compare("S4", month[old], 12 * 120), compare("S5", month[~old], 12 * 20)]
    total = warehouse(c, """SELECT s.period_key, SUM(IIF(g.is_region_level = 1 OR g.geography_key = -1, sale_count, 0)),
        SUM(IIF(g.geography_code = 'K04000001', sale_count, 0)) FROM agg.sale_summary s JOIN dw.dim_geography g ON g.geography_key = s.geography_key
        WHERE period_type = 'month' AND property_type_key = 6 GROUP BY s.period_key""", ["period", "ours", "official"])
    parts.append(compare("S6", total.assign(area="K04000001", type="A"), (total.period.max() // 10000 - 2015) * 12 + total.period.max() // 100 % 100))

    sheet = openpyxl.load_workbook(RAW / "ons" / "ratio_residence.xlsx", read_only=True)["1a"]
    table = list(sheet.iter_rows(values_only=True))
    ratio = pd.DataFrame([(r[0], int(h[-4:]), float(x)) for r in table[2:] if r[0] and re.match(r"[EWK]\d{8}$", str(r[0]))
                          for h, x in zip(table[1][2:], r[2:]) if h and int(str(h)[-4:]) >= 2016], columns=["area", "period", "official"])
    ye = warehouse(c, """SELECT g.geography_code, s.period_key / 10000, s.median_price_gbp FROM agg.sale_summary s
        JOIN dw.dim_geography g ON g.geography_key = s.geography_key WHERE period_type = 'ye_sept'""", ["area", "period", "ours"])
    ye["ours"] = ye.ours.astype(float)
    both = ratio.merge(ye, on=["area", "period"]).assign(type="A")
    parts += [compare("M5", both[both.period <= 2024], 12 * 9), compare("M6", both[both.period == 2025], 12)]
    return parts


def cpih(c) -> pd.DataFrame:
    """Against the raw ONS file, read here again without the ingest code."""
    raw = next((RAW / "ons").glob("cpih_l522_*.csv"))
    lines = dict(r for r in csv.reader(raw.open(encoding="utf-8-sig", newline="")) if len(r) == 2)
    month = {pd.Period(f"{k[:4]}-{pd.to_datetime(k[5:], format='%b').month:02}", "M"): float(v) for k, v in lines.items()
             if re.fullmatch(r"\d{4} [A-Z]{3}", k)}
    year = {k: float(v) for k, v in lines.items() if re.fullmatch(r"\d{4}", k)}
    got = warehouse(c, "SELECT date_key, date_key / 10000, cpih_index_2015_100, ons_year_average FROM dw.fact_cpih", ["key", "year", "ours", "average"])
    got["period"] = pd.to_datetime(got.key.astype(str)).dt.to_period("M")
    m = got.assign(official=got.period.map(month), type="month", ours=got.ours.astype(float))
    y = got.dropna(subset="average").drop_duplicates("year")
    y = y.assign(ours=y.average.astype(float), official=y.year.astype(str).map(year), period=y.year, type="year")
    return compare("C1", pd.concat([m, y])[["period", "type", "ours", "official"]].assign(area="UK"), 143 + 11)


def lagos(c) -> tuple[list[dict], list[dict]]:
    """Trace each stored row to the page it came from, and work out its flags again."""
    from ingest_npc import naira
    with (RAW / "npc" / "index_rows.jsonl").open(encoding="utf-8") as f:
        pages = {p["path"]: p for p in map(json.loads, f)}
    published = {(path, m["month"]): (m, p["accessed"]) for path, p in pages.items() for m in p["months"]
                 if m["month"] in ("2026-09", "2026-10", "2026-11") and naira(m["Figure"]) is not None}
    stored = [dict(zip([d[0] for d in cur.description], r)) for cur in [c.execute(
        """SELECT g.geography_code, p.property_type_code, n.* FROM dw.fact_npc_lagos n JOIN dw.dim_geography g ON g.geography_key = n.geography_key
           JOIN dw.dim_property_type p ON p.property_type_key = n.property_type_key""")] for r in cur.fetchall()]
    trace, flags, used = [], [], set()
    for r in stored:
        slug, month = r["geography_code"].removeprefix("NG-"), f"{r['date_key'] // 10000}-{r['date_key'] // 100 % 100:02}"
        market = {"asking_price": "for-sale", "asking_rent_per_year": "for-rent"}[r["measure"]]
        home = {"F": "flats-apartments/", "H": "houses/", "A": ""}[r["property_type_code"]]
        path = f"{market}/{home}lagos" + ("" if slug == "lagos" else f"/{slug}") + ("" if r["bedrooms"] == "all" else f"?bedrooms={r['bedrooms']}")
        label = {"row": path, "month": month}
        if r["source_url"] != f"{BASE}{path}#release-{month}":
            trace.append(label | {"problem": "address does not match the row"})
        if (path, month) not in published:
            trace.append(label | {"problem": "no such figure on the page"})
            continue
        used.add((path, month))
        m, accessed = published[path, month]
        low, _, high = m["Typical range"].partition("–")
        want = (naira(m["Figure"]), int(m["Listings"].replace(",", "")), naira(low), naira(high), pd.to_datetime(m["Released"], format="%d %b %Y").date().isoformat(), accessed)
        got = (r["value_ngn"], r["listing_count"], r["range_low_ngn"], r["range_high_ngn"], str(r["npc_release_date"]), str(r["date_accessed"]))
        if want != got:
            trace.append(label | {"problem": f"page {want}, stored {got}"})
        pooled, n = "3-month figure" in m["Notes"], want[1]
        if (r["meets_min_20"], r["meets_min_100"], r["small_sample"], r["is_three_month_figure"], r["rebuilt_from_archive"]) != (
                n >= 20 and not pooled, n >= 100 and not pooled, n < 100, pooled, month != "2026-11"):
            flags.append(label | {"problem": "flag is wrong"})
    trace += [{"row": k[0], "month": k[1], "problem": "published figure was not stored"} for k in published.keys() - used]
    if len({s for s, _ in used}) == 0 or not any(not r["meets_min_20"] for r in stored):
        flags.append({"row": "all", "month": "", "problem": "no row fails the minimum: rows may have been deleted"})
    low_yield = c.execute("SELECT COUNT(*) FROM agg.lagos_yield WHERE min_listings < 100").fetchone()[0]
    flags += [{"row": "agg.lagos_yield", "month": "", "problem": "under 100 listings"}] * low_yield
    return trace, flags


def sense_check(c) -> pd.DataFrame:
    """UK HPI yearly average (mean of 12 months) beside our median, by region."""
    f = warehouse(c, """SELECT g.geography_code, g.geography_name, s.period_key / 10000, s.median_price_gbp, h.average_price
        FROM agg.sale_summary s JOIN dw.dim_geography g ON g.geography_key = s.geography_key AND (g.is_region_level = 1 OR g.geography_code IN ('K04000001', 'E92000001'))
        JOIN (SELECT geography_key, date_key / 10000 y, AVG(CONVERT(float, average_price_gbp)) average_price FROM dw.fact_hpi WHERE property_type_key = 6
              GROUP BY geography_key, date_key / 10000) h ON h.geography_key = s.geography_key AND h.y = s.period_key / 10000
        WHERE s.period_type = 'year' AND s.property_type_key = 6 AND s.build_type = 'A' AND s.period_key < 20260101""", ["area", "name", "year", "median", "hpi"])
    return f.assign(median=f["median"].astype(float)).assign(gap_pct=lambda x: 100 * (x["median"] / x.hpi - 1))


def tolerance(rule: dict) -> str:
    low, high = rule["min_pct"], rule["max_pct"]
    return "Exact" if low == high == 0 else f"±{high:g}%" if low == -high else f"{low:g}% to +{high:g}%"


def main() -> int:
    c, con = connect(), duck()
    own = own_rolling_years(con)
    cells = pd.concat([*sales_and_prices(c, own), cpih(c)], ignore_index=True)
    trace, flags = lagos(c)
    lines = []
    for check, rule in RULES["checks"].items():
        if check in ("N1", "N2"):
            bad = trace if check == "N1" else flags
            lines.append({"check": check, "title": rule["title"], "official": rule["official"], "tolerance": "0 errors", "cells": 1355, "outside": len(bad), "median_gap_pct": "",
                          "lowest_gap_pct": "", "highest_gap_pct": ""})
            continue
        x = cells[cells.check == check]
        lines.append({"check": check, "title": rule["title"], "official": rule["official"], "tolerance": tolerance(rule), "cells": len(x),
                      "outside": int((~x.ok).sum()), "median_gap_pct": f"{x.gap_pct.median():.3f}", "lowest_gap_pct": f"{x.gap_pct.min():.3f}",
                      "highest_gap_pct": f"{x.gap_pct.max():.3f}"})
    for r in lines:
        failed = r["outside"] > 0
        r |= {"status": STATUS.get(r["check"], "Fail-unexplained") if failed else "Pass", "seen_before": RULES["checks"][r["check"]]["seen_before"],
              "reason": REASON.get(r["check"], "") if failed else ""}
    pd.DataFrame(lines).to_csv(ROOT / "docs" / "validation_summary.csv", index=False, lineterminator="\n")
    bad = explain(cells[~cells.ok].drop(columns="ok"), own, con)
    bad.to_csv(ROOT / "docs" / "validation_mismatches.csv", index=False, lineterminator="\n")
    cells.to_parquet(INTERIM / "validation_cells.parquet")
    print(pd.DataFrame(lines).drop(columns=["title", "official", "reason"]).to_string(index=False))
    for p in (trace + flags)[:10]:
        print(p)
    h = sense_check(c)
    h.to_parquet(INTERIM / "validation_hpi.parquet")
    r = h[~h.area.isin(NATIONAL)].sort_values(["area", "year"])
    rank = r.groupby("year").apply(lambda x: x["median"].rank().corr(x.hpi.rank()), include_groups=False)
    change = r.assign(m=r.groupby("area")["median"].pct_change(), i=r.groupby("area").hpi.pct_change()).dropna()
    moved = change[change.i.abs() >= 0.01]
    print(f"H1 (a) gap {r.gap_pct.min():.1f}% to {r.gap_pct.max():.1f}% | (b) lowest rank correlation {rank.min():.3f} | "
          f"(c) same direction {(moved.m * moved.i > 0).mean():.1%} of {len(moved)}")
    load(c)
    if "--causes" in sys.argv:
        report(cells, own, con)
    return 0


if __name__ == "__main__":
    sys.exit(main())
