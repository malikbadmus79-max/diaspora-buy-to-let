"""Phase 0b: run the drafted monthly MERGE once against phase0.ppd_columnstore and check the result.

The yearly 2024 file already includes the current monthly update, so the table is first rewound:
rows the update added are removed, rows it deleted are put back, and rows it changed get a dummy
price (the update does not supply old values). phase0.ppd_rowstore stays untouched as the answer key.
The MERGE text is read from sql/merge_ppd_monthly_DRAFT.sql; only the table names are swapped.
"""
import json
import re
import sys
import time
from pathlib import Path

import pyodbc

from load_sqlserver_test import COLS, CONN, ROOT

CSV = ROOT / "data" / "raw" / "ppd" / "pp-monthly-update-new-version.csv"
SQL = ROOT / "sql" / "merge_ppd_monthly_DRAFT.sql"
FROM, STG, KEY, T = "2015-01-01", "phase0.ppd_monthly", "phase0.ppd_rowstore", "phase0.ppd_columnstore"
IN_2024 = "transfer_date >= '2024-01-01' AND transfer_date < '2025-01-01'"
NAMES = re.findall(r"(\w+) (?:uniqueidentifier|int|date|n?varchar|char)\b", COLS)
LIST = ", ".join(NAMES)


def main() -> int:
    out = {}
    with pyodbc.connect(CONN % "uk_lagos", autocommit=True) as c:
        def one(sql):
            return c.execute(sql).fetchone()[0]

        if one(f"SELECT COUNT(*) FROM (SELECT {LIST} FROM {KEY} EXCEPT SELECT {LIST} FROM {T}) x") or \
                one(f"SELECT COUNT(*) FROM {T}") != one(f"SELECT COUNT(*) FROM {KEY}"):
            print("test tables differ before the start; reload with load_sqlserver_test.py")
            return 1
        c.execute(f"DROP TABLE IF EXISTS {STG}")
        c.execute(f"CREATE TABLE {STG} ({COLS})")
        c.execute(f"BULK INSERT {STG} FROM '{CSV}' WITH (FORMAT='CSV', FIELDQUOTE='\"', CODEPAGE='65001', "
                  "ROWTERMINATOR='0x0a', TABLOCK)")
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

        # Check: every 2024 row must again equal the answer key, in both directions
        a, b = f"SELECT {LIST} FROM {T} WHERE {IN_2024}", f"SELECT {LIST} FROM {KEY}"
        out["check"] = {
            "rows_after_merge": one(f"SELECT COUNT(*) FROM {T}"),
            "rows_2024_after": one(f"SELECT COUNT(*) FROM {T} WHERE {IN_2024}"),
            "in_key_not_in_result": one(f"SELECT COUNT(*) FROM ({b} EXCEPT {a}) x"),
            "in_result_not_in_key": one(f"SELECT COUNT(*) FROM ({a} EXCEPT {b}) x"),
            "duplicate_ids": one(f"SELECT COUNT(*) - COUNT(DISTINCT transaction_id) FROM {T}"),
            "status_A_C": [tuple(r) for r in c.execute(
                f"SELECT record_status, COUNT(*) FROM {T} GROUP BY record_status ORDER BY record_status")]}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
