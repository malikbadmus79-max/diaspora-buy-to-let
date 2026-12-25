"""Rowstore with suitable indexes against clustered columnstore, on the same 10 million sales.

Usage: python src/tune_columnstore.py build    create tune.fact_sale_rowstore next to dw.fact_sale
       python src/tune_columnstore.py run      time the queries in sql/tuning_queries.sql and save the actual plans
       python src/tune_columnstore.py drop     remove the test table
Cold runs use CHECKPOINT and DBCC DROPCLEANBUFFERS, which empty the data cache of the whole SQL Server instance.
Nothing else should be using the instance. Outputs: docs/tuning_runs.csv, docs/plans/*.sqlplan, data/interim/tuning.json
"""
import csv
import json
import re
import statistics
import sys
import time

from ingest_common import INTERIM, ROOT
from warehouse import Clock, connect, one, run

ROW, COL = "tune.fact_sale_rowstore", "dw.fact_sale"
RUNS = 5
COLS = "transaction_id, date_key, geography_key, property_type_key, tenure_newbuild_key, source_version_key, price_gbp, record_status"


def build(c) -> None:
    clock = Clock()
    run(c, "IF SCHEMA_ID('tune') IS NULL EXEC('CREATE SCHEMA tune')")
    run(c, f"DROP TABLE IF EXISTS {ROW}")
    run(c, f"""CREATE TABLE {ROW} (transaction_id uniqueidentifier NOT NULL, date_key int NOT NULL, geography_key int NOT NULL,
        property_type_key smallint NOT NULL, tenure_newbuild_key smallint NOT NULL, source_version_key int NOT NULL,
        price_gbp int NOT NULL, record_status char(1) NOT NULL)""")
    t = time.perf_counter()
    run(c, f"CREATE CLUSTERED INDEX cx_date ON {ROW} (date_key)")
    for year in range(2015, 2027):  # in date order, so the clustered index is filled without splits
        run(c, f"INSERT {ROW} WITH (TABLOCK) SELECT {COLS} FROM {COL} WHERE date_key / 10000 = {year} ORDER BY date_key")
    clock.step("rows and clustered index", t)
    for name, sql in {
            "primary key": f"ALTER TABLE {ROW} ADD CONSTRAINT pk_rowstore PRIMARY KEY NONCLUSTERED (transaction_id)",
            "area index": f"CREATE INDEX ix_geography_date ON {ROW} (geography_key, date_key) INCLUDE (property_type_key, tenure_newbuild_key, price_gbp)",
            "type index": f"CREATE INDEX ix_type_geography_date ON {ROW} (property_type_key, geography_key, date_key) INCLUDE (tenure_newbuild_key, price_gbp)"}.items():
        t = time.perf_counter()
        run(c, sql)
        clock.step(name, t)
    for column, table in (("date_key", "date"), ("geography_key", "geography"), ("property_type_key", "property_type"),
                          ("tenure_newbuild_key", "tenure_newbuild"), ("source_version_key", "source_version")):
        run(c, f"ALTER TABLE {ROW} WITH CHECK ADD CONSTRAINT fk_row_{table} FOREIGN KEY ({column}) REFERENCES dw.dim_{table} ({column})")


def storage(c) -> dict:
    out = {}
    for table in (ROW, COL):
        out[table] = {r[0]: float(r[1]) for r in c.execute(
            "SELECT i.name, SUM(s.reserved_page_count) * 8 / 1024.0 FROM sys.dm_db_partition_stats s JOIN sys.indexes i "
            "ON i.object_id = s.object_id AND i.index_id = s.index_id WHERE s.object_id = OBJECT_ID(?) GROUP BY i.name", table)}
    out["rowgroups"] = [tuple(r) for r in c.execute(
        "SELECT state_desc, trim_reason_desc, COUNT(*), SUM(total_rows), MIN(total_rows), SUM(deleted_rows) FROM "
        f"sys.dm_db_column_store_row_group_physical_stats WHERE object_id = OBJECT_ID('{COL}') GROUP BY state_desc, trim_reason_desc")]
    out["database_mb"] = {r[0]: r[1] for r in c.execute("SELECT type_desc, SUM(size) / 128 FROM sys.database_files GROUP BY type_desc")}
    return out


def measure(c, sql: str) -> tuple[dict, list]:
    """One run: SQL Server's own elapsed and CPU time, page reads, and the rows returned."""
    cur = c.cursor()
    cur.execute("SET NOCOUNT ON; SET STATISTICS IO, TIME ON;")
    text, rows = "", []
    cur.execute(sql)
    while True:
        if cur.description:
            rows += [tuple(r) for r in cur.fetchall()]
        text += "\n".join(m[1] for m in cur.messages or []) + "\n"
        if not cur.nextset():
            text += "\n".join(m[1] for m in cur.messages or [])
            break
    cur.execute("SET STATISTICS IO, TIME OFF")
    times = re.findall(r"Execution Times:\s*CPU time = (\d+) ms,\s+elapsed time = (\d+) ms", text)
    assert times, text[:500]

    def total(pattern: str) -> int:  # "logical reads 5" also matches inside "lob logical reads 5", so both are added up
        return sum(int(x) for x in re.findall(pattern + r" (\d+)", text.lower()))
    return {"cpu_ms": max(int(t[0]) for t in times), "elapsed_ms": max(int(t[1]) for t in times),
            "logical_reads": total("logical reads"), "physical_reads": total("physical reads") + total("(?<!server )read-ahead reads"),
            "segments_read": total("segment reads"), "segments_skipped": total("segment skipped")}, rows


def plan(c, sql: str, name: str) -> dict:
    cur = c.cursor()
    cur.execute("SET STATISTICS XML ON")
    cur.execute(sql)
    xml = ""
    while True:
        if cur.description:
            for r in cur.fetchall():
                if isinstance(r[0], str) and r[0].startswith("<ShowPlanXML"):
                    xml = r[0]
        if not cur.nextset():
            break
    cur.execute("SET STATISTICS XML OFF")
    (ROOT / "docs" / "plans" / f"{name}.sqlplan").write_text(xml, encoding="utf-8")
    ops = re.findall(r'<RelOp [^>]*?PhysicalOp="([^"]+)"', xml)
    scans = re.findall(r'<Object [^>]*?Table="\[(fact_sale\w*)\]" Index="\[(\w+)\]"', xml)
    return {"dop": re.findall(r'DegreeOfParallelism="(\d+)"', xml)[:1], "serial_reason": re.findall(r'NonParallelPlanReason="(\w+)"', xml)[:1],
            "fact_index": sorted({s[1] for s in scans}), "fact_access": sorted({o for o in ops if "Scan" in o or "Seek" in o}),
            "batch_operators": len(re.findall(r'ActualExecutionMode="Batch"', xml)), "operators": len(ops),
            "missing_index": "MissingIndex " in xml, "spills": xml.count("SpillToTempDb"),
            "grant_mb": [round(int(x) / 1024) for x in re.findall(r'GrantedMemory="(\d+)"', xml)[:1]]}


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    with connect() as c:
        if mode == "build":
            build(c)
        elif mode == "drop":
            run(c, f"DROP TABLE IF EXISTS {ROW}")
            run(c, "DROP SCHEMA IF EXISTS tune")
        elif mode == "run":
            run(c, f"UPDATE STATISTICS {ROW}; UPDATE STATISTICS {COL}")
            queries = [q.strip() for q in (ROOT / "sql" / "tuning_queries.sql").read_text(encoding="utf-8").split("\nGO\n")]
            log, plans, answers = [], {}, {}
            tables = [("rowstore", ROW), ("columnstore", COL)]
            for i, q in enumerate(queries, 1):
                for cache in ("cold", "warm"):
                    if cache == "warm":  # one unrecorded run each, to fill the cache and the plan cache
                        order = [t for t in tables for _ in range(RUNS + 1)]
                    else:
                        order = tables * RUNS
                    seen = {}
                    for label, table in order:
                        if cache == "cold":
                            run(c, "CHECKPOINT")
                            run(c, "DBCC DROPCLEANBUFFERS WITH NO_INFOMSGS")
                        m, rows = measure(c, q.replace("{T}", table))
                        assert answers.setdefault(i, rows) == rows, f"Q{i}: the two tables disagree"
                        seen[label] = seen.get(label, 0) + 1
                        if cache == "cold" or seen[label] > 1:
                            log.append({"query": f"Q{i}", "table": label, "cache": cache,
                                        "run": seen[label] - (cache == "warm"), **m})
                for label, table in tables:
                    plans[f"Q{i} {label}"] = plan(c, q.replace("{T}", table), f"q{i}_{label}")
                print(f"Q{i}", {(k, t): statistics.median(r["elapsed_ms"] for r in log if (r["query"], r["table"], r["cache"]) == (f"Q{i}", t, k))
                                for k in ("cold", "warm") for t in ("rowstore", "columnstore")}, flush=True)
            with (ROOT / "docs" / "tuning_runs.csv").open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, list(log[0]), lineterminator="\n")
                w.writeheader()
                w.writerows(log)
            (INTERIM / "tuning.json").write_text(json.dumps({"storage": storage(c), "plans": plans}, indent=1))
        else:
            print(__doc__)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
