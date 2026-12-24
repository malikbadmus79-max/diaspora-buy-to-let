"""Transcribe Nigeria Property Centre's published Lagos index figures, September-November 2026.

Source: published Market Data pages, CC BY 4.0, automated reading allowed at a reasonable rate.
Opens only the Lagos state page, the area pages it lists, and the type/bedroom pages those list. Cells
without a November figure are opened too, as they may have one for September or October; cells that NPC
shows as empty with no label have never had a figure and are skipped. One request at a time with a pause. No listing pages are opened, and page
HTML is never saved, because pages also show live listings; only the index rows are kept.

Usage: python src/ingest_npc.py [--refresh | --offline]
  --offline  rebuild the CSV from the figures already extracted; stops rather than open any page
"""
import csv
import html
import json
import re
import sys
import time
from datetime import date, datetime
from decimal import Decimal

import requests

from ingest_common import INTERIM, RAW, log_vintage, timed

BASE = "https://nigeriapropertycentre.com/market-trends/average-prices/"
CACHE = RAW / "npc" / "index_rows.jsonl"  # one line per page already read
OUT = INTERIM / "npc_lagos.csv"
MONTHS = {"2026-09", "2026-10", "2026-11"}
REBUILT = {"2026-09", "2026-10"}  # NPC rebuilt these months from archived listings and labels them "Reconstructed"
PAUSE = 1.5
HAS_HISTORY = re.compile(r"₦|Not enough listings for|Not available for")
MULT = {"": 1, "K": 10**3, "M": 10**6, "B": 10**9}
FIELDS = ["month", "area_slug", "area", "home_type", "bedrooms", "measure", "value_ngn", "listing_count",
          "range_low_ngn", "range_high_ngn", "npc_gross_yield_pct", "npc_label", "rebuilt_from_archive",
          "is_three_month_figure", "small_sample", "meets_min_20", "meets_min_100", "npc_release_date",
          "source_url", "date_accessed"]


def text(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def naira(s: str) -> int | None:
    m = re.fullmatch(r"₦([\d,.]+)([KMB]?)", s.strip())
    return int(Decimal(m[1].replace(",", "")) * MULT[m[2]]) if m else None


def parse_months(page: str) -> list[dict]:
    """Rows of the 'Month by month' table, read by column header."""
    start = page.index("Month by month")
    table = page[page.index("<table", start):page.index("</table>", start)]
    head = [text(x) for x in re.findall(r"(?s)<th\b[^>]*>(.*?)</th>", table)]
    rows = []
    for month, body in re.findall(r'(?s)<tr[^>]*data-release-anchor="release-(\d{4}-\d{2})"[^>]*>(.*?)</tr>', table):
        cells = [text(x) for x in re.findall(r"(?s)<td\b[^>]*>(.*?)</td>", body)]
        rows.append({"month": month, **dict(zip(head[1:], cells[1:]))})
    return rows


def parse_links(page: str, market: str) -> list[str]:
    """Type/bedroom pages in the breakdown that have, or may have had, a figure."""
    out = []
    pattern = rf'(?s)<a href="{re.escape(BASE)}({market}/(?:flats-apartments|houses)/lagos[^"#]*)"[^>]*>(.*?)</a>'
    for path, body in re.findall(pattern, page):
        if HAS_HISTORY.search(text(body)) and re.search(r"All sizes|\d bedrooms?", text(body)) and path not in out:
            out.append(path)
    return out


def parse_areas(page: str, market: str) -> dict[str, str]:
    """Areas in the Lagos localities table that have, or may have had, a figure."""
    out = {}
    for row in re.findall(r"(?s)<tr\b[^>]*>(.*?)</tr>", page):
        m = re.search(rf'(?s)<a href="{re.escape(BASE)}({market}/lagos/[a-z-]+)"[^>]*>(.*?)</a>', row)
        if m and HAS_HISTORY.search(text(row)):
            out[m[1]] = text(m[2])
    return out


def main() -> int:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    if "--refresh" in sys.argv:
        CACHE.unlink(missing_ok=True)
    pages = {}
    if CACHE.exists():
        pages = {p["path"]: p for p in map(json.loads, CACHE.read_text(encoding="utf-8").splitlines())}
    session = requests.Session()
    session.headers["User-Agent"] = "portfolio-research-script/1.0"

    def read(path: str) -> dict:
        lists_pages = path.split("?")[0].split("/")[1] == "lagos"  # state or area page
        if path in pages and (not lists_pages or pages[path].get("lists_all_cells")):
            return pages[path]
        if "--offline" in sys.argv:
            raise SystemExit(f"--offline: {path} has not been extracted yet")
        for attempt in range(6):
            time.sleep(PAUSE * (1 + 3 * attempt))
            try:
                r = session.get(BASE + path, timeout=40)
            except requests.RequestException:
                continue
            if r.status_code in (401, 403, 429):
                raise SystemExit(f"NPC refused the request ({r.status_code}); stopping")
            if r.status_code == 200:
                break
        else:
            raise SystemExit(f"could not read {path}")
        r.encoding = "utf-8"
        market = path.split("/")[0]
        # NPC redirects an area or cell with no figures to a wider page, whose numbers must not be used
        redirected = r.url != BASE + path
        # Cells never in the new index still get an old-layout page from the previous method: not used either
        old_layout = "Month by month" not in r.text and "13-month history" in r.text
        page = {"path": path, "accessed": date.today().isoformat(), "redirected": redirected,
                "old_layout": old_layout, "months": [] if redirected or old_layout else parse_months(r.text)}
        if redirected:
            page |= {"lists_all_cells": True, "cells": []}
        elif lists_pages:  # also holds the lists to follow
            page["lists_all_cells"] = True
            page["cells"] = parse_links(r.text, market)
            if path == f"{market}/lagos":
                page["areas"] = parse_areas(r.text, market)
        pages[path] = page
        with CACHE.open("a", encoding="utf-8") as f:
            f.write(json.dumps(page, ensure_ascii=False) + "\n")
        if len(pages) % 25 == 0:
            print(len(pages), "pages", flush=True)
        return page

    with timed("npc"):
        names, order = {"lagos": "Lagos (state)"}, []
        for market in ("for-sale", "for-rent"):
            state = read(f"{market}/lagos")
            names |= {p.rsplit("/", 1)[1]: n for p, n in state["areas"].items()}
            for path in [f"{market}/lagos", *state["areas"]]:
                order += [path, *read(path)["cells"]]
        rows = []
        for path in order:
            page = read(path)
            where, _, beds = path.partition("?bedrooms=")
            parts = where.split("/")
            slug = parts[-1]
            home = {"flats-apartments": "flat", "houses": "house"}.get(parts[1], "all")
            for m in page["months"]:
                if m["month"] not in MONTHS or naira(m["Figure"]) is None:
                    continue
                count = int(m["Listings"].replace(",", ""))
                low, _, high = m["Typical range"].partition("–")
                notes, pct = m["Notes"], m.get("Gross yield", "").rstrip("%")
                pooled = "3-month figure" in notes
                rebuilt = m["month"] in REBUILT
                if rebuilt != ("Reconstructed" in notes):
                    raise SystemExit(f"{path} {m['month']}: NPC's label no longer matches the rebuilt months")
                rows.append(dict(zip(FIELDS, [
                    m["month"], slug, names[slug], home, beds or "all",
                    "asking_price" if parts[0] == "for-sale" else "asking_rent_per_year",
                    naira(m["Figure"]), count, naira(low), naira(high),
                    pct if re.fullmatch(r"[\d.]+", pct) else "", "" if notes == "—" else notes,
                    rebuilt, pooled, count < 100, count >= 20 and not pooled,
                    count >= 100 and not pooled, datetime.strptime(m["Released"], "%d %b %Y").date().isoformat(),
                    BASE + path + f"#release-{m['month']}", page["accessed"]])))
        with OUT.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, FIELDS, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    log_vintage("NPC monthly index, Lagos", OUT, BASE, "Sep-Nov 2026 (method v2); November released 2026-12-11",
                len(rows), "no; Sep and Oct rebuilt from archive", OUT.name,
                max(p["accessed"] for p in pages.values()))
    print(len(rows), "rows from", len(order), "pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
