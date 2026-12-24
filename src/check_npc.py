"""Phase 2 checks on the NPC transcription: month coverage per cell, minimums, and no saved pages or listings.

Usage: python src/check_npc.py [--sample]   (--sample re-reads 10 pages from NPC and compares; saves nothing)
"""
import collections
import csv
import json
import re
import sys
import time

import requests

import ingest_npc
from ingest_common import INTERIM, RAW, ROOT

MONTHS = ["2026-09", "2026-10", "2026-11"]
ROW_KEYS = {"month", "Figure", "Gross yield", "Typical range", "Listings", "On last month", "On a year ago",
            "Released", "Notes", "Link"}
PAGE_KEYS = {"path", "accessed", "months", "cells", "areas", "lists_all_cells", "redirected", "old_layout"}
HTML = re.compile(rb"<!doctype|<html|<body|<div|<table|<a href", re.I)
LISTING = re.compile(rb"live listing|per sqm|C of O|/property/|tel:|whatsapp|mailto:", re.I)


def coverage() -> None:
    with (INTERIM / "npc_lagos.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    cells = collections.defaultdict(dict)
    for r in rows:
        cells[r["measure"], r["area_slug"], r["home_type"], r["bedrooms"]][r["month"]] = r
    print(f"{len(rows)} rows, {len(cells)} cells, rows per month:", dict(collections.Counter(r["month"] for r in rows)))
    groups = {"area x bedroom": lambda k: k[1] != "lagos" and k[3] != "all",
              "area, all sizes": lambda k: k[1] != "lagos" and k[3] == "all", "Lagos state": lambda k: k[1] == "lagos"}
    for name, test in groups.items():
        for measure in ("asking_price", "asking_rent_per_year"):
            c = {k: v for k, v in cells.items() if test(k) and k[0] == measure}
            n = {i: sum(len(v) == i for v in c.values()) for i in (3, 2, 1)}
            ok = {m: sum(len(v) == 3 and all(r[m] == "True" for r in v.values()) for v in c.values())
                  for m in ("meets_min_20", "meets_min_100")}
            print(f"{name:16} {measure:21} cells {len(c):4} | 3 months {n[3]:4} | 2 {n[2]:3} | 1 {n[1]:3} | "
                  f"min 20 in all months {ok['meets_min_20']:4} | min 100 {ok['meets_min_100']:4}")
    gaps = collections.Counter(tuple(m for m in MONTHS if m not in v) for v in cells.values() if len(v) < 3)
    print("missing months:", dict(gaps))
    good = {k for k, v in cells.items() if len(v) == 3 and all(r["meets_min_100"] == "True" for r in v.values())}
    pairs = {k[1:] for k in good if k[0] == "asking_price"} & {k[1:] for k in good if k[0] != "asking_price"}
    typed = {p for p in pairs if p[1] != "all"}
    print(f"yield cells (100+ both sides, all months): {len(typed)}, of which area x bedroom "
          f"{sum(p[2] != 'all' and p[0] != 'lagos' for p in typed)}, areas {len({p[0] for p in typed} - {'lagos'})}")


def repeated_pages() -> list[str]:
    """Pages whose month rows equal another page's: a sign that a request was redirected to a wider page."""
    with (RAW / "npc" / "index_rows.jsonl").open(encoding="utf-8") as f:
        pages = {p["path"]: p for p in map(json.loads, f)}
    seen = collections.defaultdict(list)
    for path, p in pages.items():
        key = json.dumps([[m["month"], m["Figure"], m["Listings"], m["Typical range"]]
                          for m in p["months"] if m["month"] in MONTHS and "₦" in m["Figure"]])
        if key != "[]":
            seen[path.split("/")[0], key].append(path)
    return [" = ".join(v) for v in seen.values() if len(v) > 1]


def sample_unchanged(size: int = 10) -> bool:
    """Re-read a fixed, evenly spread sample of pages and compare every published row with the extracted one."""
    with (RAW / "npc" / "index_rows.jsonl").open(encoding="utf-8") as f:
        pages = {p["path"]: p for p in map(json.loads, f)}
    usable = sorted(path for path, p in pages.items() if p["months"])
    chosen = [usable[i * len(usable) // size] for i in range(size)]
    fields, changed = ("month", "Figure", "Typical range", "Listings", "Released"), []
    for path in chosen:
        time.sleep(ingest_npc.PAUSE)
        r = requests.get(ingest_npc.BASE + path, headers={"User-Agent": "portfolio-research-script/1.0"}, timeout=40)
        r.raise_for_status()
        r.encoding = "utf-8"
        new = [[m[k] for k in fields] for m in ingest_npc.parse_months(r.text) if m["month"] in MONTHS]
        old = [[m[k] for k in fields] for m in pages[path]["months"] if m["month"] in MONTHS]
        print(" ", "same   " if new == old else "CHANGED", path)
        if new != old:
            changed.append(path)
    print(f"sample re-read: {len(chosen)} pages, {len(changed)} changed")
    return not changed


def nothing_saved() -> bool:
    scanned, bad = 0, []
    for folder in (RAW / "npc", INTERIM, ROOT / "docs", ROOT / "data"):
        for p in folder.rglob("*"):
            if p.is_file() and p.suffix in {".jsonl", ".json", ".csv", ".txt", ".log", ".html", ".htm", ".md"} \
                    and "ppd" not in p.parts and "ukhpi" not in p.parts:
                scanned += 1
                data = p.read_bytes()
                if HTML.search(data) or (p.name in ("index_rows.jsonl", "npc_lagos.csv") and LISTING.search(data)):
                    bad.append(p.name)
    with (RAW / "npc" / "index_rows.jsonl").open(encoding="utf-8") as f:
        pages = list({p["path"]: p for p in map(json.loads, f)}.values())
    extra = {k for p in pages for k in p} - PAGE_KEYS | {k for p in pages for m in p["months"] for k in m} - ROW_KEYS
    longest = max(len(v) for p in pages for m in p["months"] for v in m.values())
    print(f"text files scanned {scanned}; with HTML or listing text: {bad or 'none'}; pages in cache {len(pages)}; "
          f"unexpected fields: {extra or 'none'}; longest stored value {longest} characters")
    return not bad and not extra


if __name__ == "__main__":
    if "--sample" in sys.argv:
        sys.exit(0 if sample_unchanged() else 1)
    coverage()
    print("pages with identical figures:", repeated_pages() or "none")
    sys.exit(0 if nothing_saved() else 1)
