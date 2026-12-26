"""Check the Power BI measures: run the real DAX and compare it with the expected values and with SQL. Writes docs/expected_values.md.

Usage: python tools/check_expected.py        (Power BI Desktop can stay closed; about a minute)
The model in powerbi/ is loaded into a private, temporary copy of the engine that comes with Power BI Desktop. See dax_engine.ps1.
The sliders move in fixed steps, so exact values such as 18.41 are tested in a second copy whose slider tables hold those values. The measures are the same.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import lower_quartile  # noqa: E402
from pbip_model import BANDS, SETTINGS, SLIDERS, STATUS, TABLES, literal, table_sql  # noqa: E402
from warehouse import connect, duck  # noqa: E402

VOIDS, UPLIFT, YIELD, CHARGE, BUDGET, RATE, LTV = SLIDERS
STRESS = {"A": ("Voids and management 19%, new-let rent uplift 1%", {VOIDS: 19, UPLIFT: 1}), "B": ("Voids and management 12%", {VOIDS: 12})}
MIXED = [{VOIDS: 10, UPLIFT: 5, YIELD: 5, RATE: 4.25, BUDGET: 250000}, {VOIDS: 25, CHARGE: 800, LTV: 60, RATE: 7}, {VOIDS: 0, UPLIFT: 10, YIELD: 4, LTV: 80, RATE: 3, CHARGE: 0, BUDGET: 1000000}]
HEADLINE = ("On realistic costs, no median-priced home pairs a 6% net yield with real price growth",
            "318 local authorities, 2015 to Jun 2026. Four North East areas clear 6% but lost value in real terms. The closest with real growth is Mansfield terraced at 5.88%. Buying below the median brings back 2 to 34 areas. "
            "Use the Screener sliders to test each assumption.")
GROSS = (("Mansfield", 3), ("Burnley", 3), ("Leeds", 4))  # gross yield by name: two terraced markets and one flat market
ROWS = """FILTER ( ADDCOLUMNS ( SUMMARIZE ( 'Screener', 'Local authority'[LAD23CD], 'Home type'[property_type_key] ), "y", [Net yield], "c", [Interest cover], "k", [Cash needed],
    "g", [Gap to pass], "r", [Result], "s", [Sample], "d", [Real growth] ), TRUE () )"""


def moved(values: dict, dax: str) -> str:
    """Move the sliders, as a reader does."""
    return f"EVALUATE CALCULATETABLE ( {dax}" + "".join(f", TREATAS ( {{ CURRENCY ( {literal(v)} ) }}, '{k}'[{k}] )" for k, v in values.items()) + " )"


def row(*measures: str) -> str:
    return "ROW ( " + ", ".join(f'"{i}", [{m}]' for i, m in enumerate(measures)) + " )"


def quartile_sql(full: bool) -> str:
    """The Screener table with lower-quartile prices. full keeps the average rent; otherwise rent is cut by the same share as the price."""
    con, c = duck(), connect()
    middle, lower = lower_quartile.prices(con, 0.5), lower_quartile.prices(con, 0.25)
    rows = [(k[0], k[1], p, n, 1 if full else p / middle[k][1], then) for k, (then, p, n) in lower.items()]
    cpih = dict(tuple(r) for r in c.execute("SELECT period_key, CONVERT(float, cpih_average) FROM agg.period_cpih").fetchall())
    inflation = cpih[max(cpih)] / cpih[20150101]
    values = ",".join(f"('{a}',{t},{p},{n},{s!r},{int(bool(then) and p / then > inflation)},{'NULL' if not then else repr(100 * (p / then / inflation - 1))})" for a, t, p, n, s, then in rows)
    return f"""SELECT y.geography_key, y.property_type_key, v.n AS sale_count, 'Shown' AS sample_status, CONVERT(float, v.p) AS median_price_gbp, CONVERT(float, y.annual_rent_gbp * v.s) AS annual_rent_gbp,
        IIF(y.annual_rent_gbp IS NULL, 0, 1) AS has_data, v.g AS meets_growth, CONVERT(float, v.r) AS real_growth_pct, CONVERT(float, NULL) AS stamp_duty_non_resident_gbp
        FROM (VALUES {values}) v (a, t, p, n, s, g, r) JOIN dw.dim_geography d ON d.geography_code = v.a
        JOIN pbi.la_yield y ON y.geography_key = d.geography_key AND y.property_type_key = v.t AND y.period_key = 20260630"""


def engine(models: list[dict]) -> dict:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        job, out = Path(work) / "job.json", Path(work) / "out.json"
        job.write_text(json.dumps({"work": work, "folder": str(ROOT / "powerbi/uk_naira.SemanticModel/definition"), "out": str(out), "models": models}), encoding="utf-8")
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "tools/dax_engine.ps1"), str(job)], check=True, stdout=subprocess.DEVNULL)
        got = json.loads(out.read_text(encoding="utf-8-sig"))
    if "fatal" in got:
        sys.exit(got["fatal"])
    return got


def sql_screen(c, values: dict) -> dict:
    s = {key: values.get(name, SETTINGS[key]["default"]) for name, (key, _, _) in SLIDERS.items()}
    rows = c.execute("""SELECT g.geography_code, x.* FROM agg.screen(?,?,?,?,?,?,?,?,2015) x JOIN dw.dim_geography g ON g.geography_key = x.geography_key WHERE x.property_type_key <> 6""",
                     s["mortgage_rate_pct"], s["rent_uplift_pct"], s["voids_management_pct"], s["service_charge_flat_gbp"], s["ltv_pct"], SETTINGS["icr_required"]["default"], s["budget_gbp"],
                     s["net_yield_threshold_pct"]).fetchall()
    return {(r[0], r.property_type_key): r for r in rows}


def differences(dax: list, sql: dict) -> int:
    """Rows where the DAX and SQL results differ, for every figure shown on the Screener page."""
    def near(a, b, limit):
        return (a is None) == (b is None) and (a is None or abs(float(a) - float(b)) <= limit)
    bad = 0 if len(dax) == len(sql) else abs(len(dax) - len(sql))
    for code, kind, y, cover, cash, gap, result, sample, growth in dax:
        r = sql[code, kind]
        known = r.net_yield_pct is not None
        ok = (near(None if y is None else 100 * y, r.net_yield_pct, 0.0001) and near(cover, r.cover_ratio, 0.0001) and near(cash, r.cash_needed_non_resident_gbp, 0.02)
              and near(None if growth is None else 100 * growth, r.real_growth_pct, 0.0001) and (result == "Pass") == bool(r.passes_all) and (result == "No data") == (not known)
              and (not known or (gap == 0) == bool(r.meets_yield and r.meets_cover))
              and (sample == "Hidden (under 100)") == (r.sale_count < 100) and sample.endswith("small") == (100 <= r.sale_count < 200))
        bad += not ok
    return bad


def main() -> int:
    c, checks, queries, exact_queries = connect(), [], [], []

    def ask(key, dax, to=queries):
        to.append({"id": key, "dax": dax})

    count = row("Authorities passing")
    corners = row("Trade-offs title", "Winners count", "Yield traps count", "Growth plays count", "Avoid count")
    terraced = ", 'Home type'[Home type] = \"Terraced\" )"
    singles = {"defaults": {}, "voids 18.41%": {VOIDS: 18.41}, "voids 18.42%": {VOIDS: 18.42}, "voids 12.01%": {VOIDS: 12.01}, "voids 12.02%": {VOIDS: 12.02}, "yield 5.88%": {YIELD: 5.88},
               "yield 5.89%": {YIELD: 5.89}, "yield 5.45%": {YIELD: 5.45}, "yield 5.46%": {YIELD: 5.46}, "uplift 1.98%": {UPLIFT: 1.98}, "uplift 1.97%": {UPLIFT: 1.97}, "uplift 9.98%": {UPLIFT: 9.98},
               "uplift 9.97%": {UPLIFT: 9.97}, "charge 182.40": {CHARGE: 182.4}, "charge 183": {CHARGE: 183}, "rate 0.01%": {RATE: 0.01}, "budget 100m": {BUDGET: 100000000},
               "rate 0.01%, budget 100m": {RATE: 0.01, BUDGET: 100000000}}
    for key, values in singles.items():
        ask(key, moved(values, count), exact_queries)
    for key, (_, values) in STRESS.items():
        ask("stress " + key, moved(values, row("Authorities passing", "Gap or margin card", "Authorities failing only on yield or cover", "Net yield needed", "Screener title")))
        ask("trade " + key, moved(values, corners).removesuffix(" )") + terraced)
        ask("top " + key, moved(values, """TOPN ( 6, FILTER ( ADDCOLUMNS ( SUMMARIZE ( 'Screener', 'Local authority'[Local authority], 'Home type'[Home type] ),
            "y", [Net yield], "k", [Shortlist rank], "r", [Result], "g", [Gap or margin] ), [k] >= 1 ), [k], ASC )""") + " ORDER BY [k]")
    ask("lowest rate", moved({RATE: 2}, count))
    ask("highest budget", moved({BUDGET: 1000000}, count))
    ask("default sliders", moved({k: SETTINGS[v[0]]["default"] for k, v in SLIDERS.items()}, count))
    ask("page 1", 'EVALUATE ROW ( "n", [Areas passing at the defaults], "h", [Headline], "a", [Local authorities], "t", [Trust title], "z", [Naira title], "s", [Screener title], "x", [Data as of] )')
    ask("near", """EVALUATE SELECTCOLUMNS ( 'Near miss default', "k", [Rank], "a", RELATED ( 'Local authority'[Local authority] ), "t", RELATED ( 'Home type'[Home type] ), "y", [Net yield], "g", [Gap to pass],
        "d", CALCULATE ( [Net yield], TREATAS ( { ( 'Near miss default'[geography_key], 'Near miss default'[property_type_key] ) }, 'Screener'[geography_key], 'Screener'[property_type_key] ), ALL ( 'Near miss default' ) ) ) ORDER BY [k]""")
    ask("break", 'EVALUATE ADDCOLUMNS ( VALUES ( \'Break-even default\'[Setting] ), "d", [Default], "f", [First area passes at], "w", [Which area], "e", [Five areas pass at] )')
    ask("trade default", f"EVALUATE CALCULATETABLE ( {corners}{terraced}")
    for home in ("Flat or maisonette", "Detached"):
        ask("trade " + home, f"EVALUATE CALCULATETABLE ( {corners}, 'Home type'[Home type] = \"{home}\" )")
    ask("labels", "EVALUATE CALCULATETABLE ( FILTER ( ADDCOLUMNS ( VALUES ( 'Local authority'[Local authority] ), \"l\", [Area label], \"y\", [Net yield] ), NOT ISBLANK ( [l] ) ), 'Home type'[Home type] = \"Terraced\" ) ORDER BY [y] DESC")
    ask("round 2", f"EVALUATE {row('Yield trap names', 'Headline, line 1', 'Headline, line 2', 'Naira title, line 1', 'Naira title, line 2', 'Screener title, line 1', 'Screener title, line 2')}")
    ask("long", f"EVALUATE CALCULATETABLE ( {row('Naira title, line 1', 'Naira title, line 2')}, 'Local authority'[Local authority] = \"St. Helens\", 'Naira lens'[Naira home type] = \"Semi-detached\" )")
    ask("nearest", "EVALUATE CALCULATETABLE ( FILTER ( ADDCOLUMNS ( VALUES ( 'Local authority'[Local authority] ), \"s\", [Short of the winners box], \"k\", [Winners box rank] ), [k] >= 1 && [k] <= 8 ), 'Home type'[Home type] = \"Terraced\" ) ORDER BY [k]")
    ask("nearest pick", "EVALUATE CALCULATETABLE ( TOPN ( 8, FILTER ( ADDCOLUMNS ( VALUES ( 'Local authority'[Local authority] ), \"s\", [Nearest order] ), NOT ISBLANK ( [s] ) ), [s], ASC ), 'Home type'[Home type] = \"Terraced\" ) ORDER BY [s]")
    ask("tiles", f"EVALUATE {row('Checks: Pass', 'Checks: Fail-explained', 'Checks: Fail-partly explained', 'Checks: Fail-unexplained', 'Hide below (sales)', 'Flag below (sales)')}")
    tip = row("Tip area", "Tip home type", "Tip price", "Tip gross yield", "Tip net yield", "Tip real growth", "Tip result")
    ask("tip", f"EVALUATE CALCULATETABLE ( {tip}, 'Local authority'[Local authority] = \"Burnley\", 'Home type'[Home type] = \"Terraced\" )")
    ask("tip map", f"EVALUATE CALCULATETABLE ( {tip}, 'Local authority'[Local authority] = \"Middlesbrough\" )")
    ask("tip none", f"EVALUATE CALCULATETABLE ( {tip}, 'Local authority'[Local authority] = \"City of London\" )")
    ask("ends", "EVALUATE SELECTCOLUMNS ( CALCULATETABLE ( ADDCOLUMNS ( SUMMARIZE ( FILTER ( 'Period', 'Period'[period_key] IN { 20150101, 20200101 } || 'Period'[is_latest_12_months] ), 'Period'[Period], 'Period'[sort_order] ), \"p\", [Price end label], \"r\", [Rent end label], \"c\", [CPIH end label] ), 'Local authority'[Local authority] = \"Burnley\", 'Home type'[Home type] = \"Terraced\" ), \"p\", [p], \"r\", [r], \"c\", [c], \"o\", 'Period'[sort_order] ) ORDER BY [o]")
    index = "[Price index], [Rent index], [CPIH index], [Price, latest], [Rent, latest], [CPIH, latest]"
    ask("spread", "EVALUATE CALCULATETABLE ( ADDCOLUMNS ( CROSSJOIN ( VALUES ( 'Local authority'[Local authority] ), VALUES ( 'Home type'[Home type] ) ), " + ", ".join(f'"{n}", {m.strip()}' for n, m in zip("abcdef", re.findall(r"\[[^\]]+\]", index)))
        + " ), 'Period'[is_latest_12_months] = TRUE () )")
    ask("colours", "EVALUATE ADDCOLUMNS ( VALUES ( 'Local authority'[Local authority] ), \"r\", CALCULATE ( MAX ( 'Local authority'[Region] ) ), \"c\", [Map colour] )")
    deep = ", 'Local authority'[Local authority] = \"Burnley\", 'Home type'[Home type] = \"Terraced\" )"
    ask("burnley", moved({VOIDS: 12}, row("Settings used, costs", "Area net yield", "Deep dive title", "Gap or margin", "Interest cover result", "Stamp duty")).removesuffix(" )") + deep)
    ask("no area", f"EVALUATE {row('Deep dive message', 'Index title', 'Area price, shown', 'Net yield heading', 'Deep dive box')}")
    ask("naira area", f"EVALUATE CALCULATETABLE ( {row('Naira title', 'Total in naira, shown', 'Price in pounds, shown')}, 'Local authority'[Local authority] = \"Burnley\", 'Naira lens'[Naira home type] = \"Terraced\" )")
    ask("naira all", f"EVALUATE {row('Typical naira multiple', 'Typical price multiple in pounds', 'Lagos note')}")
    ask("map", "EVALUATE FILTER ( ADDCOLUMNS ( VALUES ( 'Local authority'[LAD23CD] ), \"g\", [Gap to net yield threshold] ), NOT ISBLANK ( [g] ) )")
    ask("gross", """EVALUATE FILTER ( ADDCOLUMNS ( SUMMARIZE ( 'Screener', 'Local authority'[Local authority], 'Home type'[property_type_key] ), "y", [Gross yield] ), TRUE () )""")
    ask("gross moved", moved({VOIDS: 10, UPLIFT: 5, CHARGE: 0}, """FILTER ( ADDCOLUMNS ( SUMMARIZE ( 'Screener', 'Local authority'[Local authority], 'Home type'[property_type_key] ), "y", [Gross yield] ), TRUE () )"""))
    ask("panel", moved({VOIDS: 12}, row("Area panel")).removesuffix(" )") + deep)
    BINDING = {RATE: 6.75, LTV: 75, YIELD: 6}  # cover needs 6.328125%, more than four decimals as a fraction
    pairs = "FILTER ( ADDCOLUMNS ( SUMMARIZE ( 'Screener', 'Local authority'[LAD23CD], 'Home type'[property_type_key] ), \"p\", [Area panel], \"g\", [Gap or margin], \"c\", [Interest cover result], \"d\", [Stamp duty], \"n\", [Net yield needed], \"x\", [Gap to pass], \"r\", [Result], \"y\", [Net yield] ), NOT ISBLANK ( [y] ) )"
    ask("pairs defaults", moved({}, pairs))
    ask("pairs binding", moved(BINDING, pairs))
    ask("binding count", moved(BINDING, count))
    ask("panel empty", f"EVALUATE {row('Area panel', 'Deep dive title')}")
    for i, values in enumerate([{}, *MIXED]):
        ask(f"short {i}", moved(values, """FILTER ( ADDCOLUMNS ( SUMMARIZE ( 'Screener', 'Local authority'[LAD23CD], 'Home type'[property_type_key] ), "k", [Shortlist rank], "r", [Result], "s", [Shortlist result], "c", [Shortlist colour], "p", [Shortlist order] ), [k] >= 1 || NOT ISBLANK ( [p] ) )"""))
        ask(f"rows {i}", moved(values, ROWS), exact_queries)
        ask(f"count {i}", moved(values, count), exact_queries)

    blank = {t: f"SELECT TOP 0 * FROM ({table_sql(t)}) x" for t in TABLES}
    base = {t: table_sql(t) for t in TABLES}
    empty = {"_Measures": "SELECT TOP 0 '' AS Placeholder"}
    part = {t: base[t] for t in ("Local authority", "Home type")}
    used = [*singles.values(), *MIXED]
    exact = {k: "{ " + ", ".join(f"CURRENCY ( {literal(v)} )" for v in sorted({u[k] for u in used if k in u} | {SETTINGS[key]["default"]})) + " }" for k, (key, _, _) in SLIDERS.items()}
    models = [{"name": "main", "sql": {**base, **empty}, "queries": queries},
              {"name": "exact values", "sql": {**blank, **part, **empty, "Screener": base["Screener"]}, "sliders": exact, "queries": exact_queries}]
    for name, full in (("lower quartile, rent cut too", False), ("lower quartile, average rent", True)):
        models.append({"name": name.replace(",", ""), "sql": {**blank, **part, **empty, "Screener": quartile_sql(full)}, "queries": [{"id": name, "dax": "EVALUATE " + count}]})
    out = engine(models)
    got, failed = {}, []
    for r in out["results"]:
        if "error" in r:
            failed.append(f"{r['id']}: {r['error']}")
        rows = r.get("rows") or []
        got[r["id"]] = rows if not rows or isinstance(rows[0], list) else [rows]
    if failed:
        sys.exit("DAX errors:\n" + "\n".join(failed))

    def check(group, name, want, have):
        checks.append((group, name, want, have, want == have))

    one = lambda key: got[key][0][0]  # noqa: E731
    g = "Defaults"
    check(g, "Measures without an error", len(out["models"]["main"]["errors"]), 0)
    check(g, "Local authorities in the model", 318, got["page 1"][0][2])
    check(g, "Areas passing: Answer page (from SQL)", 0, got["page 1"][0][0])
    check(g, "Areas passing: Screener measure", 0, one("defaults"))
    check(g, "Areas passing with every slider placed on its default", 0, one("default sliders"))
    check(g, "Closest miss", "Mansfield, Terraced, 5.88%", "{}, {}, {:.2f}%".format(*got["near"][0][1:3], got["near"][0][3]))
    check(g, "Headline sentence is exactly as approved", True, got["page 1"][0][1] == ". ".join(HEADLINE))
    check(g, "Screener title", "No local authority passes at these settings. Closest: Mansfield terraced, 0.12pp short of the net yield needed", got["page 1"][0][5])
    check(g, "Areas with a colour on the map (two have no ONS rent)", 316, len(got["map"]))
    g = "One setting at a time: areas passing"
    for name, want in (("voids 18.41%", 1), ("voids 18.42%", 0), ("voids 12.01%", 5), ("voids 12.02%", 4), ("yield 5.88%", 1), ("yield 5.89%", 0), ("yield 5.45%", 5), ("yield 5.46%", 4), ("uplift 1.98%", 1),
                       ("uplift 1.97%", 0), ("uplift 9.98%", 5), ("uplift 9.97%", 4), ("charge 182.40", 1), ("charge 183", 0)):
        check(g, name, want, one(name))
    g = "Rate and budget never help alone: areas passing"
    for name, key in (("Mortgage rate slider at its lowest, 2%", "lowest rate"), ("Budget slider at its highest, £1,000,000", "highest budget"), ("Mortgage rate 0.01%", "rate 0.01%"), ("Budget £100 million", "budget 100m"),
                      ("Both at once", "rate 0.01%, budget 100m")):
        check(g, name, 0, one(key))
    g = "Two settings, and cheaper homes: areas passing"
    check(g, "Voids 19% and new-let rent uplift 1% (sliders)", 1, one("stress A"))
    check(g, "Lower-quartile prices, rent cut by the same share", 2, one("lower quartile, rent cut too"))
    check(g, "Lower-quartile prices, average rent kept", 34, one("lower quartile, average rent"))
    g = "DAX equals SQL"
    for i, values in enumerate([{}, *MIXED]):
        sql, label = sql_screen(c, values), ", ".join(f"{k.split(' (')[0].split(',')[0].lower()} {v:,}" for k, v in values.items()) or "defaults"
        check(g, f"Different rows out of {len(sql):,}: {label}", 0, differences(got[f"rows {i}"], sql))
        check(g, f"Areas passing: {label}", len({k[0] for k, r in sql.items() if r.passes_all}), one(f"count {i}"))
        short = got[f"short {i}"]
        check(g, f"Faster shortlist result that differs from the full one, {len(short)} rows: {label}", 0, sum(r[4][2:] != r[3] or (r[5] == STATUS["Pass"][0]) != (r[3] == "Pass") for r in short) if short else "no rows")
        check(g, f"The filter of the shortlist picks the rows ranked 1 to 14: {label}", sorted(r[:2] for r in short if r[2] is not None and r[2] <= 14), sorted(r[:2] for r in sorted((r for r in short if r[6] is not None), key=lambda r: -r[6])[:14]))
    check(g, "Near misses where the measure differs from the SQL view", 0, sum(abs(r[3] - 100 * r[5]) > 0.0001 for r in got["near"]))
    words = {r[0]: r[1:] for r in got["break"]}
    for (name, key), text in zip((("Voids and management", "voids_management_pct"), ("Net yield threshold", "net_yield_threshold_pct"), ("New-let rent uplift", "rent_uplift_pct")), ("%",) * 3):
        r = c.execute("SELECT first_area_value, fifth_area_value FROM pbi.break_even_default WHERE parameter_name = ?", key).fetchone()
        check(g, f"Break-even shown: {name}", f"{float(r[0]):g}{text}, {float(r[1]):g}{text}", f"{words[name][1]}, {words[name][3]}")
    check(g, "Break-even shown: rate and budget", "No value", " / ".join({words["Mortgage rate"][1], words["Budget (price)"][1]}))
    colours = got["colours"]
    falling = sorted(r[0] for r in colours if r[2] == BANDS["falling"])
    g = "Round 1 changes"
    check(g, "Settings text after drilling into Burnley terraced with voids 12%", "Settings: voids and management 12%, net yield 6%, new-let rent uplift 0%, flat service charge £1,500", got["burnley"][0][0])
    check(g, "Deep dive without an area: message only", ["Open from the Screener: right-click an area, then Drill through", None, "", " "], got["no area"][0][:4])
    check(g, "Trade-offs title changes with the home type (3 types, 3 titles)", 3, len({got[k][0][0] for k in ("trade default", "trade Flat or maisonette", "trade Detached")}))
    check(g, "Trade-offs title for flats names flats", True, "flat or maisonette market" in got["trade Flat or maisonette"][0][0])
    named = [r[0] for r in got["labels"]]
    trade = {k: r for k, r in sql_screen(c, {}).items() if k[1] == 3 and r.net_yield_pct is not None and r.real_growth_pct is not None}
    area = dict(tuple(r) for r in c.execute("SELECT geography_code, geography_name FROM dw.dim_geography").fetchall())
    best = sorted(trade, key=lambda k: -trade[k].net_yield_pct)
    want = {area[k[0]] for k in best[:8]} | {area[k[0]] for k in trade if trade[k].net_yield_pct >= 6 and not trade[k].meets_growth} | {"Westminster", "Salford", "Middlesbrough"}
    check(g, "Names on the Trade-offs chart, Terraced", ", ".join(sorted(want)), ", ".join(sorted(named)))
    check(g, "Orange areas on the map", "County Durham, Middlesbrough, Newcastle upon Tyne, Sunderland", ", ".join(falling))
    check(g, "All of them in the North East", {"North East"}, {r[1] for r in colours if r[0] in falling})
    check(g, "Screener card with 1 passing", "+0.02pp", got["stress A"][0][1])
    r = c.execute("SELECT typical_naira_multiple, typical_price_multiple FROM pbi.naira_headline").fetchone()
    check(g, "Naira multipliers with no filter equal SQL", [round(float(x), 6) for x in r], [round(x, 6) for x in got["naira all"][0][:2]])
    check(g, "Naira title follows the filters", "In naira, a typical terraced home in Burnley bought in June 2015 is worth " + got["naira area"][0][1], got["naira area"][0][0].split(" as much")[0])
    check(g, "Lagos note", "Lagos asking prices range ₦94m to ₦1,658m. Not comparable with sold prices.", got["naira all"][0][2])
    loose = {v for t in TABLES for r in c.execute(table_sql(t)).fetchall() for v in r if isinstance(v, str) and re.search("[*;\u2014]", v)}
    loose |= {v for rows in got.values() for r in rows for v in r if isinstance(v, str) and re.search("[*;\u2014]", v)}
    check(g, "Data and measure texts with an asterisk, semicolon or em dash", 0, len(loose))
    g = "Round 2 changes"
    best_of = {}
    for (code, _), r in sql_screen(c, {}).items():
        if r.net_yield_pct is not None and (code not in best_of or r.net_yield_pct > best_of[code].net_yield_pct):
            best_of[code] = r
    bands = {"falling": 0, "clear": 0, "near": 0, "low": 0, "none": 318 - len(best_of)}
    for r in best_of.values():
        y = float(r.net_yield_pct)
        bands["falling" if y >= 6 and not r.meets_growth else "clear" if y >= 5.5 else "near" if y >= 5 else "low"] += 1
    check(g, "Areas in each map colour, against SQL", bands, {k: sum(r[2] == v for r in colours) for k, v in BANDS.items()})
    check(g, "Areas at 6% or above that are not orange, from SQL", 0, sum(r.net_yield_pct >= 6 and bool(r.meets_growth) for r in best_of.values()))
    check(g, "Names on the map", "Yield traps: " + ", ".join(falling), got["round 2"][0][0])
    both = got["round 2"][0][1:]
    check(g, "Headline, then its second line, exactly as approved", " / ".join(HEADLINE), " / ".join(both[:2]))
    traps = {k: r for k, r in sql_screen(c, {}).items() if r.net_yield_pct is not None and r.net_yield_pct >= 6}
    check(g, "The four areas of the subtitle, from SQL: 6% or more, all with falling real prices, all in the North East", [4, True, True],
          [len({k[0] for k in traps}), all(r.real_growth_pct < 0 for r in traps.values()), {area[k[0]] for k in traps} == set(falling) and {r[1] for r in colours if r[0] in falling} == {"North East"}])
    check(g, "The range in the headline equals the two lower-quartile runs", f"{one('lower quartile, rent cut too')} to {one('lower quartile, average rent')} areas", re.search(r"\d+ to \d+ areas", both[1])[0])
    for name, whole, line in (("Naira", got["page 1"][0][4], 2), ("Screener", got["page 1"][0][5], 4)):
        check(g, f"{name} title: two lines equal the full sentence", whole, ". ".join(both[line:line + 2]))
    long = got["long"][0]
    check(g, "Long Naira title breaks before the exchange rate, and keeps St. Helens whole", True, len(long[0]) <= 125 and "St. Helens" in long[0] and long[1].startswith("Of which 5.96×") and long[1].endswith("not a real return"))
    short = {k: max(0, 6 - float(r.net_yield_pct)) + max(0, -float(r.real_growth_pct)) for k, r in trade.items()}
    nearest = sorted((k for k in short if short[k] > 0 and float(trade[k].median_price_gbp) <= SETTINGS["budget_gbp"]["default"]), key=lambda k: short[k])[:8]
    check(g, "The filter of the nearest eight gives the same areas as the full order", [r[0] for r in got["nearest"]], [r[0] for r in got["nearest pick"]])
    check(g, "Nearest the winners box, Terraced, against SQL", ", ".join(f"{area[k[0]]} {short[k]:.2f}" for k in nearest), ", ".join(f"{a} {v:.2f}" for a, v, _ in got["nearest"]))
    check(g, "Nearest the winners box, Terraced, is the same list as on the Answer page", [r[1] for r in got["near"][:8]], [r[0] for r in got["nearest pick"]])
    check(g, "Status tiles", [7, 6, 1, 1], got["tiles"][0][:4])
    check(g, "Sales limits on the Trust page", ["Hide below (sales): 100", "Flag below (sales): 200"], got["tiles"][0][4:])
    check(g, "Tooltip, Burnley terraced", ["Burnley", "Terraced", "£100,000", "7.32%", "5.86%", "+29.8%", "✕ Fails: yield"], got["tip"][0])
    check(g, "Tooltip on the map uses the best home type, Middlesbrough", ["Middlesbrough", "Terraced", f"{float(next(r for k, r in best_of.items() if area[k] == 'Middlesbrough').net_yield_pct):.2f}%", "✕ Fails: growth"], [got["tip map"][0][i] for i in (0, 1, 4, 6)])
    check(g, "Tooltip without a rent, City of London", ["City of London", "No figure"], got["tip none"][0][:2])
    check(g, "Line labels in Burnley: 2015, 2020 and the last point", [[None] * 3, [None] * 3, ["Price 182", "Rent 142", "CPIH 140"]], [r[:3] for r in got["ends"]])
    lines_, apart = [r[2:] for r in got["spread"]], []
    for r in lines_:
        real, place = [v for v in r[:3] if v is not None], [v for v in r[3:] if v is not None]
        height = max(*real, 100) - min(*real, 100)
        near, order = sorted(place), sorted(range(len(real)), key=lambda i: (real[i], -i))
        apart.append(len(real) == len(place) and order == sorted(range(len(place)), key=lambda i: place[i]) and all(b - a > 0.199 * height for a, b in zip(near, near[1:])))
    check(g, f"Names at the line ends keep their order and stay apart, in {len(lines_):,} area and home type pairs", len(lines_), sum(apart))
    g = "Round 4 changes"
    sql = {(r[0], r[1]): (None if r[2] is None else float(r[2]), None if r[3] is None or r[4] is None else 100 * float(r[3]) / float(r[4])) for r in c.execute("""SELECT g.geography_name, y.property_type_key, y.gross_yield_pct, y.annual_rent_gbp, y.median_price_gbp
        FROM pbi.la_yield y JOIN pbi.dim_geography g ON g.geography_key = y.geography_key WHERE y.period_key = 20260630 AND y.property_type_key <= 4""").fetchall()}
    dax = {(r[0], r[1]): None if r[2] is None else 100 * r[2] for r in got["gross"]}
    for name, kind in GROSS:
        check(g, f"Gross yield, {name} {'flats' if kind == 4 else 'terraced'}: SQL view, then DAX", f"{sql[name, kind][0]:.2f}%", f"{dax[name, kind]:.2f}%")
        check(g, f"Gross yield, {name} {'flats' if kind == 4 else 'terraced'}: rent over price from SQL, then DAX", f"{sql[name, kind][1]:.4f}%", f"{dax[name, kind]:.4f}%")
    wrong = sum((sql[k][0] is None) != (dax.get(k) is None) or (sql[k][0] is not None and abs(sql[k][0] - dax[k]) > 0.0001) for k in sql)
    check(g, f"Gross yield, different rows out of {len(sql):,}", 0, wrong if len(sql) == len(dax) else "row count differs")
    check(g, "Gross yield does not move with voids, uplift or service charge", True, sorted(got["gross"], key=str) == sorted(got["gross moved"], key=str))
    lines_ = got["panel"][0][0].split("\n")
    check(g, "Left panel of the deep dive, Burnley terraced with voids 12%", ["Home type: Terraced", "Region: North West", "", "Net yield needed: 6.00%", "Clears by 0.44pp", "Interest cover: 1.56 pass", "Stamp duty, non-resident: £7,000"], lines_[:7])
    check(g, "The same figures in the measures of the Screener", ["Clears by 0.44pp", "1.56 pass", "£7,000"], [got["burnley"][0][3], got["burnley"][0][4], f"£{got['burnley'][0][5]:,.0f}"])
    check(g, "Deep dive without an area: the title is the message, and the panel starts with the settings", [True, "Open from the Screener: right-click an area, then Drill through"],
          [got["panel empty"][0][0].startswith("Settings: "), got["panel empty"][0][1]])
    for key, values in (("pairs defaults", {}), ("pairs binding", BINDING)):
        label = "defaults" if not values else "mortgage rate 6.75%, where cover asks for more than 6%"
        s = sql_screen(c, values)
        want_ = max(6.0, 125 * 0.75 * values.get(RATE, 5.5) / 100)
        said = lambda r: [r[3] if r[3].startswith("Clears") else "Gap to pass: " + r[3], "Interest cover: " + r[4], f"Stamp duty, non-resident: £{int(r[5] + 0.5):,}"]  # noqa: E731
        check(g, f"Deep dive panel that differs from the Screener, out of {len(got[key]):,} pairs: {label}", 0, sum(r[2].split("\n")[4:7] != said(r) for r in got[key]))
        check(g, f"Interest cover shown that differs from SQL: {label}", 0, sum(abs(float(r[4].split()[0]) - float(s[r[0], r[1]].cover_ratio)) > 0.00501 for r in got[key]))
        check(g, f"Net yield needed: {label}", f"{want_:.6f}%", f"{100 * got[key][0][6]:.6f}%")
    check(g, "Areas passing at mortgage rate 6.75%, against SQL", len({k[0] for k, r in sql_screen(c, BINDING).items() if r.passes_all}), one("binding count"))
    g = "Small samples"
    sql, dax = sql_screen(c, {}), {(r[0], r[1]): r for r in got["rows 0"]}
    small = [k for k, r in sql.items() if r.sale_count < 100]
    check(g, f"Home types under 100 sales ({len(small)}) that still show a yield", 0, sum(dax[k][2] is not None for k in small))
    check(g, "Home types with 100 to 199 sales that carry the flag", sum(100 <= r.sale_count < 200 for r in sql.values()), sum(r[7].endswith("small") for r in dax.values()))
    g = "Other pages"
    check(g, "Naira title", "In naira, a typical home bought in June 2015 is worth 8.7× as much, of which 5.96× is the exchange rate alone. Exchange-rate effect, not a real return", got["page 1"][0][4])
    check(g, "Trust title", "All 15 checks run. 7 pass, 7 fail for a known or partly known reason, 1 still open", got["page 1"][0][3])

    ok = sum(x[4] for x in checks)
    lines = ["# Expected values", "", "Written by `python tools/check_expected.py`. Do not edit by hand. The script runs the real measures of the Power BI model, outside Power BI Desktop, and compares them with "
             "the values below and with SQL.", "", f"**Last run: {ok} of {len(checks)} checks pass.**", ""]
    last = None
    for group, name, want, have, good in checks:
        if group != last:
            lines += ["", f"## {group}", "", "| Check | Expected | Got | |", "|---|---|---|---|"]
            last = group
        lines.append(f"| {name} | {want} | {have} | {'OK' if good else '**FAIL**'} |")
    lines += ["", "## For the screenshots", "", "Compare each screenshot with these figures. Press **Reset to defaults** between states.", ""]
    for key, label, screen in (("default", "Defaults", None), ("A", "Stress A: " + STRESS["A"][0], "stress A"), ("B", "Stress B: " + STRESS["B"][0], "stress B")):
        t = got["trade " + key][0]
        lines += [f"### {label}", ""]
        if screen:
            n, gap, near, need, title = got[screen][0]
            card = "best margin" if n else "closest gap"
            lines += [f"- **Screener title:** {title}", f"- **Screener cards:** {n} passing, {card} {gap}, {near} failing only on yield or cover, net yield needed {100 * need:.2f}%",
                      "- **Top of the shortlist:** " + "; ".join(f"{a} {b.lower()} {100 * y:.2f}% ({r}, {g})" for a, b, y, _, r, g in got["top " + key])]
        else:
            top = got["near"][:6]
            lines += [f"- **Screener title:** {got['page 1'][0][5]}", "- **Top of the shortlist:** " + "; ".join(f"{r[1]} {r[2].lower()} {r[3]:.2f}%" for r in top)]
        lines += [f"- **Trade-offs title, Terraced:** {t[0]}", f"- **Trade-offs corners, Terraced:** {', '.join(t[1:])}", ""]
    lines += ["The Answer page must look the same in every state: it always shows the defaults.", ""]
    (ROOT / "docs/expected_values.md").write_text("\n".join(lines), encoding="utf-8")
    for x in checks:
        if not x[4]:
            print("FAIL", *x[:4], sep=" | ")
    print(f"{ok} of {len(checks)} checks pass")
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
