"""Phase 3 checks: the SQL Server warehouse against the ingested files. Skipped without SQL Server or the data.

Every test that changes sales runs inside a transaction that is rolled back, so the warehouse is left as it was.
"""
import csv
import re
import sys
import uuid
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
pyodbc = pytest.importorskip("pyodbc")
from ingest_common import INTERIM
from warehouse import MONTHLY, connect, duck, one, pq, run, stage_monthly

FACT = "dw.fact_sale"
KEYS = "date_key, geography_key, property_type_key, tenure_newbuild_key, price_gbp"
MERGE = "EXEC etl.merge_sales_monthly '2026-10-01', ?, ?, '2026-11-27', '2026-12-24', ?"


@pytest.fixture(scope="module")
def db():
    if not (INTERIM / "price_paid.parquet").exists():
        pytest.skip("price_paid.parquet not built")
    try:
        c = connect()
    except pyodbc.Error:
        pytest.skip("SQL Server or uk_lagos not available")
    if one(c, "SELECT OBJECT_ID('pbi.sales_la_month')") is None:
        pytest.skip("warehouse not built")
    yield c
    c.close()


@pytest.fixture(scope="module")
def con():
    c = duck()
    # la_code in the files uses the newest codes; the warehouse uses 2023 ones
    c.execute(f"CREATE TABLE codes AS SELECT source_code, la_code, region_code FROM {pq('geography_codes.parquet')}")
    return c


@pytest.fixture
def rolled_back(db):
    db.autocommit = False
    yield db
    db.rollback()
    db.autocommit = True


def rows(c, sql: str, *args) -> list[tuple]:
    return [tuple(r) for r in c.execute(sql, *args).fetchall()]


# Structure

def test_no_address_columns_in_sql(db):
    """Every schema, tables and views: nothing named like an address field, and no free-text column on sales."""
    names = {r[0].lower() for r in db.execute("SELECT name FROM sys.all_columns WHERE object_id IN "
                                              "(SELECT object_id FROM sys.objects WHERE type IN ('U', 'V'))")}
    assert names and not names & {"postcode", "paon", "saon", "street", "locality", "town", "district", "county", "address"}
    assert {r[0] for r in db.execute("SELECT DISTINCT TYPE_NAME(user_type_id) FROM sys.columns WHERE object_id = "
                                     "OBJECT_ID('dw.fact_sale')")} == {"uniqueidentifier", "int", "smallint", "char"}


def test_pbi_reader_login_reads_views_only(db):
    """The real login: every pbi view can be read, and nothing in the other schemas, changed or run."""
    if one(db, "SELECT SUSER_ID('pbi_reader')") is None:
        pytest.skip("login not created: run src/create_pbi_login.py")
    objects = rows(db, "SELECT SCHEMA_NAME(schema_id), name FROM sys.objects WHERE type IN ('U', 'V') AND is_ms_shipped = 0")
    procedures = [r[0] for r in rows(db, "SELECT CONCAT(SCHEMA_NAME(schema_id), '.', name) FROM sys.procedures")]
    others = [r[0] for r in rows(db, "SELECT name FROM sys.databases WHERE database_id > 4 AND name <> 'uk_lagos'")]
    c = connect()
    try:
        run(c, "EXECUTE AS LOGIN = 'pbi_reader'")
        assert one(c, "SELECT SUSER_SNAME()") == "pbi_reader" and one(c, "SELECT IS_SRVROLEMEMBER('sysadmin')") == 0
        views = [n for schema, n in objects if schema == "pbi"]
        assert len(views) == 27
        for name in views:
            assert c.execute(f"SELECT TOP 1 * FROM pbi.{name}").fetchone() is not None
        for schema, name in objects:
            if schema != "pbi":
                with pytest.raises(pyodbc.Error, match="permission was denied"):
                    c.execute(f"SELECT TOP 1 * FROM {schema}.{name}").fetchone()
        with pytest.raises(pyodbc.Error, match="permission was denied"):
            c.execute("SELECT * FROM agg.screen(5.5, 0, 20, 1500, 75, 1.25, 180000, 6, 2015)").fetchone()
        for sql in ("DELETE pbi.validation_hpi_price", "UPDATE pbi.validation_hpi_price SET price_index = 1", "CREATE TABLE pbi.t (a int)", *(f"EXEC {p}" for p in procedures)):
            with pytest.raises(pyodbc.Error, match="permission"):
                run(c, sql)
        for name in others:
            assert one(c, "SELECT HAS_DBACCESS(?)", name) == 0
    finally:
        c.close()


def test_rights_belong_to_the_role_not_the_login(rolled_back):
    """Any new member of pbi_read_role gets the same rights, and pbi_reader has none of its own."""
    c = rolled_back
    assert rows(c, "SELECT permission_name, state_desc FROM sys.database_permissions WHERE grantee_principal_id = USER_ID('pbi_reader')") \
        == [("CONNECT", "GRANT")]
    assert rows(c, "SELECT USER_NAME(role_principal_id) FROM sys.database_role_members WHERE member_principal_id = USER_ID('pbi_reader')") \
        == [("pbi_read_role",)]
    run(c, "CREATE USER new_member WITHOUT LOGIN; ALTER ROLE pbi_read_role ADD MEMBER new_member; EXECUTE AS USER = 'new_member'")
    try:
        assert one(c, "SELECT COUNT(*) FROM pbi.validation_hpi_price") > 0
        for name in ("dw.fact_sale", "dw.dim_geography", "agg.sale_summary", "etl.load_log", "stg.sale"):
            assert one(c, "SELECT HAS_PERMS_BY_NAME(?, 'OBJECT', 'SELECT')", name) == 0
    finally:
        run(c, "REVERT")


def test_no_password_in_the_project():
    pattern = r"PASSWORD\s*=\s*N?'[^'{]+'|" + "PW" + r"D=[^{\s]"  # split so that this file does not match itself
    for folder in ("src", "sql", "docs", "tests"):
        for path in (ROOT / folder).rglob("*"):
            if path.suffix in {".py", ".sql", ".md", ".csv"}:
                text = path.read_text(encoding="utf-8").upper()
                assert not re.search(pattern, text), path.name


def test_no_foreign_key_is_untrusted_anywhere(db):
    assert rows(db, "SELECT name FROM sys.foreign_keys WHERE is_not_trusted = 1 OR is_disabled = 1") == []


def test_fact_keys_are_integers_with_trusted_foreign_keys(db):
    """Every *_key column of every fact table is an integer, and has a trusted foreign key to its dimension."""
    keys = rows(db, """SELECT t.name, c.name, TYPE_NAME(c.user_type_id), MAX(OBJECT_NAME(f.referenced_object_id)), MAX(CONVERT(int, f.is_not_trusted))
        FROM sys.tables t JOIN sys.columns c ON c.object_id = t.object_id AND c.name LIKE '%[_]key'
        LEFT JOIN sys.foreign_key_columns k ON k.parent_object_id = c.object_id AND k.parent_column_id = c.column_id
        LEFT JOIN sys.foreign_keys f ON f.object_id = k.constraint_object_id
        WHERE t.name LIKE 'fact[_]%' GROUP BY t.name, c.name, TYPE_NAME(c.user_type_id)""")
    dims = {"date_key": "dim_date", "geography_key": "dim_geography", "property_type_key": "dim_property_type",
            "tenure_newbuild_key": "dim_tenure_newbuild", "source_version_key": "dim_source_version"}
    assert {k[0] for k in keys} == {"fact_sale", "fact_rent_pipr", "fact_hpi", "fact_earnings_ratio", "fact_npc_lagos", "fact_fx_monthly", "fact_cpih"}
    for table, column, kind, target, untrusted in keys:
        assert kind in ("int", "smallint") and target == dims[column] and untrusted == 0, (table, column)
    for table in {k[0] for k in keys}:
        assert {"date_key", "source_version_key"} <= {k[1] for k in keys if k[0] == table}
    assert {k[1] for k in keys if k[0] == "fact_sale"} == set(dims)


def test_every_sale_links_to_its_file_and_load(db):
    """Yearly rows carry the version of their own year's file, and every version in use has a load in the log."""
    used = rows(db, """SELECT v.dataset, v.source_file, f.y, f.n, (SELECT COUNT(*) FROM etl.load_log l WHERE l.source_version_key = f.source_version_key)
        FROM (SELECT source_version_key, date_key / 10000 y, COUNT(*) n FROM dw.fact_sale GROUP BY source_version_key, date_key / 10000) f
        LEFT JOIN dw.dim_source_version v ON v.source_version_key = f.source_version_key""")
    assert sum(r[3] for r in used) == one(db, "SELECT COUNT(*) FROM dw.fact_sale")
    for dataset, file, year, _, loads in used:
        assert loads >= 1
        assert (dataset, file) == ("HM Land Registry Price Paid", f"pp-{year}.csv") or dataset.endswith("monthly update")


def test_foreign_keys_are_trusted(db):
    assert one(db, "SELECT COUNT(*) FROM sys.foreign_keys WHERE parent_object_id = OBJECT_ID('dw.fact_sale')") == 5
    assert rows(db, "SELECT name FROM sys.foreign_keys WHERE parent_object_id = OBJECT_ID('dw.fact_sale') AND "
                    "(is_not_trusted = 1 OR is_disabled = 1)") == []


def test_max_server_memory_unchanged(db):
    assert one(db, "SELECT CAST(value_in_use AS int) FROM sys.configurations WHERE name = 'max server memory (MB)'") == 1024


# Dimensions

def test_unknown_geography_present_and_used(db, con):
    assert rows(db, "SELECT geography_code, geography_name, geography_level FROM dw.dim_geography WHERE geography_key = -1") \
        == [("UNKNOWN", "Unknown", "unknown")]
    want = con.execute(f"SELECT count(*) FROM {pq('price_paid.parquet')} WHERE is_category_a AND la_code = 'UNKNOWN'").fetchone()[0]
    assert one(db, "SELECT COUNT(*) FROM dw.fact_sale WHERE geography_key = -1") == want == 2042


def test_geography_uses_2023_boundaries(db):
    assert one(db, "SELECT COUNT(*) FROM dw.dim_geography WHERE geography_level = 'local authority'") == 318
    assert one(db, "SELECT COUNT(*) FROM dw.dim_geography WHERE is_region_level = 1") == 10
    assert one(db, "SELECT COUNT(*) FROM dw.dim_geography WHERE geography_level = 'local authority' AND region_key IS NULL") == 0
    mapped = dict(rows(db, "SELECT m.source_name, g.geography_name FROM etl.geography_code_map m "
                           "JOIN dw.dim_geography g ON g.geography_key = m.geography_key"))
    for old, new in {"Allerdale": "Cumberland", "Carlisle": "Cumberland", "Copeland": "Cumberland",
                     "Eden": "Westmorland and Furness", "South Lakeland": "Westmorland and Furness",
                     "Barrow-in-Furness": "Westmorland and Furness", "Harrogate": "North Yorkshire", "Mendip": "Somerset",
                     "Kettering": "North Northamptonshire", "Wycombe": "Buckinghamshire"}.items():
        assert mapped[old] == new
    # Codes issued in 2025 go back to the 2023 ones
    assert set(rows(db, "SELECT m.source_code, g.geography_code FROM etl.geography_code_map m JOIN dw.dim_geography g "
                        "ON g.geography_key = m.geography_key WHERE m.source_code IN ('E08000038', 'E08000039')")) \
        == {("E08000038", "E08000016"), ("E08000039", "E08000019")}


def test_no_medians_waiting(db):
    assert one(db, "SELECT COUNT(*) FROM etl.pending_refresh") == 0


def test_date_keys(db):
    assert rows(db, "SELECT date_key FROM dw.dim_date WHERE date_key <> CONVERT(int, CONVERT(char(8), full_date, 112))") == []
    assert [r[0] for r in rows(db, "SELECT DISTINCT year_month FROM dw.dim_date WHERE is_snapshot_month = 1 ORDER BY 1")] \
        == [202609, 202610, 202611]
    assert one(db, "SELECT year_ending_sept FROM dw.dim_date WHERE date_key = 20241001") == 2025


# Row counts and values against the files

def test_sales_match_files_in_every_group(db, con):
    """Count, total value and highest price by day-month, authority, type, tenure and build."""
    sql = rows(db, """SELECT f.date_key / 100, g.geography_code, p.property_type_code, t.tenure_code, CONVERT(int, t.is_new_build),
        COUNT(*), SUM(CONVERT(bigint, f.price_gbp)), MAX(f.price_gbp), SUM(CONVERT(bigint, f.date_key % 100))
        FROM dw.fact_sale f JOIN dw.dim_geography g ON g.geography_key = f.geography_key
        JOIN dw.dim_property_type p ON p.property_type_key = f.property_type_key
        JOIN dw.dim_tenure_newbuild t ON t.tenure_newbuild_key = f.tenure_newbuild_key
        GROUP BY f.date_key / 100, g.geography_code, p.property_type_code, t.tenure_code, t.is_new_build""")
    file = con.execute(f"""SELECT CAST(strftime(transfer_date, '%Y%m') AS INT), coalesce(c.la_code, 'UNKNOWN'), property_type, tenure,
        CAST(is_new_build AS INT), count(*), CAST(sum(price) AS BIGINT), max(price), CAST(sum(day(transfer_date)) AS BIGINT)
        FROM {pq('price_paid.parquet')} s LEFT JOIN codes c ON c.source_code = s.la_code WHERE is_category_a GROUP BY ALL""").fetchall()
    assert len(sql) == len(file) > 100_000
    assert set(sql) == set(file)
    assert sum(r[5] for r in sql) == 9_977_127


def test_transaction_ids_match_files(db, con):
    """The keys themselves: one row per ID (primary key), and the same IDs as the files for a fixed 1% sample."""
    assert one(db, "SELECT COUNT(*) FROM sys.indexes WHERE object_id = OBJECT_ID('dw.fact_sale') AND is_primary_key = 1") == 1
    sql = {(str(r[0]).lower(), *r[1:]) for r in rows(db, "SELECT CONVERT(char(36), transaction_id), date_key, price_gbp FROM dw.fact_sale "
                                                         "WHERE LEFT(CONVERT(char(36), transaction_id), 2) = 'A7'")}
    file = set(con.execute(f"""SELECT CAST(transaction_id AS VARCHAR), CAST(strftime(transfer_date, '%Y%m%d') AS INT), price
        FROM {pq('price_paid.parquet')} WHERE is_category_a AND CAST(transaction_id AS VARCHAR) LIKE 'a7%'""").fetchall())
    assert sql == file and len(sql) > 10_000


GROUPS = {  # view-level name -> (period in SQL, DuckDB period, DuckDB filter)
    "month": "CAST(strftime(transfer_date, '%Y%m') || '01' AS INT)",
    "year": "year(transfer_date) * 10000 + 101",
    "ye_jun": "20260630",
    "ye_sept": "(year(transfer_date) + CASE WHEN month(transfer_date) >= 10 THEN 1 ELSE 0 END) * 10000 + 930"}


@pytest.mark.parametrize("period", GROUPS)
def test_medians_match_duckdb(db, con, period):
    """Every stored count, median and mean, worked out again from the files by a different engine."""
    con.execute(f"""CREATE OR REPLACE TEMP TABLE sale AS SELECT CAST({GROUPS[period]} AS INT) AS period, price, property_type AS type,
        CASE WHEN is_new_build THEN 'N' ELSE 'E' END AS build, coalesce(c.la_code, 'UNKNOWN') AS la, c.region_code AS region, transfer_date
        FROM {pq('price_paid.parquet')} s LEFT JOIN codes c ON c.source_code = s.la_code WHERE is_category_a""")
    if period == "ye_sept":  # October to December 2026 does not exist, and the first year is not complete
        con.execute("DELETE FROM sale WHERE period NOT BETWEEN 20160930 AND 20260930")
    if period == "ye_jun":
        con.execute("DELETE FROM sale WHERE transfer_date NOT BETWEEN '2025-07-01' AND '2026-06-30'")
    want = {}
    for area, keep in (("la", "true"), ("region", "region IS NOT NULL"), ("'E92000001'", "region LIKE 'E%'"), ("'K04000001'", "true")):
        for kind in ("'A'", "type"):
            for build in ("'A'", "build"):
                if (period == "ye_sept" and (kind == "type" or build == "build")) or (build == "build" and (period != "year" or area == "la")):
                    continue
                for r in con.execute(f"SELECT period, {area}, {kind}, {build}, count(*), median(price), avg(price) FROM sale "
                                     f"WHERE {keep} GROUP BY ALL").fetchall():
                    want[r[:4]] = (r[4], round(r[5], 1), r[6])
    got = {r[:4]: (r[4], float(r[5]), float(r[6])) for r in rows(db, """SELECT s.period_key, g.geography_code, p.property_type_code,
        s.build_type, s.sale_count, s.median_price_gbp, s.mean_price_gbp FROM agg.sale_summary s
        JOIN dw.dim_geography g ON g.geography_key = s.geography_key
        JOIN dw.dim_property_type p ON p.property_type_key = s.property_type_key WHERE s.period_type = ?""", period)}
    assert got.keys() == want.keys() and len(got) > 1500
    wrong = [k for k, v in want.items() if got[k][:2] != v[:2] or abs(got[k][2] - v[2]) > 0.011]
    assert wrong == []
    print(f"{period}: {len(got):,} medians identical")


@pytest.mark.parametrize("table,file,key,value", [
    ("dw.fact_rent_pipr", "pipr_rents.parquet", "month", "rent_per_month_gbp"),
    ("dw.fact_hpi", "uk_hpi.parquet", "month", "average_price_gbp")])
def test_official_facts_match_files(db, con, table, file, key, value):
    file_rows = con.execute(f"SELECT CAST(strftime({key}, '%Y%m%d') AS INT), count(*), CAST(sum({value}) AS BIGINT) FROM {pq(file)} GROUP BY 1").fetchall()
    assert set(rows(db, f"SELECT date_key, COUNT(*), SUM(CONVERT(bigint, {value})) FROM {table} GROUP BY date_key")) == set(file_rows)


def test_other_facts_match_files(db, con):
    e = con.execute(f"SELECT count(*), sum(median_price_gbp), round(sum(price_to_earnings), 1) FROM {pq('house_price_earnings.parquet')}").fetchone()
    s = rows(db, "SELECT COUNT(*), SUM(CONVERT(bigint, median_price_gbp)), SUM(price_to_earnings) FROM dw.fact_earnings_ratio")[0]
    assert (s[0], s[1], round(float(s[2]), 1)) == (e[0], int(e[1]), e[2])
    f = con.execute(f"SELECT currency, count(*), round(sum(ngn_per_unit), 1) FROM {pq('fx_monthly.parquet')} GROUP BY 1").fetchall()
    assert {(r[0], r[1], round(float(r[2]), 1)) for r in rows(db, "SELECT currency_code, COUNT(*), SUM(ngn_per_unit) FROM dw.fact_fx_monthly "
                                                                 "GROUP BY currency_code")} == set(f)


def test_cpih(db, con):
    """Monthly, 2015 = 100, no gaps, linked to its source, with the yearly average that ONS publishes."""
    file = pq("cpih.parquet")
    want = con.execute(f"SELECT CAST(strftime(period_start, '%Y%m%d') AS INT), cpih_index_2015_100 FROM {file} "
                       "WHERE frequency = 'monthly' AND period_start >= '2015-01-01'").fetchall()
    got = rows(db, "SELECT date_key, CONVERT(float, cpih_index_2015_100) FROM dw.fact_cpih")
    assert set(got) == set(want) and len(got) == 143
    assert rows(db, "SELECT DISTINCT v.dataset, v.release_date FROM dw.fact_cpih c JOIN dw.dim_source_version v "
                    "ON v.source_version_key = c.source_version_key") == [("ONS CPIH index (L522)", date(2026, 12, 16))]
    ons = dict(con.execute(f"SELECT year(period_start), cpih_index_2015_100 FROM {file} WHERE frequency = 'annual' "
                           "AND period_start >= '2015-01-01'").fetchall())
    years = dict(rows(db, "SELECT DISTINCT year_number, CONVERT(float, year_average) FROM pbi.cpih_month"))
    assert years[2015] == 100.0 and years[2026] is None  # 2026 is not complete
    assert {y: v for y, v in years.items() if v is not None} == ons and set(ons) == set(range(2015, 2026))


def test_cpih_is_kept_away_from_naira(db):
    """No view or procedure that reads Lagos figures or exchange rates also reads CPIH."""
    modules = {r[0]: r[1].lower() for r in rows(db, "SELECT OBJECT_NAME(object_id), definition FROM sys.sql_modules")}
    # The one exception lists the last date in each table. It must read dates only, never an index, an amount or a rate
    dates = modules.pop("data_as_of")
    assert not re.search(r"cpih_index|year_average|_ngn|ngn_per_unit|yield", dates)
    text = list(modules.values())
    cpih = [t for t in text if re.search(r"fact_cpih|period_cpih|cpih_month", t)]
    assert len(cpih) == 4  # cpih_month, period_cpih, la_yield and the screen function
    assert not any(re.search(r"npc_lagos|lagos_yield|fact_fx|fx_month|naira_split|naira_lens|_ngn", t) for t in cpih)
    # The naira views read areas and prices from a view without CPIH
    assert not any("naira" in t and re.search(r"la_yield|screener|agg\.screen", t) for t in text)


def test_unknown_sales_count_only_nationally(db):
    """Regions add up to England and Wales only once the Unknown sales are added, for every month and type."""
    got = rows(db, """SELECT s.period_key, s.property_type_key, SUM(IIF(g.is_region_level = 1, sale_count, 0)),
        SUM(IIF(g.geography_key = -1, sale_count, 0)), SUM(IIF(g.geography_code = 'K04000001', sale_count, 0))
        FROM agg.sale_summary s JOIN dw.dim_geography g ON g.geography_key = s.geography_key
        WHERE period_type = 'month' GROUP BY s.period_key, s.property_type_key""")
    assert all(regions + unknown == total for _, _, regions, unknown, total in got)
    every = [r for r in got if r[1] == 6]
    assert sum(r[3] for r in every) == 2042 and sum(r[4] for r in every) - sum(r[2] for r in every) == 2042


def test_lagos_facts_keep_flags_and_counts(db, con):
    csv = f"read_csv({pq('npc_lagos.csv')}, header=true)"
    want = con.execute(f"SELECT CAST(replace(CAST(month AS VARCHAR), '-', '')[:6] || '01' AS INT), CAST(rebuilt_from_archive AS INT), count(*), "
                       f"CAST(sum(listing_count) AS BIGINT), CAST(sum(value_ngn) AS BIGINT) FROM {csv} GROUP BY ALL").fetchall()
    got = rows(db, "SELECT date_key, CONVERT(int, rebuilt_from_archive), COUNT(*), SUM(CONVERT(bigint, listing_count)), SUM(value_ngn) "
                   "FROM dw.fact_npc_lagos GROUP BY date_key, rebuilt_from_archive")
    assert set(got) == set(want) and {r[:3] for r in got} == {(20260901, 1, 421), (20261001, 1, 457), (20261101, 0, 477)}


# Views

def test_npc_view_carries_the_rebuilt_flag(db):
    assert set(rows(db, "SELECT DISTINCT month_key, CONVERT(int, rebuilt_from_archive), month_note FROM agg.npc_lagos")) == {
        (20260901, 1, "Rebuilt by NPC from archived listings"), (20261001, 1, "Rebuilt by NPC from archived listings"),
        (20261101, 0, "Published at the time")}


def test_lagos_yield_view_matches_report(db):
    import lagos_yields
    want = {("NG-" + r["area_slug"], r["home_type"], r["bedrooms"]): r for r in lagos_yields.yields(lagos_yields.load())}
    got = {(r[0], {"F": "flat", "H": "house"}[r[1]], r[2]): r[3:] for r in rows(db, """SELECT g.geography_code, p.property_type_code,
        y.bedrooms, y.yield_avg_pct, y.yield_nov_only_pct, y.min_listings, y.rebuilt_months FROM agg.lagos_yield y
        JOIN dw.dim_geography g ON g.geography_key = y.geography_key JOIN dw.dim_property_type p ON p.property_type_key = y.property_type_key""")}
    assert got.keys() == want.keys() and len(got) == 66
    for k, w in want.items():
        avg, nov, low, rebuilt = got[k]
        assert abs(float(avg) - w["yield_avg_pct"]) < 0.0051 and abs(float(nov) - w["yield_nov_pct"]) < 0.0051
        assert low == w["min_listings"] and rebuilt == 2


SALES_VIEWS = ("pbi.sales_la_month", "pbi.sales_region_month", "pbi.sales_year")


def test_small_samples_are_hidden(db):
    for view in SALES_VIEWS:
        assert one(db, f"SELECT COUNT(*) FROM {view} WHERE sale_count IS NULL") == 0
        assert one(db, f"SELECT COUNT(*) FROM {view} WHERE IIF(sale_count < 30, 1, 0) <> IIF(median_price_gbp IS NULL, 1, 0) "
                       "OR IIF(sale_count < 30, 1, 0) <> IIF(mean_price_gbp IS NULL, 1, 0)") == 0
        assert one(db, f"SELECT COUNT(*) FROM {view} WHERE is_provisional <> IIF(month_key >= 20250101, 1, 0)") == 0


def test_dashboard_months_stop_at_the_cutoff(db):
    """Fixed window: January 2015 to June 2026, with fixed labels from January 2025."""
    want = {20250001 + 100 * m: "Provisional" for m in range(1, 13)} | {20260001 + 100 * m: "Provisional" for m in range(1, 7)}
    for view in SALES_VIEWS[:2]:
        status = dict(rows(db, f"SELECT DISTINCT month_key, data_status FROM {view}"))
        assert len(status) == one(db, f"SELECT COUNT(DISTINCT month_key) FROM {view}") == 138 and max(status) == 20260601
        assert {k: v for k, v in status.items() if v != "Settled"} == want
        assert one(db, f"SELECT COUNT(*) FROM {view} WHERE (data_status = 'Settled' AND status_note <> '') OR (data_status <> 'Settled' AND status_note = '')") == 0
    assert one(db, "SELECT COUNT(*) FROM pbi.sales_region_month WHERE month_key >= 20260301 AND median_price_gbp IS NOT NULL") > 0


def test_trust_page_labels_recent_months(db):
    """The rolling rules from the Phase 4 review, for data to October 2026, written out as dates."""
    status = dict(rows(db, "SELECT DISTINCT month_key, data_status FROM pbi.trust_month"))
    assert len(status) == 142
    assert {k: v for k, v in status.items() if v != "Settled"} == {
        20261001: "Left out", 20260901: "Incomplete", 20260801: "Incomplete", **{20260001 + 100 * m: "Provisional" for m in range(1, 8)},
        **{20250001 + 100 * m: "Provisional" for m in range(1, 13)}}
    assert one(db, "SELECT COUNT(*) FROM pbi.trust_month WHERE data_status = 'Left out' AND (sale_count IS NOT NULL OR median_price_gbp IS NOT NULL)") == 0
    assert one(db, "SELECT MAX(month_key) FROM pbi.trust_month WHERE is_in_dashboard = 1") == 20260601


def test_new_builds_2025_provisional_2026_hidden(db):
    status = set(rows(db, "SELECT year_number, data_status FROM pbi.sales_year WHERE build_name = 'New build' AND year_number >= 2024"))
    assert status == {(2024, "Settled"), (2025, "Provisional")}
    assert one(db, "SELECT MAX(year_number) FROM pbi.sales_year") == 2025  # no row for the unfinished year 2026
    for view in ("pbi.sales_la_month", "pbi.sales_region_month"):  # no split by build in the monthly views
        assert one(db, "SELECT COL_LENGTH(?, 'build_name')", view) is None


def test_recent_month_rules_move_forward(rolled_back):
    """When November 2026 arrives it is left out, October becomes incomplete and August provisional."""
    run(rolled_back, "INSERT agg.sale_summary SELECT period_type, 20261101, geography_key, property_type_key, build_type, sale_count, "
                     "median_price_gbp, mean_price_gbp FROM agg.sale_summary WHERE period_type = 'month' AND period_key = 20261001")
    status = dict(rows(rolled_back, "SELECT DISTINCT month_key, data_status FROM pbi.trust_month WHERE month_key >= 20260801"))
    assert status == {20260801: "Provisional", 20260901: "Incomplete", 20261001: "Incomplete", 20261101: "Left out"}
    assert one(rolled_back, "SELECT MAX(month_key) FROM pbi.sales_region_month") == 20260601  # the dashboard window does not move


def test_uk_hpi_volumes_only_on_the_validation_page(db):
    volume = {r[0] for r in rows(db, "SELECT v.name FROM sys.views v JOIN sys.columns c ON c.object_id = v.object_id "
                                     "WHERE SCHEMA_NAME(v.schema_id) = 'pbi' AND c.name LIKE '%volume%'")}
    assert volume == {"validation_hpi_volume"}
    assert dict(rows(db, "SELECT check_id, SUM(IIF(ABS(gap_pct) > IIF(check_id = 'S4', 2, 5), 1, 0)) FROM pbi.validation_hpi_volume GROUP BY check_id")) == {
        r[0]: r[1] for r in rows(db, "SELECT check_id, cells_outside FROM pbi.validation_check WHERE check_id IN ('S4', 'S5')")}


def test_validation_table_matches_the_report(db):
    with (ROOT / "docs" / "validation_summary.csv").open(encoding="utf-8", newline="") as f:
        saved = [(r["check"], r["title"], r["tolerance"], int(r["cells"]), int(r["outside"]), r["status"]) for r in csv.DictReader(f)]
    assert len(saved) == 15
    assert rows(db, "SELECT check_id, title, tolerance, cells, cells_outside, status FROM pbi.validation_check ORDER BY sort_order") == saved


def test_data_as_of_covers_every_source(db):
    found = {r[0]: r[1:] for r in rows(db, "SELECT dataset, used_for, CONVERT(char(10), release_date, 23), CONVERT(char(10), pull_date, 23), "
                                           "CONVERT(char(10), latest_data_date, 23), CONVERT(char(10), latest_date_shown, 23) FROM pbi.data_as_of")}
    names = {}
    for file, use in (("data_vintage.csv", "Dashboard"), ("validation_sources.csv", "Validation only")):
        with (ROOT / "docs" / file).open(encoding="utf-8", newline="") as f:
            names |= {r["dataset"]: (use, r["pull_date"]) for r in csv.DictReader(f)}
    assert set(found) == set(names) | ({"HM Land Registry Price Paid, monthly update"} if any((ROOT / "data/raw/ppd/monthly").glob("*.csv")) else set())
    names |= {n: (use, names[n][1]) for n, use in (("NPC monthly index, Lagos", "One card, Naira page"), ("UK House Price Index", "Validation only"),
                                                   ("ONS house price to earnings", "Tooltip only"))}
    assert all((found[n][0], found[n][2]) == v for n, v in names.items())
    assert found["HM Land Registry Price Paid"][1:] == ("2026-11-27", "2026-12-24", "2026-10-30", "2026-06-30")
    assert found["CBN exchange rates"][3:] == ("2026-11-30", "2026-06-30") and found["NPC monthly index, Lagos"][4] == "2026-11-30"
    # The two ONS lookups give a month or a year, not a release date
    assert {n for n, v in found.items() if v[1] is None} == {"ONS local authority lookups", "ONS postcode lookup (NSPL)"}


def test_affordability_close_to_ons(db):
    gaps = sorted(abs(float(r[0]) / float(r[1]) - 1) for r in rows(db, "SELECT price_to_earnings, ons_price_to_earnings FROM pbi.affordability "
                  "WHERE year_ending_sept BETWEEN 2016 AND 2024 AND price_to_earnings IS NOT NULL AND ons_price_to_earnings IS NOT NULL"))
    assert len(gaps) > 2900 and gaps[len(gaps) // 2] < 0.002 and gaps[int(len(gaps) * 0.95)] < 0.015


# Monthly MERGE

def fingerprint(c) -> tuple:
    """Row count, total value and an order-free checksum of every column except the source version."""
    return tuple(c.execute(f"SELECT COUNT_BIG(*), SUM(CONVERT(bigint, price_gbp)), CHECKSUM_AGG(CHECKSUM(transaction_id, {KEYS}, record_status)), "
                           f"CHECKSUM_AGG(BINARY_CHECKSUM(price_gbp, transaction_id, geography_key, date_key)) FROM {FACT}").fetchone())


def last_load(c) -> dict:
    r = c.execute("SELECT TOP 1 rows_staged, rows_inserted, rows_updated, rows_deleted, rows_no_change FROM etl.load_log ORDER BY load_id DESC").fetchone()
    return dict(zip(("staged", "inserted", "updated", "deleted", "same"), r))


def test_merge_real_file_and_run_it_twice(rolled_back, con):
    """Undo the October 2026 update, apply it, and compare with the yearly files, which already include it. Then apply it again."""
    c = rolled_back
    if not MONTHLY.exists():
        pytest.skip("monthly update not downloaded")
    start = fingerprint(c)
    staged = stage_monthly(c, con)
    match = f"FROM {FACT} f JOIN stg.sale s ON s.transaction_id = f.transaction_id AND s.record_status ="
    added = c.execute(f"DELETE f {match} 'A'").rowcount
    changed = c.execute(f"UPDATE f SET price_gbp = 1, geography_key = -1 {match} 'C'").rowcount
    in_scope = "ppd_category = 'A' AND property_type <> 'O' AND transfer_date BETWEEN '2015-01-01' AND '2026-12-31'"
    deleted = c.execute(f"INSERT {FACT} SELECT transaction_id, CONVERT(int, CONVERT(char(8), transfer_date, 112)), -1, 1, 1, 1, price_gbp, 'A' "
                        f"FROM stg.sale WHERE record_status = 'D' AND {in_scope}").rowcount
    assert min(added, changed, deleted) > 0 and fingerprint(c) != start

    run(c, MERGE, "test.csv", "0" * 64, 0)
    first = last_load(c)
    assert (first["inserted"], first["updated"], first["deleted"]) == (added, changed, deleted) and first["staged"] == staged
    after_first = fingerprint(c)
    assert after_first == start
    assert one(c, f"SELECT COUNT(*) FROM {FACT} WHERE record_status <> 'A'") == 0

    run(c, MERGE, "test.csv", "0" * 64, 0)
    second = last_load(c)
    assert (second["inserted"], second["updated"], second["deleted"], second["same"]) == (0, 0, 0, staged)
    assert fingerprint(c) == after_first
    assert one(c, "SELECT COUNT(*) FROM dw.dim_source_version WHERE source_file = 'test.csv'") == 1
    print(f"real file: {staged:,} rows staged; {added:,} added, {changed:,} changed, {deleted:,} deleted; second run changed 0")


def stage(c, *sales) -> None:
    run(c, "TRUNCATE TABLE stg.sale")
    for s in sales:
        base = {"id": str(uuid.uuid4()), "price": 250000, "day": date(2016, 5, 4), "la": "E07000026", "type": "D", "new": "N",
                "tenure": "F", "category": "A", "status": "A"} | s
        run(c, "INSERT stg.sale VALUES (?,?,?,?,?,?,?,?,?)", *base.values())


def sale(c, key):
    r = c.execute(f"SELECT f.date_key, f.price_gbp, g.geography_name, f.record_status FROM {FACT} f JOIN dw.dim_geography g "
                  "ON g.geography_key = f.geography_key WHERE f.transaction_id = ?", key).fetchone()
    return tuple(r) if r else None


def test_merge_rules_and_medians(rolled_back):
    """Each kind of row, and the stored medians of the year they touch."""
    c = rolled_back
    old = [r[0] for r in rows(c, f"SELECT TOP 4 CONVERT(char(36), transaction_id) FROM {FACT} WHERE date_key BETWEEN 20160101 AND 20160131 "
                                 "AND geography_key > 0 ORDER BY transaction_id")]
    new = [str(uuid.uuid4()) for _ in range(6)]
    before = one(c, "SELECT sale_count FROM agg.sale_summary s JOIN dw.dim_geography g ON g.geography_key = s.geography_key "
                    "WHERE geography_code = 'K04000001' AND period_type = 'year' AND period_key = 20160101 AND property_type_key = 6 AND build_type = 'A'")
    stage(c, {"id": new[0]},                                           # added, under a code retired in 2023
          {"id": new[1], "status": "C", "la": "UNKNOWN"},              # changed, but not held: added
          {"id": new[2], "category": "B"},                             # not category A: ignored
          {"id": new[3], "day": date(2014, 12, 31)},                   # before 2015: ignored
          {"id": new[4], "status": "D"},                               # deleted, not held: ignored
          {"id": new[5], "la": "X99999999"},                           # code never seen: Unknown
          {"id": old[0], "status": "C", "price": 123456},              # changed
          {"id": old[1], "status": "D"},                               # deleted
          {"id": old[2], "status": "C", "category": "B"},              # no longer category A: removed
          {"id": old[3], "status": "C", "day": date(2014, 6, 1)})      # moved before 2015: removed
    run(c, MERGE, "rules.csv", "1" * 64, 1)
    assert last_load(c) == {"staged": 10, "inserted": 3, "updated": 1, "deleted": 3, "same": 3}
    assert sale(c, new[0]) == (20160504, 250000, "Cumberland", "A")
    assert sale(c, new[1]) == (20160504, 250000, "Unknown", "A") and sale(c, new[5])[2] == "Unknown"
    assert [sale(c, k) for k in (*new[2:5], *old[1:])] == [None] * 6
    assert sale(c, old[0]) == (20160504, 123456, "Cumberland", "A")  # stored as A, not C
    for_year = """SELECT sale_count, median_price_gbp FROM agg.sale_summary s JOIN dw.dim_geography g ON g.geography_key = s.geography_key
                  WHERE geography_code = 'K04000001' AND period_type = 'year' AND period_key = 20160101 AND property_type_key = 6 AND build_type = 'A'"""
    count, median = rows(c, for_year)[0]
    assert count == before  # 3 added, 3 removed
    assert float(median) == one(c, f"SELECT TOP 1 PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price_gbp) OVER () FROM {FACT} "
                                   "WHERE date_key BETWEEN 20160101 AND 20161231")


@pytest.mark.parametrize("sales,message", [
    ([{"id": "11111111-1111-1111-1111-111111111111"}] * 2, "Duplicate transaction_id"),
    ([{"status": "X"}], "Unknown record_status"), ([], "Staging table is empty")])
def test_merge_rejects_bad_files(rolled_back, sales, message):
    stage(rolled_back, *sales)
    with pytest.raises(pyodbc.Error, match=message):
        run(rolled_back, MERGE, "bad.csv", "2" * 64, 0)


def test_merge_rejects_an_older_file(rolled_back):
    stage(rolled_back, {})
    with pytest.raises(pyodbc.Error, match="later release is already loaded"):
        run(rolled_back, MERGE.replace("'2026-10-01'", "'2026-09-01'"), "old.csv", "3" * 64, 0)


def test_rebuild_applies_logged_updates_again(rolled_back, con, tmp_path):
    """An update that really changes 2016 is applied, 2016 is loaded again from its yearly file, and the log is replayed."""
    from build_warehouse import load_year, ppd_release
    from monthly_updates import apply_all, archive, checked_updates, read_log, record
    c = rolled_back
    ids = [r[0] for r in rows(c, f"SELECT TOP 6 CONVERT(char(36), transaction_id) FROM {FACT} WHERE date_key BETWEEN 20160101 AND 20161231 ORDER BY transaction_id")]
    path, log = tmp_path / "update.csv", tmp_path / "log.csv"
    line = '"{{{}}}","{}","2016-05-04 00:00","","T","N","F","","","","","","","","A","{}"'
    path.write_text("\n".join([line.format(ids[i], 777000 + i, "C") for i in range(3)] + [line.format(ids[i], 1, "D") for i in (3, 4, 5)]
                              + [line.format(str(uuid.uuid4()).upper(), 555000, "A") for _ in range(4)]) + "\n", encoding="utf-8")
    update = archive(path, "2026-11", "2026-12-24", tmp_path / "kept")
    record(update, log)
    record(update, log)
    assert len(read_log(log)) == 1  # logged once
    full = lambda: (*fingerprint(c), one(c, f"SELECT CHECKSUM_AGG(CHECKSUM(transaction_id, source_version_key)) FROM {FACT}"))

    yearly = full()
    apply_all(c, con, checked_updates(c, ppd_release()[0], log))
    updated = full()
    assert last_load(c) == {"staged": 10, "inserted": 4, "updated": 3, "deleted": 3, "same": 0}
    load_year(c, con, 2016)  # what a rebuild does: the update is lost
    assert full() == yearly != updated
    apply_all(c, con, checked_updates(c, ppd_release()[0], log))
    assert full() == updated

    # Updates older than the yearly files are already in them; a missing file with newer sales or an unlogged update stops the rebuild
    assert checked_updates(c, "2026-12-01", log) == []
    with pytest.raises(SystemExit, match="not in the log"):
        checked_updates(c, ppd_release()[0], tmp_path / "empty.csv")
    Path(update["archive"]).unlink()
    with pytest.raises(SystemExit, match="is missing, and the yearly files stop"):
        checked_updates(c, ppd_release()[0], log)


def test_real_update_log_is_complete(db):
    from monthly_updates import read_log
    here = [r for r in read_log() if (ROOT / r["archive"]).exists()]
    if not here:
        pytest.skip("monthly update file not on this computer")
    logged = {(r["file_month"], r["sha256"]) for r in here}
    loaded = {(str(r[0]), r[1]) for r in rows(db, "SELECT DISTINCT l.file_month, v.sha256 FROM etl.load_log l JOIN dw.dim_source_version v "
                                                  "ON v.source_version_key = l.source_version_key WHERE l.load_type = 'monthly'")}
    assert loaded == logged and len(logged) == 1
