"""Local authority codes, 2011 to 2025, mapped to April 2023 boundaries, from ONS Open Geography lookups.

Output: geography_codes.parquet, one row per code ever used -> 2023 code, name and region.
The script stops if a code has more than one successor, so nothing is assigned by guesswork.
"""
import json
import time

import duckdb
import requests

from ingest_common import INTERIM, RAW, log_vintage, timed, write_parquet

BASE = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/{}/FeatureServer/0/query"
QUERY = {"where": "1=1", "outFields": "*", "returnGeometry": "false", "f": "json"}
SERVICES = {"LAD23_RGN23_EN_LU": "April 2023 authorities to regions", "LAD_APR_2023_UK_NC": "April 2023 names and codes",
            "LAD11_LAD21_EW_LU": "2011 to 2021 authorities", "LAD22_LAD23_UK_LU_v1": "2022 to 2023 authorities",
            "LAD24_LAD25_UK_LU_v2": "2024 to 2025 authorities"}
WALES = ("W92000004", "Wales")


def fetch(name: str) -> list[dict]:
    path = RAW / "ons" / "geography" / f"{name}.json"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(6):
            try:
                r = requests.get(BASE.format(name), params=QUERY, timeout=30)
                r.raise_for_status()
                reply = r.json()
                break
            except requests.RequestException:
                if attempt == 5:
                    raise
                time.sleep(3)
        if "features" not in reply or reply.get("exceededTransferLimit"):
            raise SystemExit(f"{name}: incomplete reply")
        path.write_text(json.dumps([f["attributes"] for f in reply["features"]], ensure_ascii=False), encoding="utf-8")
    rows = json.loads(path.read_text(encoding="utf-8"))
    log_vintage("ONS local authority lookups", path, BASE.format(name) + "?where=1%3D1&outFields=*&f=json",
                SERVICES[name], len(rows), "no", "geography_codes.parquet")
    return rows


def main() -> None:
    with timed("geography"):
        data = {n: fetch(n) for n in SERVICES}
        ew = ("E", "W")
        region = {r["LAD23CD"]: (r["RGN23CD"], r["RGN23NM"]) for r in data["LAD23_RGN23_EN_LU"]}
        name = {r["LAD23CD"]: r["LAD23NM"] for r in data["LAD_APR_2023_UK_NC"] if r["LAD23CD"].startswith(ew)}

        def pairs(rows, old, new):
            out = {}
            for r in rows:
                if r[f"{old}CD"] and r[f"{old}CD"].startswith(ew):
                    out.setdefault(r[f"{old}CD"], set()).add(r[f"{new}CD"])
            many = {k: v for k, v in out.items() if len(v) > 1}
            if many:
                raise SystemExit(f"{old} to {new}: codes with more than one successor: {many}")
            return {k: next(iter(v)) for k, v in out.items()}

        to23 = pairs(data["LAD22_LAD23_UK_LU_v1"], "LAD22", "LAD23")
        codes = {c: c for c in name} | to23
        for old, new in pairs(data["LAD11_LAD21_EW_LU"], "LAD11", "LAD21").items():
            codes[old] = codes[new]  # nothing changed between the 2021 and 2022 lists
        for old, new in pairs(data["LAD24_LAD25_UK_LU_v2"], "LAD24", "LAD25").items():
            codes[new] = codes[old]  # newer codes go back to 2023
        old_names = {}
        for rows, y in ((data["LAD11_LAD21_EW_LU"], "LAD11"), (data["LAD11_LAD21_EW_LU"], "LAD21"),
                        (data["LAD22_LAD23_UK_LU_v1"], "LAD22"), (data["LAD24_LAD25_UK_LU_v2"], "LAD25")):
            old_names |= {r[f"{y}CD"]: r[f"{y}NM"] for r in rows}
        table = [(c, name.get(c) or old_names[c], n, name[n], *region.get(n, WALES), c == n) for c, n in sorted(codes.items())]
        con = duckdb.connect()
        con.execute("CREATE TABLE g (source_code VARCHAR, source_name VARCHAR, la_code VARCHAR, la_name VARCHAR, "
                    "region_code VARCHAR, region_name VARCHAR, is_2023_code BOOLEAN)")
        con.executemany("INSERT INTO g VALUES (?, ?, ?, ?, ?, ?, ?)", table)
        n = write_parquet(con, "SELECT * FROM g ORDER BY source_code", "geography_codes.parquet")
    print(n, "codes to", len(set(codes.values())), "authorities")
    for row in table:
        if not row[-1]:
            print(" ", row[0], row[1], "->", row[2], row[3])


if __name__ == "__main__":
    main()
