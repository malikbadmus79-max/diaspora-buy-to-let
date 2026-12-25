# Notes for Power BI

Rules the dashboard must follow, and how to connect. Metric definitions are in [metric_dictionary.md](metric_dictionary.md).

## 1. Rules

| Rule | Why |
|---|---|
| **Import the `pbi` views only** | They hold medians that are already calculated. The sales table is never imported |
| **Region totals do not add up to England and Wales** | 2,042 sales have no known local authority ("Unknown", key -1). They count only in the England and Wales total, not in any region, nor in England or Wales separately. Show a note beside any region table with a total |
| **Never sum or average medians** | Use the row for the level you need. For England and Wales, use its own row, not a total of regions |
| **Filter to one level at a time** | `sales_region_month` and `sales_year` hold regions, countries and the national total together. Use `geography_level` or `is_region_level` |
| **Show `price_status` when a price is blank** | It gives the reason: "Under 30 sales" |
| **Show `data_status` and `status_note` with every sales count and median from 2025 on** | March to July 2026 are "Provisional", August and September 2026 "Incomplete". October 2026 is left out, and so are 2026 new builds. The views apply this; do not work around it |
| **Do not describe 2026 as a fall in sales or prices** | Sales are still being registered, and new builds, which usually cost more, are mostly missing |
| **Use our own sales counts** | UK HPI volumes are in `validation_hpi_volume`, for the validation page only |
| **Show dates from `data_as_of`** | Release date, download date and last date covered, for each source. `latest_date_shown` is the last sale date the dashboard shows |
| **Validation page: show `status` from `validation_check` as it is** | Four labels: Pass, Fail-explained, Fail-partly explained, Fail-unexplained. Also show `seen_before`: only one of the seven passes (M1) was a blind test |
| **Show `month_note` in every Lagos tooltip** | It says whether NPC rebuilt that month from archived listings (`rebuilt_from_archive`) |
| **CPIH is for England and Wales prices only** | It measures UK inflation. **Never use it to adjust naira amounts** or relate it to `npc_lagos`, `lagos_yield` or `fx_month` |

**How big is the Unknown gap?** 0.02% of 9,977,127 sales. In any month and property type, regions plus Unknown equal the national count exactly (tested).

## 2. Real prices (optional)

`pbi.cpih_month` has the ONS index (2015 = 100) and `year_average`, which is blank until a year has all 12 months.

**Real price, in 2025 prices** = median price x `year_average` for 2025 / `year_average` for the price's own year

Label it "real, 2025 prices". CPIH covers the whole UK, so it does not show regional inflation.

## 3. How Power BI connects

**Decision: Windows authentication only.** Password sign-ins ("mixed mode") stay switched off on this server.

1. In Power BI Desktop, connect to `.\SQLEXPRESS`, database `uk_lagos`, and choose **Import**.
2. Sign in on the **Windows** tab, with "Use my current credentials".
3. In the navigator, tick **only views that start with `pbi.`** Do not tick anything in `dw`, `agg`, `etl` or `stg`.

**Known limit:** the Windows account used here is an administrator of the server, so SQL Server does not stop it from importing other tables. Step 3 is a rule to follow, not something the server enforces for that account.

## 4. Permissions

All rights belong to the database role **`pbi_read_role`**, not to any one login:

| Attempt by a member of the role | Result |
|---|---|
| Read any of the 17 `pbi` views | Allowed |
| Read any table or view in `dw`, `agg`, `etl` or `stg` | **Denied** |
| Change or delete data, create a table, run a load procedure | **Denied** |
| Open the other databases on this server | **Denied** |

- **`pbi_reader`** is a member of the role. It is a password login, so it cannot sign in on this server. It is kept to test the permissions, which the test suite does by acting as it. Nobody knows its password, and there is none in this repository.
- **To enforce the limits in future,** give the role to a Windows account that is not an administrator:

```sql
CREATE LOGIN [PC\name] FROM WINDOWS;
USE uk_lagos;
CREATE USER [PC\name] FOR LOGIN [PC\name];
ALTER ROLE pbi_read_role ADD MEMBER [PC\name];
```
