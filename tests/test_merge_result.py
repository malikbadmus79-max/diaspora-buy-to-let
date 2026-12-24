"""Checks the result of src/run_merge_test.py. The database tests are skipped without SQL Server or the data."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
pyodbc = pytest.importorskip("pyodbc")
from load_sqlserver_test import CONN
from run_merge_test import STG, T, YEAR_CSV, compare_with_yearly_file


@pytest.fixture(scope="module")
def db():
    if not YEAR_CSV.exists():
        pytest.skip("pp-2024.csv not downloaded")
    try:
        c = pyodbc.connect(CONN % "uk_lagos", timeout=5)
    except pyodbc.Error:
        pytest.skip("SQL Server or uk_lagos not available")
    if None in c.execute("SELECT OBJECT_ID(?), OBJECT_ID(?)", T, STG).fetchone():
        pytest.skip("merge test has not been run")
    yield c
    c.close()


def one(db, sql):
    return db.execute(sql).fetchone()[0]


def test_draft_stores_every_live_row_as_a():
    sql = re.sub(r"--.*", "", (ROOT / "sql" / "merge_ppd_monthly_DRAFT.sql").read_text(encoding="utf-8"))
    assert "record_status = 'A'" in sql
    assert "s.ppd_category, 'A');" in sql
    assert "record_status = s.record_status" not in sql


def test_table_equals_yearly_file(db):
    r = compare_with_yearly_file(db)
    assert r["only_in_file"] == r["only_in_table"] == 0
    assert r["table_rows"] == r["file_rows"] == r["distinct_in_table"] == r["distinct_in_file"]


def test_only_status_a(db):
    assert one(db, f"SELECT COUNT(*) FROM {T} WHERE record_status <> 'A'") == 0


def test_deleted_rows_are_gone(db):
    assert one(db, f"SELECT COUNT(*) FROM {STG} WHERE record_status = 'D'") > 0
    assert one(db, f"SELECT COUNT(*) FROM {T} t JOIN {STG} s ON s.transaction_id = t.transaction_id "
                   "WHERE s.record_status = 'D'") == 0


@pytest.mark.parametrize("status", ["A", "C"])
def test_added_and_changed_rows_hold_the_new_values(db, status):
    staged = one(db, f"SELECT COUNT(*) FROM {STG} WHERE record_status = '{status}'")
    applied = one(db, f"SELECT COUNT(*) FROM {T} t JOIN {STG} s ON s.transaction_id = t.transaction_id "
                      f"AND s.price = t.price AND s.transfer_date = t.transfer_date WHERE s.record_status = '{status}'")
    assert staged == applied > 0
