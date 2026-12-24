import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from download_ppd import s3_etag
from ppd_schema import COLUMNS, read_csv_sql


def test_s3_etag_multipart(tmp_path):
    f = tmp_path / "x"
    f.write_bytes(b"a" * 10 + b"b" * 5)
    parts = hashlib.md5(b"a" * 10).digest() + hashlib.md5(b"b" * 5).digest()
    assert s3_etag(f, part=10) == hashlib.md5(parts).hexdigest() + "-2"


def test_ppd_layout_reads_headerless_csv(tmp_path):
    import duckdb
    f = tmp_path / "pp-2024.csv"
    f.write_text('"{A}","100000","2024-01-05 00:00","AB1 2CD","D","N","F","1","","HIGH ST, ""OLD""","",'
                 '"TOWN","DIST","COUNTY","A","A"\n', encoding="utf-8")
    row = duckdb.execute(f"SELECT * EXCLUDE filename FROM {read_csv_sql([f.as_posix()])}").fetchone()
    assert len(COLUMNS) == len(row) == 16
    assert row[1] == 100000 and row[9] == 'HIGH ST, "OLD"' and row[15] == "A"
