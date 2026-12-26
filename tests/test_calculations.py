"""Phase 5a: hand-worked examples for each calculation, the sample rule, the cut-off, and rents and yields worked out again from the files."""
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
pyodbc = pytest.importorskip("pyodbc")
from ingest_common import INTERIM  # noqa: E402
import lower_quartile  # noqa: E402
from warehouse import connect, duck, one, pq, run  # noqa: E402

CUTOFF = 20260630
# Views that may hold later dates, by design: trust and validation pages, and the one Lagos card
PAST_CUTOFF = {"trust_month", "validation_hpi_price", "validation_hpi_volume", "lagos_card"}


@pytest.fixture(scope="module")
def db():
    if not (INTERIM / "price_paid.parquet").exists():
        pytest.skip("price_paid.parquet not built")
    try:
        c = connect()
    except pyodbc.Error:
        pytest.skip("SQL Server or uk_lagos not available")
    if one(c, "SELECT OBJECT_ID('pbi.la_yield')") is None:
        pytest.skip("warehouse not built")
    yield c
    c.close()


@pytest.fixture
def rolled_back(db):
    db.autocommit = False
    yield db
    db.rollback()
    db.autocommit = True


def rows(c, sql: str, *args) -> list[tuple]:
    return [tuple(r) for r in c.execute(sql, *args).fetchall()]


# Net rent = rent x (1 + uplift) x (1 - voids and management) - service charge. Net yield and interest cover both use it

@pytest.mark.parametrize("rent, price, rate, ltv, uplift, voids, charge, interest, net, covered", [
    # 75% of 160,000 = 120,000; at 5.5% the interest is 6,600; 1.25 times that is 8,250
    (8250.00, 160000, 5.5, 75, 0, 0, 0, 6600, 8250.00, True),      # exactly enough
    (8249.99, 160000, 5.5, 75, 0, 0, 0, 6600, 8249.99, False),     # one penny short
    (8250.00, 160000, 5.5, 75, 0, 10, 0, 6600, 7425.00, False),    # 10% off for voids and management
    (8250.00, 160000, 5.5, 75, 20, 10, 0, 6600, 8910.00, True),    # 8,250 x 1.2 x 0.9
    (12187.50, 160000, 5.5, 75, 0, 20, 1500, 6600, 8250.00, True), # a flat: 9,750 - 1,500, exactly enough
    (12187.50, 160000, 5.5, 75, 0, 20, 1501, 6600, 8249.00, False),
    (8250.00, 160000, 5.5, 50, 0, 40, 0, 4400, 4950.00, False),    # needs 5,500
    (8250.00, 160000, 4.0, 50, 0, 40, 0, 3200, 4950.00, True)])    # needs 4,000
def test_interest_cover(db, rent, price, rate, ltv, uplift, voids, charge, interest, net, covered):
    r = rows(db, "SELECT net_rent_gbp, annual_interest_gbp, cover_ratio, highest_rate_pct, meets_cover FROM agg.net_return(?,?,?,?,?,?,?,1.25,6)",
             rent, price, rate, ltv, uplift, voids, charge)[0]
    assert (float(r[0]), float(r[1]), r[4]) == (net, interest, covered)
    assert float(r[2]) == pytest.approx(net / interest, abs=1e-4)
    assert float(r[3]) == pytest.approx(100 * net / (1.25 * ltv / 100 * price), abs=1e-4)  # at this rate, cover is exactly 1.25


@pytest.mark.parametrize("rent, charge, net_yield, passes", [
    (7500.00, 0, 6.0, True),        # a house at 100,000: 7,500 x 0.8 = 6,000
    (7499.99, 0, 5.999992, False),
    (7500.00, 1500, 4.5, False),    # the same rent for a flat: 6,000 - 1,500
    (9375.00, 1500, 6.0, True),     # a flat needs 9,375
    (9374.99, 1500, 5.999992, False)])
def test_net_yield(db, rent, charge, net_yield, passes):
    r = rows(db, "SELECT net_yield_pct, meets_yield FROM agg.net_return(?, 100000, 5.5, 75, 0, 20, ?, 1.25, 6)", rent, charge)[0]
    assert float(r[0]) == pytest.approx(net_yield, abs=1e-4) and r[1] is passes


def test_without_rent_nothing_passes(db):
    assert rows(db, "SELECT net_yield_pct, cover_ratio, meets_yield, meets_cover FROM agg.net_return(NULL, 160000, 5.5, 75, 0, 0, 0, 1.25, 6)") == [(None, None, False, False)]


def test_service_charge_is_for_flats_only(db):
    assert {(r[0], float(r[1])) for r in rows(db, "SELECT DISTINCT property_type_key, service_charge_gbp FROM pbi.screener_default")} == {(1, 0), (2, 0), (3, 0), (4, 1500), (6, 0)}
    assert one(db, "SELECT property_type_name FROM dw.dim_property_type WHERE property_type_key = 4").startswith("Flat")
    # The warning is on every flat row, and says so where prices fell
    flats = rows(db, "SELECT real_growth_pct, warning FROM pbi.screener_default WHERE property_type_key = 4")
    assert all("service charge is one national assumption" in w and ("fell in real terms" in w) == (g is not None and g < 0) for g, w in flats)


# Stamp duty for a buyer who already owns a home

@pytest.mark.parametrize("country, price, non_resident, tax", [
    ("England", 300000, 0, 20000),   # HMRC's own example: 6,250 + 8,750 + 5,000
    ("England", 300000, 1, 26000),   # plus 2% of the whole price
    ("England", 180000, 0, 10100),   # 5% of 125,000 + 7% of 55,000 = 6,250 + 3,850
    ("England", 180000, 1, 13700),   # 7% of 125,000 + 9% of 55,000 = 8,750 + 4,950
    ("Wales", 180000, 0, 9000),      # 5% of 180,000
    ("Wales", 180000, 1, 9000),      # no surcharge in Wales
    ("Wales", 300000, 1, 19950),     # 9,000 + 8.5% of 70,000 + 10% of 50,000
    ("England", 2000000, 0, 253750), # 6,250 + 8,750 + 67,500 + 86,250 + 85,000
    ("England", 40000, 1, 2800), ("England", 39999, 1, 0), ("Wales", 39999, 1, 0)])
def test_stamp_duty(db, country, price, non_resident, tax):
    assert float(one(db, "SELECT tax_gbp FROM agg.stamp_duty(?, ?, ?)", price, country, non_resident)) == tax


def test_england_rates_are_standard_plus_5_plus_2(db):
    """Standard residential rates 0, 2, 5, 10, 12; an additional home adds 5 points, a non-resident 2 more."""
    got = [(float(a), float(b)) for a, b in rows(db, "SELECT additional_home_pct, non_resident_extra_pct FROM pbi.stamp_duty_band WHERE country_name = 'England' ORDER BY band_from_gbp")]
    assert got == [(standard + 5, 2) for standard in (0, 2, 5, 10, 12)]


def test_stamp_duty_bands_have_no_gaps(db):
    for country in ("England", "Wales"):
        bands = rows(db, "SELECT band_from_gbp, band_to_gbp FROM pbi.stamp_duty_band WHERE country_name = ? ORDER BY 1", country)
        assert bands[0][0] == 0 and bands[-1][1] is None and all(a[1] == b[0] for a, b in zip(bands, bands[1:]))
    assert {(r[0], float(r[1])) for r in rows(db, "SELECT DISTINCT country_name, non_resident_extra_pct FROM pbi.stamp_duty_band")} == {("England", 2), ("Wales", 0)}


def test_welsh_authorities_pay_welsh_tax(db):
    got = rows(db, "SELECT g.country_name, s.median_price_gbp, s.stamp_duty_non_resident_gbp, s.stamp_duty_uk_resident_gbp FROM pbi.screener_default s "
                   "JOIN pbi.dim_geography g ON g.geography_key = s.geography_key WHERE s.property_type_key = 6 AND s.median_price_gbp IS NOT NULL")
    wales = [r for r in got if r[0] == "Wales"]
    assert len(wales) == 22 and all(r[2] == r[3] for r in wales)
    assert all(abs(float(r[2] - r[3]) - 0.02 * float(r[1])) < 0.011 for r in got if r[0] == "England")


# Naira

def test_naira_split(db):
    """100,000 to 150,000 pounds while a pound goes from 300 to 1,800 naira: 1.5 x 6 = 9 times in naira."""
    r = rows(db, "SELECT price_multiple, fx_multiple, naira_multiple, ln_price, ln_fx, ln_naira, property_share_pct FROM agg.naira_split(100000, 150000, 300, 1800)")[0]
    assert r[:3] == pytest.approx((1.5, 6, 9))
    assert r[3] + r[4] == pytest.approx(r[5]) and r[5] == pytest.approx(math.log(9))
    assert r[6] == pytest.approx(18.4535, abs=1e-3)  # ln 1.5 / ln 9 = 0.405465 / 2.197225
    # A price fall: the naira multiple is still a gain, but a share would mislead
    loss = rows(db, "SELECT naira_multiple, ln_price, property_share_pct FROM agg.naira_split(100000, 80000, 300, 1800)")[0]
    assert loss[0] == pytest.approx(4.8) and loss[1] < 0 and loss[2] is None


def test_naira_lens_uses_june_2015_and_june_2026(db):
    fx = dict(rows(db, "SELECT month_key, CONVERT(float, ngn_per_unit) FROM pbi.fx_month WHERE currency_code = 'GBP' AND month_key IN (20150601, 20260601)"))
    got = rows(db, "SELECT n.price_then_gbp, n.price_now_gbp, n.naira_multiple, n.price_now_ngn, a.median_price_gbp, b.median_price_gbp FROM pbi.naira_lens n "
                   "JOIN pbi.la_yield a ON a.geography_key = n.geography_key AND a.property_type_key = n.property_type_key AND a.period_key = 20150101 "
                   "JOIN pbi.la_yield b ON b.geography_key = n.geography_key AND b.property_type_key = n.property_type_key AND b.period_key = 20260630 "
                   "WHERE n.naira_multiple IS NOT NULL")
    assert len(got) > 1200
    for then, now, multiple, naira, p2015, p2026 in got:
        assert (then, now) == (p2015, p2026)
        assert multiple == pytest.approx(float(now) / float(then) * fx[20260601] / fx[20150601])
        assert float(naira) == pytest.approx(float(now) * fx[20260601], abs=1)
    assert float(one(db, "SELECT budget_ngn FROM pbi.naira_headline")) == pytest.approx(180000 * fx[20260601], abs=1)


# Prices, rents and yields

def test_rents_and_yields_from_the_files(db):
    con = duck()
    con.execute(f"CREATE TABLE codes AS SELECT source_code, la_code FROM {pq('geography_codes.parquet')} UNION SELECT la_code, la_code FROM {pq('geography_codes.parquet')}")
    want = {}
    for period, first, last in [(y * 10000 + 101, f"{y}-01-01", f"{y}-12-01") for y in range(2015, 2026)] + [(CUTOFF, "2025-07-01", "2026-06-01")]:
        for la, category, rent, n in con.execute(f"""SELECT c.la_code, CASE WHEN dimension = 'property_type' THEN category ELSE 'A' END, sum(rent_per_month_gbp), count(*)
                FROM {pq('pipr_rents.parquet')} JOIN codes c ON c.source_code = area_code
                WHERE (dimension = 'property_type' OR (dimension <> 'bedrooms')) AND month BETWEEN '{first}' AND '{last}' GROUP BY ALL""").fetchall():
            assert n == 12
            want[(la, {"flat": "F"}.get(category, category), period)] = rent
    got = rows(db, """SELECT g.geography_code, p.property_type_code, y.period_key, y.annual_rent_gbp, y.median_price_gbp, y.gross_yield_pct, y.sale_count
        FROM pbi.la_yield y JOIN dw.dim_geography g ON g.geography_key = y.geography_key JOIN dw.dim_property_type p ON p.property_type_key = y.property_type_key""")
    assert len(got) == 318 * 12 * 5
    rents = {r[:3]: int(r[3]) for r in got if r[3] is not None}
    assert rents == want and len({k[0] for k in rents}) == 316
    for _, _, _, rent, price, gross, n in got:
        assert (price is None) == (n < 100)
        assert (gross is None) == (price is None or rent is None)
        if gross is not None:
            assert float(gross) == pytest.approx(100 * float(rent) / float(price), abs=1e-4)


def test_sample_rule(db):
    status = "SELECT sample_status, MIN(sale_count), MAX(sale_count), COUNT(median_price_gbp), COUNT(*) FROM pbi.la_yield GROUP BY sample_status"
    got = {r[0]: r[1:] for r in rows(db, status)}
    assert got["Hidden: too few sales"][1] == 99 and got["Hidden: too few sales"][2] == 0
    assert got["Shown with care: small sample"][:2] == (100, 199) and got["Shown"][0] == 200
    assert all(v[2] == v[3] for k, v in got.items() if not k.startswith("Hidden"))
    # Nothing worked out from a hidden price, in the screener or in naira
    assert one(db, "SELECT COUNT(*) FROM pbi.screener_default WHERE sale_count < 100 AND (passes_all = 1 OR gross_yield_pct IS NOT NULL OR net_yield_pct IS NOT NULL OR cover_ratio IS NOT NULL OR stamp_duty_non_resident_gbp IS NOT NULL)") == 0
    assert one(db, "SELECT COUNT(*) FROM pbi.naira_lens WHERE sample_status LIKE 'Hidden%' AND naira_multiple IS NOT NULL") == 0


def test_sample_rule_is_a_setting(rolled_back):
    run(rolled_back, "UPDATE dw.parameter SET default_value = 150 WHERE parameter_name = 'min_sales_shown'")
    assert one(rolled_back, "SELECT MIN(sale_count) FROM pbi.la_yield WHERE median_price_gbp IS NOT NULL") == 150


def test_real_growth(db):
    """Real growth over any window is one real price over another; for 2015 to June 2026 it matches the screener and the raw figures."""
    cpih = dict(rows(db, "SELECT month_key, CONVERT(float, cpih_index_2015_100) FROM pbi.cpih_month"))
    last12 = sum(v for k, v in cpih.items() if 20250701 <= k <= 20260601) / 12
    got = rows(db, """SELECT s.price_growth_pct, s.real_growth_pct, s.real_growth_per_year_pct, a.median_price_gbp, b.median_price_gbp, a.real_price_gbp, b.real_price_gbp
        FROM pbi.screener_default s JOIN pbi.la_yield a ON a.geography_key = s.geography_key AND a.property_type_key = s.property_type_key AND a.period_key = 20150101
        JOIN pbi.la_yield b ON b.geography_key = s.geography_key AND b.property_type_key = s.property_type_key AND b.period_key = 20260630 WHERE s.real_growth_pct IS NOT NULL""")
    assert len(got) > 1200 and last12 == pytest.approx(140.125)
    for nominal, real, yearly, p0, p1, r0, r1 in got:
        multiple = float(p1) / float(p0) / (last12 / 100)  # ONS average for 2015 is 100
        assert float(nominal) == pytest.approx(100 * (float(p1) / float(p0) - 1), abs=1e-3)
        assert float(real) == pytest.approx(100 * (multiple - 1), abs=1e-3)
        assert float(yearly) == pytest.approx(100 * (multiple ** (1 / 10.5) - 1), abs=1e-3)  # mid-2015 to the start of 2026
        assert float(r1) / float(r0) == pytest.approx(multiple, abs=1e-5) and r1 == p1


SCREEN = "agg.screen(?,?,?,?,?,1.25,?,?,2015)"
AGREED = {"rate": 5.5, "uplift": 0, "voids": 20, "charge": 1500, "ltv": 75, "budget": 180000, "threshold": 6}


def passing(c, rule: str = "passes_all = 1", **change) -> int:
    """Local authorities where at least one single home type meets the rule."""
    return one(c, f"SELECT COUNT(DISTINCT geography_key) FROM {SCREEN} WHERE property_type_key <> 6 AND {rule}", *{**AGREED, **change}.values())


def test_screens(db):
    """Each screen worked out again in Python from prices, rents and CPIH, at the defaults and at other settings."""
    start = dict(((r[0], r[1]), r[2]) for r in rows(db, "SELECT geography_key, property_type_key, median_price_gbp FROM pbi.la_yield WHERE period_key = 20150101"))
    for change in ({}, {"rate": 6.5, "uplift": 10, "voids": 10, "charge": 1000, "ltv": 60, "budget": 250000, "threshold": 5}, {"voids": 0, "charge": 0}):
        k = {**AGREED, **change}
        got = rows(db, "SELECT geography_key, property_type_key, median_price_gbp, annual_rent_gbp, has_data, within_budget, meets_yield, meets_cover, meets_growth, passes_all "
                       f"FROM {SCREEN}", *k.values())
        assert len(got) == 318 * 5
        areas = set()
        for area, kind, price, rent, *flags in got:
            if price is None or rent is None:
                assert flags[0] == 0 and flags[5] is False
                continue
            price, first = float(price), start[(area, kind)]
            net = float(rent) * (1 + k["uplift"] / 100) * (1 - k["voids"] / 100) - (k["charge"] if kind == 4 else 0)
            want = [1, int(price <= k["budget"]), int(100 * net / price >= k["threshold"] - 1e-9), int(net >= 1.25 * k["ltv"] / 100 * price * k["rate"] / 100 - 1e-6),
                    int(first is not None and price / float(first) > 1.40125)]  # CPIH: 140.125 against 100 in 2015
            assert flags == [*want, all(want)]
            if all(want) and kind != 6:
                areas.add(area)
        assert len(areas) == passing(db, **change)


def test_one_home_type_must_pass_everything(db):
    """With voids and charges at 0, some areas meet every screen only by mixing home types. They are not counted."""
    each = " INTERSECT ".join(f"SELECT geography_key FROM {SCREEN} WHERE property_type_key <> 6 AND has_data = 1 AND {f} = 1"
                              for f in ("within_budget", "meets_yield", "meets_cover", "meets_growth"))
    loose = {**AGREED, "voids": 0, "charge": 0}
    mixed = len(rows(db, each, *(list(loose.values()) * 4)))
    assert mixed > passing(db, voids=0, charge=0) > 0


def test_headline_view(db):
    got = rows(db, "SELECT local_authorities, passing, passing_budget_includes_duty, passing_without_growth_screen, passing_without_yield_screen FROM pbi.headline_default")
    others = "has_data * within_budget * meets_cover"
    assert got == [(318, passing(db), passing(db, "passes_all = 1 AND within_budget_with_duty = 1"), passing(db, f"{others} * meets_yield = 1"), passing(db, f"{others} * meets_growth = 1"))]


def test_headline_leaves_out_all_types(rolled_back):
    """Settings under which 'all types' rows pass: the headline still counts single home types only."""
    c = rolled_back
    run(c, "UPDATE dw.parameter SET default_value = 3 WHERE parameter_name = 'net_yield_threshold_pct'; UPDATE dw.parameter SET default_value = 3 WHERE parameter_name = 'mortgage_rate_pct'")
    single, all_types = rows(c, "SELECT COUNT(DISTINCT IIF(property_type_key <> 6, geography_key, NULL)), COUNT(DISTINCT IIF(property_type_key = 6, geography_key, NULL)) FROM pbi.screener_default WHERE passes_all = 1")[0]
    assert all_types > 0 and one(c, "SELECT passing FROM pbi.headline_default") == single


def test_interest_cover_only_matters_above_6_4(db):
    """6% / (1.25 x 75%) = 6.4%: up to that rate, every home type that meets the yield screen also meets cover."""
    lost = f"SELECT COUNT(*) FROM {SCREEN} WHERE meets_yield = 1 AND meets_cover = 0"
    assert [one(db, lost, *{**AGREED, "rate": r}.values()) for r in (5.5, 6.4)] == [0, 0]
    assert one(db, lost, *{**AGREED, "rate": 7}.values()) > 0
    assert rows(db, "SELECT meets_yield, meets_cover FROM agg.net_return(7500, 100000, 6.4, 75, 0, 20, 0, 1.25, 6)") == [(True, True)]
    assert rows(db, "SELECT meets_yield, meets_cover FROM agg.net_return(7500, 100000, 6.41, 75, 0, 20, 0, 1.25, 6)") == [(True, False)]


LEVER = {"voids_management_pct": "voids", "net_yield_threshold_pct": "threshold", "rent_uplift_pct": "uplift", "mortgage_rate_pct": "rate", "budget_gbp": "budget",
         "service_charge_flat_gbp": "charge"}


def test_break_even_values(db):
    """Each value lets the first (or fifth) authority pass, and 0.01 beyond it does not."""
    got = {r[0]: r[1:] for r in rows(db, "SELECT parameter_name, first_area_value, fifth_area_value FROM pbi.break_even_default")}
    assert set(got) == set(LEVER)
    for name, values in got.items():
        beyond = -0.01 if name == "rent_uplift_pct" else 0.01
        for areas, value in zip((1, 5), values):
            if value is not None:
                assert passing(db, **{LEVER[name]: float(value)}) >= areas > passing(db, **{LEVER[name]: float(value) + beyond}), (name, areas)
    # No mortgage rate and no budget is enough, alone or together
    assert got["mortgage_rate_pct"] == got["budget_gbp"] == (None, None)
    assert [passing(db, **k) for k in ({"rate": 0.01}, {"budget": 1e8}, {"rate": 0.01, "budget": 1e8})] == [0, 0, 0]


def test_break_even_by_hand(db):
    """Mansfield terraced: 6% of 125,500 is 7,530; yearly rent is 9,230. Voids 1 - 7,530 / 9,230; uplift 7,530 / 7,384 - 1; yield 7,384 / 125,500."""
    got = {r[0]: float(r[1]) for r in rows(db, "SELECT b.parameter_name, b.break_even FROM agg.break_even b JOIN dw.dim_geography g ON g.geography_key = b.geography_key "
                                               "WHERE g.geography_name = 'Mansfield' AND b.property_type_key = 3")}
    assert got == pytest.approx({"voids_management_pct": 18.4182, "rent_uplift_pct": 1.9772, "net_yield_threshold_pct": 5.8837}, abs=1e-4)


def test_two_settings_together(db):
    assert (passing(db, voids=19, uplift=1), passing(db, voids=19), passing(db, uplift=1)) == (1, 0, 0)


def test_near_misses(db):
    """Ranked by gap, and each one passes everything except the yield."""
    got = rows(db, "SELECT n.miss_rank, n.net_yield_pct, n.gap_to_pass_pp, s.meets_yield, s.has_data * s.within_budget * s.meets_cover * s.meets_growth FROM pbi.near_miss_default n "
                   "JOIN pbi.screener_default s ON s.geography_key = n.geography_key AND s.property_type_key = n.property_type_key ORDER BY n.miss_rank")
    assert [r[0] for r in got] == list(range(1, len(got) + 1)) and all(r[3:] == (0, 1) and r[1] + r[2] == 6 for r in got)
    assert [r[2] for r in got] == sorted(r[2] for r in got) and len({r[0] for r in got}) == passing(db, "has_data * within_budget * meets_cover * meets_growth = 1")


def test_lower_quartile(db):
    """Run with the median, the script gives the screener's own prices and flags; the report quotes the lower-quartile counts."""
    cases = lower_quartile.run_all()
    own = {(r[0], r[1]): (float(r[2]), r[3]) for r in rows(db, "SELECT g.geography_name, s.property_type_key, s.median_price_gbp, s.passes_all FROM pbi.screener_default s "
           "JOIN dw.dim_geography g ON g.geography_key = s.geography_key WHERE s.property_type_key <> 6 AND s.has_data = 1")}
    assert {(r["area"], r["type"]): (r["price"], r["passes"]) for r in cases["median"]} == own
    text = (ROOT / "docs" / "phase5a_result.md").read_text(encoding="utf-8")
    for label, case in (("Median price (default)", "median"), ("Lower-quartile price, rent cut by the same share", "scaled"), ("Lower-quartile price, average rent kept", "full")):
        counts = [len({r["area"] for r in cases[case] if all(r[k] for k in keys)}) for keys in (("passes",), ("budget", "yield", "cover"))]
        assert f"| {label} | **{counts[0]}** | {counts[1]} |" in text


def test_cash_needed(db):
    """Deposit plus stamp duty for every area, and whether the budget would cover price plus duty."""
    got = rows(db, "SELECT median_price_gbp, stamp_duty_non_resident_gbp, deposit_gbp, cash_needed_non_resident_gbp, within_budget_with_duty FROM pbi.screener_default WHERE median_price_gbp IS NOT NULL")
    assert len(got) > 1200
    for price, duty, deposit, cash, fits in got:
        assert float(deposit) == pytest.approx(0.25 * float(price), abs=0.01) and cash == deposit + duty and fits == (price + duty <= 180000)


def test_defaults_are_the_agreed_ones(db):
    assert {r[0]: float(r[1]) for r in rows(db, "SELECT parameter_name, default_value FROM pbi.parameter")} == {
        "mortgage_rate_pct": 5.5, "icr_required": 1.25, "ltv_pct": 75, "rent_uplift_pct": 0, "voids_management_pct": 20, "service_charge_flat_gbp": 1500, "budget_gbp": 180000,
        "net_yield_threshold_pct": 6, "min_sales_shown": 100, "min_sales_unflagged": 200}
    settings = json.loads((ROOT / "docs" / "dashboard_settings.json").read_text(encoding="utf-8"))
    assert settings["cutoff_date"] == "2026-06-30" and settings["service_charge_source"]["url"].startswith("https://www.gov.uk/")
    assert "gov.wales" in one(db, "SELECT MAX(confirmation) FROM pbi.stamp_duty_band WHERE country_name = 'Wales'")


# The cut-off

def test_no_dashboard_view_goes_past_the_cutoff(db):
    """Every date or period column of every pbi view, except those that are allowed later dates."""
    columns = rows(db, "SELECT v.name, c.name, TYPE_NAME(c.user_type_id) FROM sys.views v JOIN sys.columns c ON c.object_id = v.object_id WHERE SCHEMA_NAME(v.schema_id) = 'pbi' "
                       "AND (c.name LIKE '%month_key' OR c.name IN ('period_key', 'month_start', 'first_month', 'last_day', 'purchase_month'))")
    late = {view for view, column, kind in columns
            if one(db, f"SELECT MAX({'CONVERT(int, CONVERT(char(8), ' + column + ', 112))' if kind == 'date' else column}) FROM pbi.{view}") > CUTOFF}
    assert late == PAST_CUTOFF and len({v for v, _, _ in columns}) >= 14
    assert one(db, "SELECT MAX(year_number) FROM pbi.sales_year") == 2025 and one(db, "SELECT MAX(year_ending_sept) FROM pbi.affordability") == 2025
    assert [r[0] for r in rows(db, "SELECT period_label FROM pbi.dim_period ORDER BY sort_order")] == [*map(str, range(2015, 2026)), "12 months to Jun 2026"]


def test_one_date_moves_every_view(rolled_back):
    run(rolled_back, "UPDATE dw.report_window SET cutoff_date = '2026-03-31'")
    for view in ("dim_month", "sales_la_month", "sales_region_month", "rent_pipr", "fx_month", "cpih_month", "naira_headline"):
        assert one(rolled_back, f"SELECT MAX(month_key) FROM pbi.{view}") == 20260301, view


def test_lagos_is_one_labelled_card(db):
    """No other pbi view holds a Lagos figure, a Lagos area or a Lagos yield."""
    assert rows(db, "SELECT label, areas, first_month_key, last_month_key FROM pbi.lagos_card") == [
        ("Asking prices, 3-month snapshot, 12 areas, not comparable", 12, 20260901, 20261101)]
    assert one(db, "SELECT COUNT(*) FROM pbi.dim_geography WHERE geography_code LIKE 'NG-%'") == 0
    text = dict(rows(db, "SELECT v.name, LOWER(m.definition) FROM sys.views v JOIN sys.sql_modules m ON m.object_id = v.object_id WHERE SCHEMA_NAME(v.schema_id) = 'pbi'"))
    assert {n for n, t in text.items() if "npc_lagos" in t or "lagos_yield" in t} == {"lagos_card", "data_as_of"}


def test_headlines_in_the_report(db):
    """The main figures and the whole settings table in docs/phase5a_result.md."""
    text = (ROOT / "docs" / "phase5a_result.md").read_text(encoding="utf-8")
    assert f"{passing(db)} of 318 England & Wales local authorities.**" in text
    assert one(db, "SELECT headline_text FROM pbi.naira_headline") in text and one(db, "SELECT label FROM pbi.naira_headline") == "Exchange-rate effect, not a real return"
    misses = rows(db, "SELECT TOP 5 n.miss_rank, g.geography_name, CONVERT(float, n.net_yield_pct), CONVERT(float, n.gap_to_pass_pp) FROM pbi.near_miss_default n "
                      "JOIN dw.dim_geography g ON g.geography_key = n.geography_key ORDER BY n.miss_rank")
    # The closest is looked for among areas with real price growth, at every price and without the cover screen
    area, kind, best = rows(db, "SELECT TOP 1 g.geography_name, LOWER(t.property_type_name), CONVERT(float, s.net_yield_pct) FROM pbi.screener_default s JOIN dw.dim_geography g ON g.geography_key = s.geography_key "
                                "JOIN dw.dim_property_type t ON t.property_type_key = s.property_type_key WHERE s.property_type_key <> 6 AND s.has_data * s.meets_growth = 1 ORDER BY s.net_yield_pct DESC")[0]
    headline = "On realistic costs, no median-priced home pairs a 6% net yield with real price growth"
    detail = (f"318 local authorities, 2015 to Jun 2026. Four North East areas clear 6% but lost value in real terms. The closest with real growth is {area} {kind} at {best:.2f}%. Buying below the median brings back 2 to 34 areas. "
              "Use the Screener sliders to test each assumption.")
    assert best < 6 and passing(db) == 0
    note = text.split("### How the defaults were set\n\n")[1].split("\n")[0]
    assert note.startswith("The defaults were not set in advance.")
    readme, power_bi, requirements = ((ROOT / f).read_text(encoding="utf-8") for f in ("README.md", "docs/power_bi_notes.md", "docs/requirements.md"))
    assert all(headline in t and detail in t for t in (text, power_bi, requirements)) and headline in readme
    # The README tells the same story in the first person
    assert note.replace("A first run (commit", "A first run on gross yield (commit").replace("we replaced", "I replaced") in readme
    for rank, area, net, gap in misses:
        assert f"| {rank} | {area} | {net:.2f}% | **{gap:.2f}pp** |" in text
    for name, first, fifth in rows(db, "SELECT parameter_name, first_area_value, fifth_area_value FROM pbi.break_even_default WHERE first_area_value IS NOT NULL"):
        if name != "service_charge_flat_gbp":
            label = {"voids_management_pct": "Voids and management", "net_yield_threshold_pct": "Net yield threshold", "rent_uplift_pct": "New-let rent uplift"}[name]
            row = next(line for line in text.splitlines() if line.startswith(f"| {label} | ") and "**" in line)
            assert f"**{first}%**" in row and row.endswith(f"| {fifth}% |")
    assert "| **Authorities passing** | " + " | ".join(str(passing(db, uplift=u)) for u in range(11)) + " |" in text
    changes = {
        "**Defaults**": {}, "Voids and management 15%": {"voids": 15}, "Voids and management 10%": {"voids": 10}, "Voids and management 0%": {"voids": 0},
        "Voids and management 0%, no service charge": {"voids": 0, "charge": 0},
        "Service charge £0": {"charge": 0}, "Service charge £1,857 (the mean)": {"charge": 1857}, "Net yield 5.5%": {"threshold": 5.5}, "Net yield 5%": {"threshold": 5},
        "Net yield 4.5%": {"threshold": 4.5}, "New-let rent uplift 10%": {"uplift": 10}, "Voids and management 19%, new-let rent uplift 1%": {"voids": 19, "uplift": 1}, "Budget £250,000": {"budget": 250000},
        "Mortgage rate 4.5%": {"rate": 4.5}, "Mortgage rate 6.5%": {"rate": 6.5}, "Mortgage rate 7%": {"rate": 7}, "Net yield 5%, mortgage rate 5%": {"threshold": 5, "rate": 5}}
    for label, change in changes.items():
        every, duty = passing(db, **change), passing(db, "passes_all = 1 AND within_budget_with_duty = 1", **change)
        no_growth = passing(db, "has_data * within_budget * meets_yield * meets_cover = 1", **change)
        row = next(line for line in text.splitlines() if line.startswith(f"| {label} |"))
        assert [int(x.strip(" *")) for x in row.split("|")[2:5]] == [every, duty, no_growth], label


def test_stored_screener_inputs_are_up_to_date(db):
    """agg.la_period_input must hold exactly what the sales summary and the rents give now. If this fails, run EXEC etl.refresh_window."""
    now = """SELECT p.period_key, g.geography_key, t.k, ISNULL(s.sale_count, 0), s.median_price_gbp,
            (SELECT IIF(COUNT(*) = 12, SUM(f.rent_per_month_gbp), NULL) FROM dw.fact_rent_pipr f WHERE f.geography_key = g.geography_key AND f.property_type_key = t.k AND f.bedrooms = 'all'
             AND f.date_key / 100 BETWEEN YEAR(p.first_month) * 100 + MONTH(p.first_month) AND YEAR(p.last_month) * 100 + MONTH(p.last_month))
        FROM agg.report_period p JOIN dw.dim_geography g ON g.geography_level = 'local authority' CROSS JOIN (VALUES (1), (2), (3), (4), (6)) t(k)
        LEFT JOIN agg.sale_summary s ON s.period_type = p.period_type AND s.period_key = p.period_key AND s.geography_key = g.geography_key AND s.property_type_key = t.k AND s.build_type = 'A'"""
    stored = rows(db, "SELECT period_key, geography_key, property_type_key, sale_count, median_price_gbp, annual_rent_gbp FROM agg.la_period_input")
    assert len(stored) == 19080 and set(stored) == set(rows(db, now))
