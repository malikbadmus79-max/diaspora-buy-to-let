"""Phase 2 checks on the ingested files. Tests are skipped when the local data has not been built."""
import csv
import sys
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
sys.path.insert(0, str(ROOT / "src"))
import ingest_npc
from ingest_fx import monthly_medians

PHASE0_ROWS = {2015: 1011807, 2016: 1046907, 2017: 1067701, 2018: 1037678, 2019: 1012324, 2020: 898370, 2021: 1282325,
               2022: 1077653, 2023: 862007, 2024: 932974, 2025: 1004363, 2026: 532834}
REGIONS = {f"E1200000{i}" for i in range(1, 10)} | {"W92000004"}


def months(first: str, last: str) -> set[date]:
    return {d.date() for d in pd.date_range(first, last, freq="MS")}


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect()
    c.execute("SET memory_limit='1GB'; SET threads=2; SET preserve_insertion_order=false")
    c.execute(f"SET temp_directory='{(INTERIM / 'duckdb_tmp').as_posix()}'")
    return c


def path(name: str) -> str:
    if not (INTERIM / name).exists():
        pytest.skip(f"{name} not built")
    return f"'{(INTERIM / name).as_posix()}'"


# Price Paid

def test_price_paid_rows_match_phase0(con):
    rows = con.execute(f"SELECT file_year, count(*) FROM {path('price_paid.parquet')} GROUP BY 1").fetchall()
    assert dict(rows) == PHASE0_ROWS


def test_price_paid_no_duplicate_ids(con):
    assert con.execute(f"SELECT count(*) - count(DISTINCT transaction_id) FROM {path('price_paid.parquet')}"
                       ).fetchone() == (0,)


def test_price_paid_has_no_address_fields(con):
    cols = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {path('price_paid.parquet')}").fetchall()}
    assert not cols & {"postcode", "paon", "saon", "street", "locality", "town", "district", "county"}


def test_category_a_sales_have_la_and_region(con):
    total, no_la, no_la_with_postcode, blank = con.execute(f"""SELECT count(*), count(*) FILTER (la_code = 'UNKNOWN'),
        count(*) FILTER (la_code = 'UNKNOWN' AND has_postcode),
        count(*) FILTER (la_code IS NULL OR region_code IS NULL OR (la_code = 'UNKNOWN') <> (region_code = 'UNKNOWN'))
        FROM {path('price_paid.parquet')} WHERE is_category_a AND file_year <= 2025""").fetchone()
    print(f"category A 2015-2025 without an authority: {no_la:,} of {total:,} ({100 * no_la / total:.3f}%), "
          f"of which {no_la_with_postcode:,} have a postcode")
    assert no_la / total < 0.002  # nearly all of these have no postcode in the source, so they cannot be placed
    assert no_la_with_postcode / total < 0.0001
    assert blank == 0  # unplaced sales are 'UNKNOWN', never blank


def test_price_paid_codes(con):
    las, regions = con.execute(f"SELECT count(DISTINCT la_code), list(DISTINCT region_code) "
                               f"FROM {path('price_paid.parquet')}").fetchone()
    assert las == 318 + 1
    assert set(regions) == REGIONS | {"UNKNOWN"}


def test_monthly_update_is_reflected(con):
    """Record status as tested in Phase 0c: added and changed rows present, deleted rows gone, all stored as A."""
    from ppd_schema import read_csv_sql
    update = ROOT / "data" / "raw" / "ppd" / "pp-monthly-update-new-version.csv"
    if not update.exists():
        pytest.skip("monthly update not downloaded")
    p = path("price_paid.parquet")
    rows = con.execute(f"""SELECT m.record_status, count(*), count(p.transaction_id) FROM
        (SELECT CAST(trim(transaction_id, '{{}}') AS UUID) AS transaction_id, record_status, transfer_date
         FROM {read_csv_sql([update.as_posix()])}) m LEFT JOIN {p} p USING (transaction_id)
        WHERE m.transfer_date >= '2015-01-01' GROUP BY 1""").fetchall()
    found = {s: (n, k) for s, n, k in rows}
    assert found["A"][0] == found["A"][1] and found["C"][0] == found["C"][1] and found["D"][1] == 0
    assert con.execute(f"SELECT count(*) FROM {p} WHERE record_status <> 'A'").fetchone() == (0,)


# Official statistics

def test_pipr_months_complete(con):
    rows = con.execute(f"""SELECT area_code, dimension, category, list(DISTINCT month), count(*),
        count(rent_per_month_gbp) FROM {path('pipr_rents.parquet')} GROUP BY 1, 2, 3""").fetchall()
    assert len(rows) == 327 * 9
    want = months("2015-01-01", "2026-11-01")
    assert all(set(m) == want and n == len(want) for _, _, _, m, n, _ in rows)
    # Every region and authority has an overall rent for every month
    assert all(k == len(want) for _, d, _, _, _, k in rows if d == "all")


def test_uk_hpi_months_complete(con):
    rows = con.execute(f"""SELECT area_code, property_type, list(DISTINCT month), count(*), count(average_price_gbp),
        count(release_date) FROM {path('uk_hpi.parquet')} GROUP BY 1, 2""").fetchall()
    assert {r[0] for r in rows} == REGIONS | {"E92000001", "K04000001"}
    want = months("2015-01-01", "2026-10-01")
    assert len(rows) == 12 * 5
    assert all(set(m) == want and n == k == d == len(want) for _, _, m, n, k, d in rows)


def test_cpih_complete(con):
    rows = con.execute(f"SELECT frequency, period_start FROM {path('cpih.parquet')} WHERE cpih_index_2015_100 > 0").fetchall()
    assert months("2015-01-01", "2026-11-01") <= {d for f, d in rows if f == "monthly"}
    assert {date(y, 1, 1) for y in range(2015, 2026)} <= {d for f, d in rows if f == "annual"}


def test_fx_medians_every_month(con):
    rows = con.execute(f"SELECT currency, month, ngn_per_unit, days, is_part_month FROM {path('fx_monthly.parquet')}").fetchall()
    for currency in ("GBP", "USD"):
        have = {m: (r, d, part) for c, m, r, d, part in rows if c == currency}
        for m in months("2015-01-01", "2026-11-01"):
            rate, days, part = have[m]
            assert rate > 0 and days >= 10 and not part, (currency, m, days)


def test_fx_latest_entry_wins_on_repeated_days():
    df = pd.DataFrame({"id": [2, 1, 3], "currency": ["US DOLLAR"] * 3, "centralrate": ["200", "100", "300"],
                       "ratedate": ["2026-01-05", "2026-01-05", "2026-01-06"]})
    out = monthly_medians(df).iloc[0]
    assert (out["ngn_per_unit"], out["days"]) == (250, 2)


def test_own_medians_match_ons(con):
    """Category A medians for years ending September against ONS Table 5a, for a fixed sample of 40 authorities."""
    p, e = path("price_paid.parquet"), path("house_price_earnings.parquet")
    codes = [r[0] for r in con.execute(f"SELECT DISTINCT area_code FROM {e} WHERE area_level = 'local authority' "
                                       "ORDER BY 1").fetchall()][::8]
    assert len(codes) == 40
    gaps = []
    for year in range(2016, 2025):
        gaps += con.execute(f"""SELECT o.area_code, {year}, abs(m.price / o.median_price_gbp - 1) FROM (SELECT la_code,
            median(price) price FROM {p} WHERE is_category_a AND property_type <> 'O' AND list_contains(?, la_code)
            AND transfer_date >= '{year - 1}-10-01' AND transfer_date < '{year}-10-01' GROUP BY 1) m
            JOIN {e} o ON o.area_code = m.la_code AND o.year = {year}""", [codes]).fetchall()
    assert len(gaps) == 40 * 9
    values = pd.Series([g[2] for g in gaps])
    print(f"gap to ONS: median {100 * values.median():.3f}%, 95th percentile {100 * values.quantile(.95):.2f}%, "
          f"largest {100 * values.max():.2f}%")
    assert values.median() < 0.001 and values.quantile(.95) < 0.015


# Lagos

@pytest.fixture(scope="module")
def npc():
    path("npc_lagos.csv")
    with (INTERIM / "npc_lagos.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_npc_rows_have_source_and_count(npc):
    assert npc
    for r in npc:
        assert r["source_url"].startswith("https://nigeriapropertycentre.com/market-trends/average-prices/for-")
        assert "/lagos" in r["source_url"] and r["date_accessed"]
        assert int(r["listing_count"]) > 0 and int(r["value_ngn"]) > 0


def test_npc_months_and_keys(npc):
    assert {r["month"] for r in npc} == {"2026-09", "2026-10", "2026-11"}
    keys = [(r["month"], r["area_slug"], r["home_type"], r["bedrooms"], r["measure"]) for r in npc]
    assert len(keys) == len(set(keys))


def test_npc_minimums_are_flags(npc):
    for r in npc:
        count, pooled = int(r["listing_count"]), r["is_three_month_figure"] == "True"
        assert r["meets_min_20"] == str(count >= 20 and not pooled)
        assert r["meets_min_100"] == str(count >= 100 and not pooled)


def test_npc_rebuilt_months_are_flagged(npc):
    assert all(r["rebuilt_from_archive"] == str(r["month"] in ("2026-09", "2026-10")) for r in npc)
    assert all(("Reconstructed" in r["npc_label"]) == (r["rebuilt_from_archive"] == "True") for r in npc)


def test_lagos_yields(npc):
    import lagos_yields
    y = lagos_yields.yields(npc)
    assert len(y) == 66 and len({r["area_slug"] for r in y} - {"lagos"}) == 12
    assert {r["home_type"] for r in y} == {"flat", "house"} and all(r["min_listings"] >= 100 for r in y)
    lekki = next(r for r in y if (r["area_slug"], r["home_type"], r["bedrooms"]) == ("lekki", "flat", "2"))
    v = {(r["measure"], r["month"]): int(r["value_ngn"]) for r in npc
         if (r["area_slug"], r["home_type"], r["bedrooms"]) == ("lekki", "flat", "2")}
    rent, price = ([v[m, f"2026-{n}"] for n in ("09", "10", "11")] for m in ("asking_rent_per_year", "asking_price"))
    assert lekki["yield_nov_pct"] == pytest.approx(100 * rent[2] / price[2])
    assert lekki["yield_avg_pct"] == pytest.approx(100 * sum(rent) / sum(price))


def test_npc_value_inside_typical_range(npc):
    assert all(int(r["range_low_ngn"]) <= int(r["value_ngn"]) <= int(r["range_high_ngn"]) for r in npc)


def test_npc_parsers():
    assert ingest_npc.naira("₦1,678.8M") == 1678800000
    assert ingest_npc.naira("₦744.5K") == 744500
    assert ingest_npc.naira("—") is None
    page = ('Month by month<table><tr><th scope="col">Month</th><th>Figure</th><th>Listings</th></tr>'
            '<tr data-release-anchor="release-2026-11" class="x"><td>November 2026</td><td>₦5M</td><td>1,234</td></tr></table>')
    assert ingest_npc.parse_months(page) == [{"month": "2026-11", "Figure": "₦5M", "Listings": "1,234"}]


def test_npc_links_keep_cells_that_may_have_earlier_figures():
    base = ingest_npc.BASE + "for-rent/flats-apartments/lagos/agege"
    page = (f'<a href="{base}?bedrooms=1"><span>1 bedroom</span> <span>₦2M</span></a>'
            f'<a href="{base}?bedrooms=4"><span>4 bedrooms</span> Not enough listings for November 2026 <span>—</span></a>'
            f'<a href="{base}?bedrooms=5"><span>5 bedrooms</span> <span>—</span></a>')
    assert [x[-1] for x in ingest_npc.parse_links(page, "for-rent")] == ["1", "4"]


def test_no_page_html_or_listing_text_saved(npc, capsys):
    import check_npc
    assert check_npc.nothing_saved()


# Vintage log

def test_vintage_log_is_complete():
    with (ROOT / "docs" / "data_vintage.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    keys = [(r["dataset"], r["source_file"]) for r in rows]
    assert len(keys) == len(set(keys))
    assert len({r["dataset"] for r in rows}) == 9 and len(rows) == 24
    for r in rows:
        assert r["source_url"].startswith("http") and len(r["sha256"]) == 64
        assert int(r["rows"]) > 0 and r["pull_date"] and r["provisional"]


def test_missing_monthly_update_is_skipped_with_a_message(tmp_path, monkeypatch, capsys):
    """A fresh copy of the project has the log of monthly updates, but not the files."""
    import monthly_updates as m
    monkeypatch.setattr(m, "one", lambda *a: None)  # no warehouse yet
    path = tmp_path / "update.csv"
    path.write_text("x\n", encoding="utf-8")
    update = m.archive(path, "2026-10", "2026-11-27", tmp_path / "kept")
    m.record(update, tmp_path / "log.csv")
    check = lambda month: m.checked_updates(None, month, tmp_path / "log.csv")
    assert check("2026-10-01") == [update] and capsys.readouterr().out == ""
    Path(update["archive"]).write_text("changed\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="has changed"):
        check("2026-10-01")
    Path(update["archive"]).unlink()
    assert check("2026-10-01") == []
    said = capsys.readouterr().out
    assert "monthly update 2026-10 skipped" in said and "already include it" in said
    with pytest.raises(SystemExit, match="yearly files stop at 2026-09"):  # newer sales would be lost, so this must not be skipped
        check("2026-09-01")
