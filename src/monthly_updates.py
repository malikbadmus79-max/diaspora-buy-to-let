"""Log and archive of HM Land Registry monthly update files, so that a full rebuild can apply them again.

HM Land Registry reuses one file name every month, so each file is copied to data/raw/ppd/monthly before it is applied.
docs/monthly_updates.csv lists the files in the order they were applied. It is in git; the files are not.
"""
import csv
import shutil
from pathlib import Path

from ingest_common import RAW, ROOT, pull_date, sha256
from warehouse import one, run, stage_monthly

LOG = ROOT / "docs" / "monthly_updates.csv"
ARCHIVE = RAW / "ppd" / "monthly"
FIELDS = ["file_month", "source_file", "release_date", "pull_date", "sha256", "archive"]


def read_log(log: Path = LOG) -> list[dict]:
    if not log.exists():
        return []
    with log.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def archive(path: Path, month: str, released: str, folder: Path = ARCHIVE) -> dict:
    """Keep a copy under a name of its own and describe it."""
    digest = sha256(path)
    folder.mkdir(parents=True, exist_ok=True)
    copy = folder / f"{month}_{digest[:12]}.csv"
    if not copy.exists():
        shutil.copy2(path, copy)
    try:
        place = copy.relative_to(ROOT).as_posix()
    except ValueError:  # a test folder outside the project
        place = copy.as_posix()
    return {"file_month": f"{month}-01", "source_file": path.name, "release_date": released,
            "pull_date": pull_date(path), "sha256": digest, "archive": place}


def record(update: dict, log: Path = LOG) -> None:
    """Add the file to the log once, however often it is applied."""
    rows = read_log(log)
    if all(r["sha256"] != update["sha256"] or r["file_month"] != update["file_month"] for r in rows):
        with log.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, FIELDS, lineterminator="\n")
            w.writeheader()
            w.writerows([*rows, update])


def apply_update(c, con, update: dict, refresh: bool) -> int:
    staged = stage_monthly(c, con, ROOT / update["archive"])
    run(c, "EXEC etl.merge_sales_monthly ?, ?, ?, ?, ?, ?", update["file_month"], update["source_file"], update["sha256"],
        update["release_date"], update["pull_date"], int(refresh))
    run(c, "TRUNCATE TABLE stg.sale")
    return staged


def checked_updates(c, yearly_month: str, log: Path = LOG) -> list[dict]:
    """The updates a rebuild must apply. Checked before anything is dropped.

    A missing file is skipped, with a message, if the yearly files already include its month: a fresh copy of the project has the log but
    not the files. Stops if a missing file holds newer sales, if a file has changed, or if the warehouse holds an update not in the log.
    """
    updates, missing = read_log(log), []
    for u in updates:
        path = ROOT / u["archive"]
        month = u["file_month"][:7]
        if not path.exists():
            if u["file_month"] > yearly_month:
                raise SystemExit(f"monthly update {month}: {u['archive']} is missing, and the yearly files stop at {yearly_month[:7]}. "
                                 "Download the yearly files again; nothing was dropped")
            print(f"  monthly update {month} skipped: {u['archive']} is not on this computer. The yearly files already include it", flush=True)
            missing.append(u)
        elif sha256(path) != u["sha256"]:
            raise SystemExit(f"monthly update {month}: {u['archive']} has changed; nothing was dropped")
    if one(c, "SELECT OBJECT_ID('etl.load_log')"):
        loaded = {r[0] for r in c.execute("SELECT DISTINCT v.sha256 FROM etl.load_log l JOIN dw.dim_source_version v "
                                          "ON v.source_version_key = l.source_version_key WHERE l.load_type = 'monthly' "
                                          "AND l.file_month > ?", yearly_month)}
        if loaded - {u["sha256"] for u in updates}:
            raise SystemExit("the warehouse holds a monthly update that is not in the log; nothing was dropped")
    # Yearly files newer than an update already include it, and applying it would undo later changes
    return [u for u in updates if u["file_month"] >= yearly_month and u not in missing]


def apply_all(c, con, updates: list[dict]) -> None:
    for u in updates:
        print(f"  monthly update {u['file_month'][:7]}: {apply_update(c, con, u, refresh=False):,} rows", flush=True)
