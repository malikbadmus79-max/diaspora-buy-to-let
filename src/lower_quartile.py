"""Sensitivity: the screens with the lower-quartile sold price in place of the median. Read-only; nothing is stored.

`python src/lower_quartile.py` prints the figures quoted in docs/phase5a_result.md. The lower quartile is used at both ends of the growth
window. Rent is still the ONS average for the area, because no lower-quartile rent is published for each area and home type, so two cases
are shown: "full" keeps the average rent (too kind to a cheaper home), and "scaled" cuts rent by the same share as the price.
"""
from warehouse import connect, duck, pq

TYPES = {"D": 1, "S": 2, "T": 3, "F": 4}


def prices(con, share: float) -> dict:
    """{(area code, home type key): (2015 price, latest price, latest sales)} at this point of the price range, 100 or more sales only."""
    con.execute(f"CREATE OR REPLACE TEMP TABLE codes AS SELECT source_code, la_code FROM {pq('geography_codes.parquet')} "
                f"UNION SELECT la_code, la_code FROM {pq('geography_codes.parquet')}")
    got = con.execute(f"""SELECT c.la_code, property_type, transfer_date >= DATE '2025-07-01' AS latest, quantile_cont(price, {share}), count(*)
        FROM {pq('price_paid.parquet')} s JOIN codes c ON c.source_code = s.la_code
        WHERE is_category_a AND property_type IN ('D', 'S', 'T', 'F')
          AND (transfer_date BETWEEN DATE '2015-01-01' AND DATE '2015-12-31' OR transfer_date BETWEEN DATE '2025-07-01' AND DATE '2026-06-30')
        GROUP BY ALL HAVING count(*) >= 100""").fetchall()
    then = {(a, TYPES[t]): p for a, t, latest, p, _ in got if not latest}
    return {(a, TYPES[t]): (then.get((a, TYPES[t])), p, n) for a, t, latest, p, n in got if latest}


def screen(c, price: dict, rent_share: dict | None = None) -> list[dict]:
    """Every home type with its screens, at the default settings."""
    d = c.execute("SELECT * FROM agg.default_setting").fetchone()
    cpih = dict(tuple(r) for r in c.execute("SELECT period_key, CONVERT(float, cpih_average) FROM agg.period_cpih").fetchall())
    inflation = cpih[max(cpih)] / cpih[20150101]
    rents = {(r[0], r[1]): (r[2], float(r[3])) for r in c.execute("SELECT g.geography_code, y.property_type_key, g.geography_name, y.annual_rent_gbp FROM pbi.la_yield y "
             "JOIN dw.dim_geography g ON g.geography_key = y.geography_key WHERE y.period_key = 20260630 AND y.annual_rent_gbp IS NOT NULL").fetchall()}
    out = []
    for key, (then, now, sales) in price.items():
        if key not in rents:
            continue
        name, rent = rents[key]
        rent *= rent_share[key] if rent_share else 1
        net = rent * (1 + float(d.rent_uplift_pct) / 100) * (1 - float(d.voids_management_pct) / 100) - (float(d.service_charge_flat_gbp) if key[1] == 4 else 0)
        row = {"area": name, "type": key[1], "price": now, "sales": sales, "net_yield": 100 * net / now, "growth": 100 * (now / then / inflation - 1) if then else None,
               "budget": now <= float(d.budget_gbp), "yield": 100 * net / now >= float(d.net_yield_threshold_pct) - 1e-9,
               "cover": net >= float(d.icr_required * d.ltv_pct * d.mortgage_rate_pct) / 10000 * now, "real": bool(then) and now / then > inflation}
        out.append({**row, "passes": row["budget"] and row["yield"] and row["cover"] and row["real"]})
    return out


def run_all() -> dict[str, list[dict]]:
    con, c = duck(), connect()
    middle, lower = prices(con, 0.5), prices(con, 0.25)
    share = {k: lower[k][1] / middle[k][1] for k in lower}
    return {"median": screen(c, middle), "full": screen(c, lower), "scaled": screen(c, lower, share)}


if __name__ == "__main__":
    names = {1: "Detached", 2: "Semi-detached", 3: "Terraced", 4: "Flat"}
    for case, found in run_all().items():
        ok = sorted((r for r in found if r["passes"]), key=lambda r: -r["net_yield"])
        print(f"{case}: {len({r['area'] for r in ok})} local authorities pass; {len({r['area'] for r in found if r['budget'] and r['yield'] and r['cover']})} without the growth screen")
        for r in ok:
            print(f"   {r['area']}, {names[r['type']]}: {r['price']:,.0f}, net {r['net_yield']:.2f}%, real growth {r['growth']:+.1f}%, {r['sales']} sales")
