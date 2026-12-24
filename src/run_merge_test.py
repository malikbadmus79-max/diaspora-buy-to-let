"""Phase 0b/0c: run the drafted monthly MERGE once against phase0.ppd_columnstore and check the result.

The yearly 2024 file already includes the current monthly update, so the table is first rewound:
rows the update added are removed, rows it deleted are put back, and rows it changed get a dummy
price (the update does not supply old values). Only 2024 rows of the update are staged, so the whole
table can be compared with the 2024 yearly CSV, row by row, using a hash of all 16 columns.
The MERGE text is read from sql/merge_ppd_monthly_DRAFT.sql; only the table names are swapped.
"""
import json
import re
import sys
import time
from pathlib import Path

import duckdb
import pyodbc

from load_sqlserver_test import COLS, CONN, ROOT
from ppd_schema import read_csv_sql

CSV = ROOT / "data" / "raw" / "ppd" / "pp-monthly-update-new-version.csv"
YEAR_CSV = ROOT / "data" / "raw" / "ppd" / "pp-2024.csv"
SQL = ROOT / "sql" / "merge_ppd_monthly_DRAFT.sql"
FROM, STG, T = "2015-01-01", "phase0.ppd_monthly", "phase0.ppd_columnstore"
IN_2024 = "transfer_date >= '2024-01-01' AND transfer_date < '2025-01-01'"
NAMES = re.findall(r"(\w+) (?:uniqueidentifier|int|date|n?varchar|char)\b", COLS)
LIST = ", ".join(NAMES)


def compare_with_yearly_file(c) -> dict:
    """Compare every row of the table with pp-2024.csv, byte for byte (case and spaces count)."""
    def text(name):
        if name == "transaction_id":
            return "'{' + CONVERT(char(36), transaction_id) + '}'"
        if name == "transfer_date":
            return "CONVERT(char(10), transfer_date, 23)"
        return f"ISNULL(CONVERT(varchar(400), {name} COLLATE Latin1_General_100_BIN2_UTF8), '')" \
            if name != "price" else "CONVERT(varchar(20), price)"
    sql_hash = "CONVERT(char(32), HASHBYTES('MD5', CONCAT_WS('|', " + ", ".join(map(text, NAMES)) + ")), 2)"
    table = [r[0] for r in c.execute(f"SELECT {sql_hash} FROM {T}")]
    csv_cols = ", ".join("strftime(transfer_date, '%Y-%m-%d')" if n == "transfer_date" else
                         f"coalesce(CAST({n} AS VARCHAR), '')" for n in NAMES)
    con = duckdb.connect()
    con.execute("SET memory_limit='600MB'; SET threads=2")
    file = [r[0] for r in con.execute(f"SELECT upper(md5(concat_ws('|', {csv_cols}))) "
                                      f"FROM {read_csv_sql([YEAR_CSV.as_posix()])}").fetchall()]
    in_table, in_file = set(table), set(file)
    return {"table_rows": len(table), "file_rows": len(file), "distinct_in_table": len(in_table),
            "distinct_in_file": len(in_file), "only_in_file": len(in_file - in_table),
            "only_in_table": len(in_table - in_file)}


def main() -> int:
    out = {}
    with pyodbc.connect(CONN % "uk_lagos", autocommit=True) as c:
        def one(sql):
            return c.execute(sql).fetchone()[0]

        out["before_vs_file"] = compare_with_yearly_file(c)
        if out["before_vs_file"]["only_in_file"] or out["before_vs_file"]["only_in_table"]:
            print("table does not match pp-2024.csv at the start; reload with load_sqlserver_test.py", out)
            return 1
        c.execute(f"DROP TABLE IF EXISTS {STG}")
        c.execute(f"CREATE TABLE {STG} ({COLS})")
        c.execute(f"BULK INSERT {STG} FROM '{CSV}' WITH (FORMAT='CSV', FIELDQUOTE='\"', CODEPAGE='65001', "
                  "ROWTERMINATOR='0x0a', TABLOCK)")
        c.execute(f"DELETE FROM {STG} WHERE NOT ({IN_2024})")
        out["staged"] = {r[0]: r[1] for r in c.execute(f"SELECT record_status, COUNT(*) FROM {STG} GROUP BY record_status")}
        out["rows_original"] = one(f"SELECT COUNT(*) FROM {T}")

        # Rewind to the state before the update
        match = f"FROM {T} t JOIN {STG} s ON s.transaction_id = t.transaction_id AND s.record_status ="
        out["rewind"] = {
            "added_removed": c.execute(f"DELETE t {match} 'A'").rowcount,
            "changed_dummied": c.execute(f"UPDATE t SET price = 1 {match} 'C'").rowcount,
            "deleted_restored": c.execute(f"INSERT INTO {T} ({LIST}) SELECT {LIST} FROM {STG} "
                                          f"WHERE record_status = 'D' AND {IN_2024}").rowcount}
        out["rows_before_merge"] = one(f"SELECT COUNT(*) FROM {T}")

        # What the MERGE should do, worked out independently of it
        joined = f"FROM {STG} s LEFT JOIN {T} t ON t.transaction_id = s.transaction_id"
        out["expected"] = {
            "INSERT": one(f"SELECT COUNT(*) {joined} WHERE t.transaction_id IS NULL "
                          f"AND s.record_status <> 'D' AND s.transfer_date >= '{FROM}'"),
            "UPDATE": one(f"SELECT COUNT(*) {joined} WHERE t.transaction_id IS NOT NULL "
                          f"AND s.record_status <> 'D' AND s.transfer_date >= '{FROM}'"),
            "DELETE": one(f"SELECT COUNT(*) {joined} WHERE t.transaction_id IS NOT NULL "
                          f"AND (s.record_status = 'D' OR s.transfer_date < '{FROM}')")}

        # Run the draft once, adding only an OUTPUT clause so the actions can be counted
        sql = SQL.read_text(encoding="utf-8").replace("stg.ppd_monthly", STG).replace("core.ppd", T)
        body, n = re.subn(r"s\.ppd_category, 'A'\);", "s.ppd_category, 'A')\nOUTPUT $action, s.record_status INTO #act;", sql)
        assert n == 1, "MERGE ending not found"
        c.execute("CREATE TABLE #act (act nvarchar(10), st char(1))")
        start = time.perf_counter()
        cur = c.execute("SET NOCOUNT ON;\n" + body)
        while cur.nextset():
            pass
        out["merge_seconds"] = round(time.perf_counter() - start, 1)
        out["applied"] = {f"{r[0]} ({r[1]})": r[2] for r in
                          c.execute("SELECT act, st, COUNT(*) FROM #act GROUP BY act, st ORDER BY act, st")}
        out["open_transactions"] = one("SELECT @@TRANCOUNT")

        out["after_vs_file"] = compare_with_yearly_file(c)
        out["status_counts"] = {r[0]: r[1] for r in c.execute(
            f"SELECT record_status, COUNT(*) FROM {T} GROUP BY record_status")}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
