"""Load one Price Paid year into SQL Server Express as rowstore and columnstore; report size and time.

Creates database uk_lagos if missing and only touches tables phase0.ppd_rowstore / phase0.ppd_columnstore.
Usage: python src/load_sqlserver_test.py [year] [table ...]   (default: 2024, both tables)
"""
import json
import sys
import time
from pathlib import Path

import pyodbc

ROOT = Path(__file__).resolve().parents[1]
CONN = ("DRIVER={ODBC Driver 18 for SQL Server};SERVER=.\\SQLEXPRESS;DATABASE=%s;"
        "Trusted_Connection=yes;TrustServerCertificate=yes")
COLS = """
 transaction_id uniqueidentifier NOT NULL, price int NOT NULL, transfer_date date NOT NULL,
 postcode varchar(8) NULL, property_type char(1) NOT NULL, new_build char(1) NOT NULL, tenure char(1) NOT NULL,
 paon nvarchar(120) NULL, saon nvarchar(120) NULL, street nvarchar(120) NULL, locality nvarchar(120) NULL,
 town varchar(60) NULL, district varchar(60) NULL, county varchar(60) NULL,
 ppd_category char(1) NOT NULL, record_status char(1) NOT NULL"""


def main() -> int:
    year = int(sys.argv[1]) if len(sys.argv) > 1 else 2024
    csv = ROOT / "data" / "raw" / "ppd" / f"pp-{year}.csv"
    with pyodbc.connect(CONN % "master", autocommit=True) as c:
        limit = c.execute("SELECT CAST(value_in_use AS int) FROM sys.configurations "
                          "WHERE name='max server memory (MB)'").fetchone()[0]
        if limit != 1024:
            print(f"max server memory is {limit} MB, expected 1024; stopping")
            return 1
        c.execute("IF DB_ID('uk_lagos') IS NULL CREATE DATABASE uk_lagos")
        c.execute("ALTER DATABASE uk_lagos SET RECOVERY SIMPLE")
    result = {"year": year, "csv_mb": round(csv.stat().st_size / 1e6, 1)}
    with pyodbc.connect(CONN % "uk_lagos", autocommit=True) as c:
        c.execute("IF SCHEMA_ID('phase0') IS NULL EXEC('CREATE SCHEMA phase0')")
        for name, index in [("ppd_rowstore", ", CONSTRAINT pk_ppd_rowstore PRIMARY KEY CLUSTERED (transaction_id)"),
                            ("ppd_columnstore", ", INDEX cci_ppd CLUSTERED COLUMNSTORE")]:
            if sys.argv[2:] and name not in sys.argv[2:]:
                continue
            c.execute(f"DROP TABLE IF EXISTS phase0.{name}")
            c.execute(f"CREATE TABLE phase0.{name} ({COLS}{index})")
            t = time.perf_counter()
            c.execute(f"BULK INSERT phase0.{name} FROM '{csv}' WITH (FORMAT='CSV', FIELDQUOTE='\"', "
                      "CODEPAGE='65001', ROWTERMINATOR='0x0a', TABLOCK, BATCHSIZE=1048576)")
            seconds = time.perf_counter() - t
            rows, mb = c.execute(
                "SELECT SUM(CASE WHEN index_id IN (0,1) THEN row_count END), "
                "SUM(reserved_page_count)*8/1024.0 FROM sys.dm_db_partition_stats "
                f"WHERE object_id=OBJECT_ID('phase0.{name}')").fetchone()
            result[name] = {"seconds": round(seconds, 1), "rows": rows, "mb": round(float(mb), 1)}
        result["rowgroups"] = [tuple(r) for r in c.execute(
            "SELECT state_desc, trim_reason_desc, total_rows FROM sys.dm_db_column_store_row_group_physical_stats "
            "WHERE object_id=OBJECT_ID('phase0.ppd_columnstore')")]
        result["files_mb"] = {r[0]: r[1] for r in c.execute("SELECT type_desc, size*8/1024 FROM sys.database_files")}
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
