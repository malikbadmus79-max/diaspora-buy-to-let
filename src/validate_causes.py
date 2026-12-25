"""Phase 4: evidence for why cells fall outside their rule. Nothing here changes a pass or fail; it runs after the result is fixed.

Used by src/validate.py. `python src/validate.py --causes` also prints the evidence tables quoted in docs/phase4_result.md.
"""
import pandas as pd

from ingest_common import RAW, ensure, log_vintage
from warehouse import MONTHLY, pq

EW = "K04000001"
HPI = RAW / "ukhpi" / "UK-HPI-full-file-2026-10.csv"
REPOSSESSIONS = "https://publicdata.landregistry.gov.uk/market-trend-data/house-price-index-data/Repossession-2026-10.csv"
# HMLR: UK HPI months are final after 12 months, except one catch-up on 18 September 2024 that went back to January 2022
CAUSES = {
    "late": "Late registrations: sales added to Price Paid Data after the official figure was fixed",
    "extra": "Coverage: UK HPI counts more existing homes than Price Paid category A. Repossessions may be part of it; not proven",
    "recent": "Recent months: UK HPI holds more sales than the October 2026 Price Paid files. Cause not proven"}

# Status of a failed check, decided in the Phase 4 review. A failed check that is not listed is unexplained
STATUS = {**dict.fromkeys(("S1", "S2", "S3", "M2", "M3", "M4"), "Fail-explained"), "S4": "Fail-partly explained", "S5": "Fail-unexplained"}
REASON = {
    "S1": "Sales registered after ONS published in September 2023. About half are new homes",
    "S2": "Sales registered after ONS published in September 2023. About half are new homes",
    "S3": "Sales registered after ONS published in September 2023. About half are new homes",
    "M2": "New homes registered after ONS published. For existing homes alone, no gap",
    "M3": "New homes registered after ONS published. For existing homes alone, no gap",
    "M4": "New homes registered after ONS published. For existing homes alone, within 1.7%",
    "S4": "Late registrations explain the months where ours is higher. UK HPI also counts 2-3% more existing homes: cause not proven",
    "S5": "UK HPI holds more sales than our files from December 2025, by up to 18% in July 2026. To be checked again with the next Price Paid release"}


def existing_and_new(con) -> pd.DataFrame:
    """Category A sales and UK HPI volumes per month and area, split into new and existing homes."""
    con.execute(f"""CREATE OR REPLACE TEMP TABLE m AS SELECT date_trunc('month', d)::DATE AS month, region, is_new_build AS new, count(*) AS n
        FROM sale GROUP BY ALL""")
    ours = """SELECT month, region AS area, sum(n) FILTER (new) AS new, sum(n) FILTER (NOT new) AS old FROM m WHERE region IS NOT NULL GROUP BY ALL
        UNION ALL SELECT month, 'E92000001', sum(n) FILTER (new), sum(n) FILTER (NOT new) FROM m WHERE region LIKE 'E%' GROUP BY ALL
        UNION ALL SELECT month, 'K04000001', sum(n) FILTER (new), sum(n) FILTER (NOT new) FROM m GROUP BY ALL"""
    return con.execute(f"""SELECT strftime(month, '%Y-%m') AS period, area, coalesce(o.new, 0) AS new, o.old,
        try_cast(NewSalesVolume AS DOUBLE) AS hpi_new, try_cast(OldSalesVolume AS DOUBLE) AS hpi_old FROM ({ours}) o
        JOIN read_csv('{HPI.as_posix()}', all_varchar=true) h ON h.AreaCode = o.area AND strptime(h.Date, '%d/%m/%Y') = o.month
        WHERE h.SalesVolume IS NOT NULL""").df()


def explain(bad: pd.DataFrame, own: pd.DataFrame, con) -> pd.DataFrame:
    """Add the split of the gap and a cause to every cell outside its rule."""
    from validate import official_hpssa
    key = ["area", "type", "period"]
    ons = official_hpssa("count_new").rename(columns={"official": "ons_new"}).merge(
        official_hpssa("median_existing").rename(columns={"official": "ons_existing_median"}), on=key).merge(own, on=key)
    ons = ons.astype({"period": str})
    month = existing_and_new(con).assign(type="A")
    x = bad.merge(ons[key + ["ons_new", "count_new", "ons_existing_median", "median_existing"]], on=key, how="left").merge(month, on=key, how="left")
    hpi, price = x.check.isin(["S4", "S5"]), x.check.str.startswith("M")
    gap = x.ours - x.official
    x["gap_new_homes"] = (x["count_new"] - x.ons_new).where(~hpi, x.new - x.hpi_new).where(~price)
    x["gap_existing_homes"] = (gap - x.gap_new_homes).where(~price)
    x["existing_only_gap_pct"] = (100 * (x.median_existing / x.ons_existing_median - 1)).where(price)
    x["cause"] = "late"  # "recent" is the 12 months of the October 2026 edition that HMLR still revises
    x.loc[hpi & (gap < 0), "cause"] = "extra"
    x.loc[hpi & (gap < 0) & (x.period >= "2025-11"), "cause"] = "recent"
    x["cause"] = x.cause.map(CAUSES)
    return x[[*bad.columns, "gap_new_homes", "gap_existing_homes", "existing_only_gap_pct", "cause"]].round(
        {"gap_pct": 3, "existing_only_gap_pct": 3})


def report(cells: pd.DataFrame, own: pd.DataFrame, con) -> None:
    from validate import SOURCES, official_hpssa
    key = ["area", "type", "period"]
    show = lambda title, frame: print(f"\n{title}\n{frame.to_string()}")

    # 1. ONS counts: which homes make up the excess?
    c = official_hpssa("count").merge(official_hpssa("count_new").rename(columns={"official": "ons_new"}), on=key).merge(own, on=key)
    e = c[(c.area == EW) & (c.type == "A")].assign(excess=lambda x: x["count"] - x.official, new=lambda x: x.count_new - x.ons_new)
    e["new_gap_pct"] = 100 * e.new / e.ons_new
    e["existing_gap_pct"] = 100 * (e.excess - e.new) / (e.official - e.ons_new)
    show("Excess over ONS counts, England and Wales", e[["period", "official", "count", "excess", "new", "new_gap_pct", "existing_gap_pct"]]
         .astype({"period": str}).round(2))

    # 2. Medians of existing homes only, where late new homes cannot matter
    m = official_hpssa("median_existing").merge(own, on=key)
    m["gap"] = 100 * (m.median_existing / m.official - 1)
    m["late"] = m.period > pd.Period("2021-09", "M")
    show("Existing homes only: median gap to ONS, percent", m.assign(level=m.type.where(m.type == "A", "by type")).groupby(["late", "level"]).gap
         .agg(["size", "min", "median", "max", lambda g: int((g.abs() > 1).sum())]).round(3))
    show("M4 cells: all homes and existing homes only", cells[(cells.check == "M4")].merge(m.astype({"period": str}), on=key)
         .assign(outside_existing=lambda x: x.gap.abs() > 2).groupby("period")[["gap_pct", "gap"]].agg(["min", "max"]).round(2))

    # 3. UK HPI volumes
    h = existing_and_new(con)
    h["year"] = h.period.str[:4]
    path = ensure(RAW / "ukhpi" / "Repossession-2026-10.csv", REPOSSESSIONS)
    rep = pd.read_csv(path)
    log_vintage("UK HPI repossession volumes", path, REPOSSESSIONS, "2026-10 edition, published 2026-12-16", len(rep), "no; validation only",
                "docs/phase4_result.md", log=SOURCES)
    rep["period"] = pd.to_datetime(rep.date, format="%d/%m/%Y").dt.strftime("%Y-%m")
    h = h.merge(rep.rename(columns={"AreaCode": "area", "SalesVolume": "repossessions"})[["period", "area", "repossessions"]], on=["period", "area"], how="left")
    h["new_gap"], h["existing_gap"] = h.new - h.hpi_new, h.old - h.hpi_old
    year = h[h.area == EW].groupby("year")[["new", "hpi_new", "new_gap", "old", "hpi_old", "existing_gap"]].sum()
    show("Gap to UK HPI volumes, England and Wales", year.assign(new_pct=100 * year.new_gap / year.hpi_new, existing_pct=100 * year.existing_gap / year.hpi_old).round(1))
    r = h[~h.area.isin([EW, "E92000001"]) & h.period.between("2016-05", "2019-12")]
    g = r.groupby("area")[["hpi_old", "existing_gap", "repossessions"]].sum()
    show("Existing homes, May 2016 to December 2019, by region", g.assign(gap_pct=100 * g.existing_gap / g.hpi_old, repossession_pct=100 * g.repossessions / g.hpi_old).round(2))
    print("total", g.sum().round(0).to_dict(), "| correlation by region and month",
          round((-r.existing_gap / r.hpi_old).corr(r.repossessions / r.hpi_old), 3))
    # The same years against ONS: three sources side by side
    a = e[e.period.astype(str).str.endswith("-12")].assign(year=lambda x: x.period.astype(str).str[:4]).set_index("year")
    total = h[h.area == EW].groupby("year")[["hpi_new", "hpi_old"]].sum().sum(axis=1)
    show("Calendar years, England and Wales: ONS, ours, UK HPI", pd.DataFrame({"ons": a.official, "ours": a["count"], "uk_hpi": total}).dropna().round(0))

    # Would adding category B close the gap? Homes only (not type O), all months with a UK HPI volume
    ab = con.execute(f"""WITH b AS (SELECT strftime(transfer_date, '%Y-%m') AS period, c.region_code AS region, count(*) AS n FROM {pq('price_paid.parquet')} s
        LEFT JOIN {pq('geography_codes.parquet')} c ON c.source_code = s.la_code WHERE NOT is_category_a AND property_type <> 'O' GROUP BY ALL)
        SELECT period, region AS area, n AS b FROM b WHERE region IS NOT NULL UNION ALL SELECT period, 'E92000001', sum(n) FROM b WHERE region LIKE 'E%' GROUP BY ALL
        UNION ALL SELECT period, 'K04000001', sum(n) FROM b GROUP BY ALL""").df().merge(h, on=["period", "area"])
    ab["a"], ab["hpi"] = ab.new + ab.old, ab.hpi_new.fillna(0) + ab.hpi_old
    t = ab[ab.area == EW].groupby("year")[["hpi", "a", "b"]].sum()
    show("UK HPI volume against category A, and A plus B", t.assign(a_gap=100 * (t.a / t.hpi - 1), a_b_gap=100 * ((t.a + t.b) / t.hpi - 1)).round(1))
    x = ab[ab.period < "2025"]
    print(f"S4 cells within 2%: A {((x.a / x.hpi - 1).abs() <= 0.02).sum()}, A plus B {(((x.a + x.b) / x.hpi - 1).abs() <= 0.02).sum()}, of {len(x)}")

    # 4. Late registration: what one monthly file added, by month of sale
    show("Category A sales added by the October 2026 file, by month of sale", con.execute(f"""WITH u AS (
        SELECT date_trunc('month', strptime(column02, '%Y-%m-%d %H:%M'))::DATE AS month, count(*) AS added, count(*) FILTER (column05 = 'Y') AS new_homes
        FROM read_csv('{MONTHLY.as_posix()}', header=false, all_varchar=true) WHERE column14 = 'A' AND column15 = 'A' GROUP BY 1),
        t AS (SELECT date_trunc('month', d)::DATE AS month, count(*) AS total FROM sale GROUP BY 1)
        SELECT CASE WHEN month >= '2025-10-01' THEN strftime(month, '%Y-%m') ELSE strftime(month, '%Y') END AS sold, sum(added)::INT AS added,
               sum(new_homes)::INT AS new_homes, sum(total)::INT AS sales_now, round(100 * sum(added) / sum(total), 2) AS added_pct
        FROM u JOIN t USING (month) GROUP BY 1 ORDER BY 1""").df())
