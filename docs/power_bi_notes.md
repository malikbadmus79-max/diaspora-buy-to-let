# Notes for Power BI

Rules the dashboard must follow, and how to connect. Metric definitions are in [metric_dictionary.md](metric_dictionary.md).

## 1. Rules

| Rule | Why |
|---|---|
| **Import the `pbi` views only** | They hold medians that are already calculated. The sales table is never imported |
| **Region totals do not add up to England and Wales** | 2,042 sales have no known local authority ("Unknown", key -1). They count only in the England and Wales total, not in any region, nor in England or Wales separately. Show a note beside any region table with a total |
| **Never sum or average medians** | Use the row for the level you need. For England and Wales, use its own row, not a total of regions |
| **Filter to one level at a time** | `sales_region_month` and `sales_year` hold regions, countries and the national total together. Use `geography_level` or `is_region_level` |
| **Show `price_status` when a price is blank** | It gives the reason: "Under 30 sales" or "Incomplete year" |
| **Show `month_note` in every Lagos tooltip** | It says whether NPC rebuilt that month from archived listings (`rebuilt_from_archive`) |
| **CPIH is for England and Wales prices only** | It measures UK inflation. **Never use it to adjust naira amounts** or relate it to `npc_lagos`, `lagos_yield` or `fx_month` |

**How big is the Unknown gap?** 0.02% of 9,977,127 sales. In any month and property type, regions plus Unknown equal the national count exactly (tested).

## 2. Real prices (optional)

`pbi.cpih_month` has the ONS index (2015 = 100) and `year_average`, which is blank until a year has all 12 months.

**Real price, in 2025 prices** = median price x `year_average` for 2025 / `year_average` for the price's own year

Label it "real, 2025 prices". CPIH covers the whole UK, so it does not show regional inflation.

## 3. Read-only login

`pbi_reader` is a SQL Server login that can read the `pbi` views and nothing else.

| Attempt | Result |
|---|---|
| Read any of the 14 `pbi` views | Allowed |
| Read any table or view in `dw`, `agg`, `etl` or `stg` | **Denied** |
| Change or delete data, create a table, run a load procedure | **Denied** |
| Open the other databases on this server | **Denied** |

The test suite checks this by acting as the login itself.

**Set it up**

1. Choose a password: `python src/create_pbi_login.py`. It asks twice and does not show or save the password. **There is no password in this repository.** The login currently has a random password that nobody knows.
2. **Allow password sign-ins.** This server accepts Windows sign-ins only, so `pbi_reader` cannot sign in yet. In SQL Server Management Studio, right-click the server, then Properties > Security > "SQL Server and Windows Authentication mode", and restart the SQL Server (SQLEXPRESS) service. **This affects every database on the server** and briefly disconnects them.
3. Run step 1 again. It now signs in as `pbi_reader` as a check.
4. In Power BI Desktop, connect to `.\SQLEXPRESS`, database `uk_lagos`, choose **Import**, then the **Database** sign-in tab.

Until step 2 is done, Power BI can connect with a Windows sign-in. That account is an administrator here, so it can see everything: select only `pbi` views in the navigator.
