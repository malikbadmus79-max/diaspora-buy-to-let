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


# Interest cover: rent x (1 + uplift) x (1 - voids) >= 1.25 x LTV x price x rate

@pytest.mark.parametrize("rent, price, rate, ltv, uplift, voids, interest, used, passes", [
    # 75% of 160,000 = 120,000; at 5.5% the interest is 6,600; 1.25 times that is 8,250
    (8250.00, 160000, 5.5, 75, 0, 0, 6600, 8250.00, True),     # exactly enough
    (8249.99, 160000, 5.5, 75, 0, 0, 6600, 8249.99, False),    # one penny short
    (8250.00, 160000, 5.5, 75, 0, 10, 6600, 7425.00, False),   # 10% off for voids and management: net rent decides
    (8250.00, 160000, 5.5, 75, 20, 10, 6600, 8910.00, True),   # 8,250 x 1.2 x 0.9
    (8250.00, 160000, 5.5, 50, 0, 40, 4400, 4950.00, False),   # needs 5,500
    (8250.00, 160000, 4.0, 50, 0, 40, 3200, 4950.00, True)])   # needs 4,000
def test_interest_cover(db, rent, price, rate, ltv, uplift, voids, interest, used, passes):
    r = rows(db, "SELECT rent_used_gbp, annual_interest_gbp, cover_ratio, highest_rate_pct, passes FROM agg.interest_cover(?,?,?,?,?,?,1.25)",
             rent, price, rate, ltv, uplift, voids)[0]
    assert (float(r[0]), float(r[1]), r[4]) == (used, interest, passes)
    assert float(r[2]) == pytest.approx(used / interest, abs=1e-4)
    assert float(r[3]) == pytest.approx(100 * used / (1.25 * ltv / 100 * price), abs=1e-4)  # at this rate, cover is exactly 1.25


def test_interest_cover_without_rent_does_not_pass(db):
    assert rows(db, "SELECT cover_ratio, passes FROM agg.interest_cover(NULL, 160000, 5.5, 75, 0, 0, 1.25)") == [(None, False)]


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
    assert one(db, "SELECT COUNT(*) FROM pbi.screener_default WHERE sale_count < 100 AND (passes_all = 1 OR gross_yield_pct IS NOT NULL OR cover_ratio IS NOT NULL OR stamp_duty_non_resident_gbp IS NOT NULL)") == 0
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


def test_screens(db):
    """Each screen worked out again in Python, at the defaults and at other settings."""
    for rate, uplift, voids, ltv, budget, threshold in ((5.5, 0, 0, 75, 180000, 6), (6.5, 10, 20, 60, 250000, 5)):
        got = rows(db, "SELECT median_price_gbp, annual_rent_gbp, has_data, within_budget, meets_yield, meets_cover, passes_all FROM agg.screen(?,?,?,?,1.25,?,?,2015)",
                   rate, uplift, voids, ltv, budget, threshold)
        assert len(got) == 318 * 5
        for price, rent, *flags in got:
            if price is None or rent is None:
                assert flags[0] == 0 and flags[4] is False
                continue
            price, rent = float(price), float(rent) * (1 + uplift / 100)
            want = [1, int(price <= budget), int(100 * rent / price >= threshold - 1e-9), int(rent * (1 - voids / 100) >= 1.25 * ltv / 100 * price * rate / 100 - 1e-6)]
            assert flags == [*want, all(want)]


def test_defaults_are_the_agreed_ones(db):
    assert {r[0]: float(r[1]) for r in rows(db, "SELECT parameter_name, default_value FROM pbi.parameter")} == {
        "mortgage_rate_pct": 5.5, "icr_required": 1.25, "ltv_pct": 75, "rent_uplift_pct": 0, "voids_management_pct": 0, "budget_gbp": 180000,
        "yield_threshold_pct": 6, "min_sales_shown": 100, "min_sales_unflagged": 200}
    assert json.loads((ROOT / "docs" / "dashboard_settings.json").read_text(encoding="utf-8"))["cutoff_date"] == "2026-06-30"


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
    """The main figures quoted in docs/phase5a_result.md."""
    text = (ROOT / "docs" / "phase5a_result.md").read_text(encoding="utf-8")
    areas = one(db, "SELECT COUNT(DISTINCT geography_key) FROM pbi.screener_default WHERE passes_all = 1 AND property_type_key <> 6")
    all_types = one(db, "SELECT COUNT(*) FROM pbi.screener_default WHERE passes_all = 1 AND property_type_key = 6")
    grew = one(db, "SELECT COUNT(DISTINCT geography_key) FROM pbi.screener_default WHERE passes_all = 1 AND property_type_key <> 6 AND real_growth_pct > 0")
    assert f"**{areas} of 318**" in text and f"**{all_types} of 318**" in text and f"**{grew} of 318**" in text
