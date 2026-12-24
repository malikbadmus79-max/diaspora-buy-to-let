"""Lagos indicative gross yields: which areas qualify, and November only against the September-November average.

Rule: flats or houses (never both together), 100 or more listings for BOTH price and rent in every snapshot
month, and no NPC "3-month figures". Nothing is imputed: an area that misses the rule has no yield.
Source: Nigeria Property Centre monthly index, CC BY 4.0. Yields are calculated by this project.

Outputs: docs/lagos_yield_sensitivity.csv and docs/lagos_yield_coverage.md
Usage: python src/lagos_yields.py
"""
import collections
import csv
import statistics

from ingest_common import INTERIM, ROOT

MONTHS = ("2026-09", "2026-10", "2026-11")
PRICE, RENT = "asking_price", "asking_rent_per_year"


def load() -> list[dict]:
    with (INTERIM / "npc_lagos.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def cells(rows: list[dict]) -> dict:
    out = collections.defaultdict(dict)
    for r in rows:
        if r["home_type"] != "all":
            out[r["area_slug"], r["home_type"], r["bedrooms"]][r["measure"], r["month"]] = r
    return out


def yields(rows: list[dict]) -> list[dict]:
    out = []
    for (slug, home, beds), c in cells(rows).items():
        if any((m, d) not in c or c[m, d]["meets_min_100"] != "True" for m in (PRICE, RENT) for d in MONTHS):
            continue
        rent, price = ([int(c[m, d]["value_ngn"]) for d in MONTHS] for m in (RENT, PRICE))
        nov, avg = 100 * rent[2] / price[2], 100 * sum(rent) / sum(price)
        out.append({"area_slug": slug, "area": c[PRICE, MONTHS[2]]["area"], "home_type": home, "bedrooms": beds,
                    "yield_nov_pct": nov, "yield_avg_pct": avg, "difference_pp": nov - avg,
                    "min_listings": min(int(r["listing_count"]) for r in c.values())})
    return sorted(out, key=lambda r: (r["area_slug"] != "lagos", r["area"], r["home_type"], r["bedrooms"]))


def why_excluded(slug: str, by_cell: dict) -> str:
    """Closest an area came: its best cell's smallest listing count over both sides and all months."""
    own = {k: c for k, c in by_cell.items() if k[0] == slug}
    full = {k: min(int(r["listing_count"]) for r in c.values()) for k, c in own.items()
            if len(c) == 6 and all(r["is_three_month_figure"] == "False" for r in c.values())}
    if full:
        (_, home, beds), n = max(full.items(), key=lambda x: x[1])
        size = "all sizes" if beds == "all" else f"{beds}-bedroom"
        return f"Too few listings. Closest: {home}s, {size}, with {n} in the weakest month and side"
    sides = {m for c in own.values() for m, _ in c}
    if PRICE not in sides or RENT not in sides:
        return f"No flat or house {'price' if PRICE not in sides else 'rent'} published" if sides else \
            "No flat or house figures published"
    return "No flat or house size has both price and rent in all three months"


def main() -> None:
    rows = load()
    by_cell, found = cells(rows), yields(rows)
    names = {r["area_slug"]: r["area"] for r in rows if r["area_slug"] != "lagos"}
    included = {r["area_slug"] for r in found} - {"lagos"}
    fields = ["area", "home_type", "bedrooms", "yield_nov_pct", "yield_avg_pct", "difference_pp", "min_listings"]
    with (ROOT / "docs" / "lagos_yield_sensitivity.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows({**r, **{k: f"{r[k]:.2f}" for k in fields[3:6]}} for r in found)
    gap = [r["difference_pp"] for r in found]
    size = sorted(abs(g) for g in gap)
    big = sorted(found, key=lambda r: -abs(r["difference_pp"]))[:5]
    ranks = [sorted(found, key=lambda r: -r[k]) for k in ("yield_nov_pct", "yield_avg_pct")]
    top = len({(r["area"], r["home_type"], r["bedrooms"]) for r in ranks[0][:10]}
              & {(r["area"], r["home_type"], r["bedrooms"]) for r in ranks[1][:10]})
    label = {"all": "all sizes"}
    lines = [
        "# Lagos yields: areas covered and sensitivity", "",
        "Made by `src/lagos_yields.py`. Source: [Nigeria Property Centre](https://nigeriapropertycentre.com/market-trends/"
        "average-prices) monthly index, September-November 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). "
        "Yields are calculated by this project from NPC's published asking prices and rents.", "",
        "## Rule", "",
        "A Lagos indicative gross yield is shown only when **both** the asking price and the asking rent have **100 or more "
        "listings in every snapshot month**, for flats or houses separately. NPC's \"3-month figures\" do not count.", "",
        "**Nothing is imputed.** An area that misses the rule has no yield: no estimate, no borrowed figure from a "
        "neighbour, and no zero.", "",
        f"## Included: {len(included)} areas", "", "| Area | Flats | Houses |", "|---|---|---|"]
    for slug in sorted(included, key=names.get):
        def beds(home):
            b = [r["bedrooms"] for r in found if r["area_slug"] == slug and r["home_type"] == home]
            sized = [x for x in b if x != "all"]
            return (", ".join(sized) + " bed" + ("; all sizes" if "all" in b else "") if sized else
                    "all sizes only" if b else "-")
        lines.append(f"| {names[slug]} | {beds('flat')} | {beds('house')} |")
    excluded = sorted(set(names) - included, key=names.get)
    lines += ["", "Lagos state is also shown, as the overall figure.", "", f"## Excluded: {len(excluded)} areas", "",
              "| Area | Why |", "|---|---|"]
    lines += [f"| {names[s]} | {why_excluded(s, by_cell)} |" for s in excluded]
    lines += [
        "", "These areas can still have an asking price or rent, where that figure has 20 or more listings in every month.",
        "", "## Sensitivity: November only against the three-month average", "",
        "NPC rebuilt September and October from archived listings, so this tests whether those two months drive the yields. "
        f"All {len(found)} cells are in [lagos_yield_sensitivity.csv](lagos_yield_sensitivity.csv).", "",
        "| Measure | Result |", "|---|---:|", f"| Cells compared | {len(found)} |",
        f"| Typical gap (median, ignoring direction) | {statistics.median(size):.2f} percentage points |",
        f"| Average gap, with direction | {statistics.mean(gap):+.2f} |",
        f"| Cells within 0.25 points | {sum(s <= .25 for s in size)} |",
        f"| Largest gap | {size[-1]:.2f} |",
        f"| Top-10 cells that are the same on both measures | {top} |", "",
        "**Largest gaps**", "", "| Cell | November only | Sep-Nov average | Gap |", "|---|---:|---:|---:|"]
    lines += [f"| {r['area']}, {r['home_type']}s, {label.get(r['bedrooms'], r['bedrooms'] + ' bed')} | "
              f"{r['yield_nov_pct']:.2f}% | {r['yield_avg_pct']:.2f}% | {r['difference_pp']:+.2f} |" for r in big]
    lines += ["", "**Lagos state**", "", "| Cell | November only | Sep-Nov average | Gap |", "|---|---:|---:|---:|"]
    lines += [f"| {r['home_type'].title()}s, {label.get(r['bedrooms'], r['bedrooms'] + ' bed')} | {r['yield_nov_pct']:.2f}% | "
              f"{r['yield_avg_pct']:.2f}% | {r['difference_pp']:+.2f} |" for r in found if r["area_slug"] == "lagos"]
    (ROOT / "docs" / "lagos_yield_coverage.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(found)} yields, {len(included)} areas included, {len(excluded)} excluded")


if __name__ == "__main__":
    main()
