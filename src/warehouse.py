"""Shared helpers for the SQL Server warehouse: connection, SQL files, bulk loading and staging Price Paid files."""
import re
import time
from pathlib import Path

import duckdb
import pyodbc

from ingest_common import INTERIM, RAW, ROOT
from ppd_schema import read_csv_sql

CONN = ("DRIVER={ODBC Driver 18 for SQL Server};SERVER=.\\SQLEXPRESS;DATABASE=%s;"
        "Trusted_Connection=yes;TrustServerCertificate=yes")
LOAD = INTERIM / "sql_load"  # temporary load files; no address data is written here
MONTHLY = RAW / "ppd" / "pp-monthly-update-new-version.csv"
# Postcode is used here to find the authority and goes no further
STAGE = """SELECT {id}, {price}, strftime(CAST(transfer_date AS DATE), '%Y-%m-%d'), {la}, property_type, new_build, tenure,
           ppd_category, record_status"""


def connect(database: str = "uk_lagos") -> pyodbc.Connection:
    return pyodbc.connect(CONN % database, autocommit=True, timeout=10)


def duck() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET memory_limit='600MB'; SET threads=2; SET preserve_insertion_order=false")
    con.execute(f"SET temp_directory='{(INTERIM / 'duckdb_tmp').as_posix()}'")
    return con


def pq(name: str) -> str:
    return f"'{(INTERIM / name).as_posix()}'"


def run(c, sql: str, *args) -> None:
    """Run a statement to the end, so an error in a later part is not missed."""
    cur = c.execute(sql, *args)
    while cur.nextset():
        pass


def run_file(c, name: str) -> None:
    for batch in re.split(r"(?mi)^GO\s*$", (ROOT / "sql" / name).read_text(encoding="utf-8")):
        if batch.strip():
            run(c, batch)


def one(c, sql: str, *args):
    return c.execute(sql, *args).fetchone()[0]


def bulk(c, con, query: str, table: str) -> int:
    """Copy a DuckDB query into an existing SQL Server table through a temporary CSV."""
    LOAD.mkdir(exist_ok=True)
    path = LOAD / f"{table.replace('#', '')}.csv"
    con.execute(f"COPY ({query}) TO '{path.as_posix()}' (FORMAT csv, HEADER false, DELIMITER ',', NULLSTR '')")
    try:
        run(c, f"BULK INSERT {table} FROM '{path}' WITH (FORMAT='CSV', CODEPAGE='65001', ROWTERMINATOR='0x0a', TABLOCK)")
    finally:
        path.unlink()
    return one(c, f"SELECT COUNT(*) FROM {table}")


def stage_monthly(c, con, path: Path = MONTHLY) -> int:
    """Load one monthly update into stg.sale, without its address columns."""
    run(c, "TRUNCATE TABLE stg.sale")
    cols = STAGE.format(id="CAST(trim(transaction_id, '{}') AS UUID)", price="price", la="coalesce(n.la_code, 'UNKNOWN')")
    return bulk(c, con, f"{cols} FROM {read_csv_sql([path.as_posix()])} p "
                        f"LEFT JOIN {pq('postcode_lookup.parquet')} n USING (postcode)", "stg.sale")


class Clock(dict):
    def step(self, name: str, start: float) -> None:
        self[name] = round(time.perf_counter() - start, 1)
        print(f"{name}: {self[name]} s", flush=True)
