"""Shared helpers for the ingest scripts: paths, downloads, hashing, data-vintage log and timing."""
import csv
import hashlib
import json
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
VINTAGE = ROOT / "docs" / "data_vintage.csv"
TIMINGS = INTERIM / "ingest_timings.json"
FIELDS = ["dataset", "source_file", "source_url", "release", "sha256", "bytes", "rows", "pull_date",
          "provisional", "output"]


def ensure(path: Path, url: str) -> Path:
    """Download a file only if it is missing. Delete the local file to pull a new copy."""
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    for attempt in range(5):
        try:
            with requests.get(url, stream=True, timeout=60) as r:
                r.raise_for_status()
                with tmp.open("wb") as f:
                    for block in r.iter_content(1 << 20):
                        f.write(block)
            tmp.replace(path)
            return path
        except requests.RequestException:
            if attempt == 4:
                raise
            time.sleep(3 * (attempt + 1))
    return path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def pull_date(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).date().isoformat()


def log_vintage(dataset: str, path: Path, url: str, release: str, rows: int, provisional: str, output: str,
                pulled: str | None = None, log: Path = VINTAGE) -> None:
    """Insert or replace one line, keyed by dataset and source file, so reruns do not add duplicates."""
    lines = {}
    if log.exists():
        with log.open(encoding="utf-8", newline="") as f:
            lines = {(r["dataset"], r["source_file"]): r for r in csv.DictReader(f)}
    lines[(dataset, path.name)] = {
        "dataset": dataset, "source_file": path.name, "source_url": url, "release": release,
        "sha256": sha256(path), "bytes": path.stat().st_size, "rows": rows,
        "pull_date": pulled or pull_date(path), "provisional": provisional, "output": output}
    with log.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(lines[k] for k in sorted(lines))


@contextmanager
def timed(step: str):
    start = time.perf_counter()
    yield
    seconds = round(time.perf_counter() - start, 1)
    log = json.loads(TIMINGS.read_text()) if TIMINGS.exists() else {}
    log[step] = seconds
    TIMINGS.write_text(json.dumps(log, indent=1, sort_keys=True))
    print(f"{step}: {seconds} s", flush=True)


def write_parquet(con, query: str, name: str) -> int:
    """Write to a temporary name first, so a failed run never leaves a half-written output."""
    out, tmp = INTERIM / name, INTERIM / (name + ".tmp")
    con.execute(f"COPY ({query}) TO '{tmp.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
    tmp.replace(out)
    return con.execute(f"SELECT count(*) FROM '{out.as_posix()}'").fetchone()[0]
