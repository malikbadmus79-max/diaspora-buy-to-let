"""Fails if git tracks an archived update file or any other file holding Price Paid address data."""
import csv
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ADDRESS = {"postcode", "paon", "saon", "street", "locality", "town", "district", "county"}
NAMES = re.compile(r"(^|/)ppd/|(^|/)pp-[^/]*\.(csv|txt)$|price_paid_address|monthly-update|(^|/)\d{4}-\d{2}_[^/]*\.csv$|(^|/)sql_load/|(^|/)\.env", re.I)
DATA = {".parquet", ".duckdb", ".xlsx", ".xls", ".zip", ".gz", ".bak", ".mdf"}  # data files that cannot be read as text
SALE = re.compile(r"\{?[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}\}?\W+\d+\W+\d{4}-\d\d-\d\d", re.I)  # ID, price, date: a sale row
POSTCODE = re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]? \d[A-Z]{2}\b")


def tracked(repo: Path) -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=repo, capture_output=True, check=True).stdout
    return [n for n in out.decode("utf-8").split("\0") if n]


def address_files(repo: Path) -> dict[str, str]:
    """Tracked files that are, or look like, address data, with the reason."""
    bad = {}
    for name in tracked(repo):
        path = repo / name
        if NAMES.search(name):
            bad[name] = "name"
        elif path.suffix.lower() in DATA:
            bad[name] = "data file"
        elif path.exists():
            text = path.read_text(encoding="utf-8", errors="replace")
            header = {c.strip().lower() for c in next(csv.reader(text.splitlines()[:1]), [])} if path.suffix == ".csv" else set()
            if header & ADDRESS:
                bad[name] = "address column"
            elif SALE.search(text) or (path.suffix == ".csv" and POSTCODE.search(text)):
                bad[name] = "sale row or postcode"
    return bad


def test_no_address_file_is_tracked():
    assert len(tracked(ROOT)) > 40
    assert address_files(ROOT) == {}


def test_address_files_on_this_computer_are_ignored():
    names = ["data/raw/ppd/pp-2024.csv", "data/raw/ppd/monthly/2026-10_3634c618234d.csv", "data/interim/price_paid_address.parquet",
             "docs/pp-2024.csv", "docs/2026-11_abcdef123456.csv", "docs/pp-monthly-update-new-version.csv", "src/ppd/x.txt"]
    out = subprocess.run(["git", "check-ignore", "--no-index", *names], cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert out == names


@pytest.mark.parametrize("name,text", [
    ("data/raw/ppd/monthly/2026-10_abc.csv", "x"), ("docs/pp-2024.csv", "x"), ("docs/a.parquet", "x"),
    ("docs/sales.csv", "price,postcode\n1,\n"), ("docs/notes.csv", "a,b\n1,ZZ9 9ZZ\n"),
    ("docs/extract.md", "{00000000-0000-0000-0000-" + "000000000000}\",\"250000\",\"2024-05-04 00:00\"")])
def test_the_check_catches_a_forced_file(tmp_path, name, text):
    """Even when a file is added with --force, past the ignore rules."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / name).write_text(text, encoding="utf-8")
    (tmp_path / "ok.csv").write_text("month,value\n2026-10,5\n", encoding="utf-8")
    subprocess.run(["git", "add", "--force", "."], cwd=tmp_path, check=True, capture_output=True)
    assert list(address_files(tmp_path)) == [name]


def test_readme_style_and_links():
    """Plain style, a short first part, no contact details, and every local link and picture exists."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert not re.search("[*;\u2013\u2014]", text)
    assert len(re.sub(r"\]\([^)]*\)", "]", text.split("## How to reproduce")[0]).replace("|", " ").replace("---", "").split()) <= 750
    assert not re.search(r"[\w.]+@[\w-]+\.\w+", text)
    for link in re.findall(r"\]\(([^)]+)\)", text):
        assert link.startswith("https://") or (ROOT / link.split("#")[0]).exists(), link
