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
| **Everything stops at 30 June 2026** | The views apply one cut-off date. Only the trust and validation views and the Lagos card hold later months. Label the latest row "12 months to Jun 2026", never "2026" |
| **Show `data_status` with every figure from 2025 on** | 2025 and January to June 2026 are "Provisional". New builds have no 2026 figures |
| **Show `sample_status` in every screener tooltip** | 100-199 sales: "Shown with care". Under 100: hidden |
| **Home type is the first selector** | Pick one. "All types" (key 6) is a separate row, not a total, and never counts in the headline |
| **Show `warning` beside every flat** | The service charge is one national assumption, and most affordable flat markets lost value in real terms |
| **Say "conservative" beside every yield** | Rents are for all current tenancies. `rent_note` holds the wording |
| **Do not describe 2026 as a fall in sales or prices** | Sales are still being registered, and new builds, which usually cost more, are mostly missing |
| **Use our own sales counts** | UK HPI volumes are in `validation_hpi_volume`, for the validation page only |
| **Show dates from `data_as_of`** | Release date, download date and last date covered, for each source. `latest_date_shown` is the last date the dashboard shows, and `used_for` says where |
| **Validation page: show `status` from `validation_check` as it is** | Four labels: Pass, Fail-explained, Fail-partly explained, Fail-unexplained. Also show `seen_before`: only one of the seven passes (M1) was a blind test |
| **Lagos is one small note** | Built from `lagos_card`: the range of asking prices, "Not comparable with sold prices", and the credit on the Trust page. No Lagos yields, no ranking, no chart beside England & Wales |
| **CPIH is for England and Wales prices only** | It measures UK inflation. **Never use it to adjust naira amounts** or relate it to `naira_lens`, `naira_headline`, `lagos_card` or `fx_month` |

**How big is the Unknown gap?** 0.02% of 9,977,127 sales. In any month and property type, regions plus Unknown equal the national count exactly (tested).

## 2. The screener

**Views**

| View | Holds |
|---|---|
| `la_yield` | **Main table.** Local authority x period x home type: price, sales, yearly rent, gross yield, real price, labels |
| `dim_period` | 2015 to 2025 and "12 months to Jun 2026". Sort by `sort_order` |
| `parameter` | Every setting: default, lowest, highest, step |
| `stamp_duty_band` | Tax bands for England and Wales, with source and date checked |
| `headline_default` | The headline count at the defaults, and the count with stamp duty inside the budget |
| `near_miss_default` | Ranked near misses with `gap_to_pass_pp`. **Show directly under the headline number** |
| `break_even_default` | "What has to give": the value of each setting at which one, and five, authorities pass |
| `screener_default` | The full result at the default settings. **Use it to check the measures** |
| `naira_lens`, `naira_headline`, `fx_month` | Naira page |
| `lagos_card` | The one Lagos card |
| `trust_month`, `data_as_of`, `validation_check` | Trust page |

**Measures.** A view cannot react to a slider, so Power BI repeats these steps on `la_yield`, for one home type and the latest period. Each slider takes its default and range from `parameter`. At the defaults, every result must equal `screener_default`.

| Measure | Formula |
|---|---|
| Gross yield | `annual_rent_gbp` / `median_price_gbp`. Before costs, and without the new-let rent uplift |
| Net rent | `annual_rent_gbp` x (1 + uplift) x (1 - voids and management) - service charge (flats only, key 4) |
| Net yield | Net rent / `median_price_gbp` |
| Yearly interest | `median_price_gbp` x LTV x rate |
| Interest cover passes | Net rent >= 1.25 x yearly interest |
| Passes every screen | For one home type: price and rent not blank, price <= budget, **net** yield >= threshold, cover passes, and real growth since 2015 above 0 |
| **Headline** | Count of local authorities where at least one home type, leaving out key 6, passes every screen. It ignores the home type selector |
| Cash needed | Price x (1 - LTV) + stamp duty |
| Real growth | `real_price_gbp` at the end / at the start - 1 |
| Stamp duty | For each band below the price: (lower of price and `band_to_gbp`, minus `band_from_gbp`) x (`additional_home_pct` + `non_resident_extra_pct` for a non-resident). Use the area's own `country_name` |
| Naira multiple | Price now / price then x June 2026 rate / purchase-month rate |

- **The minimum sample is applied in the database.** To change it, edit `docs/dashboard_settings.json` and run `python src/load_settings.py`. Power BI can hide more rows, but it cannot show hidden prices.
- **Headline text:** "On realistic costs, no area clears a 6% net yield on a median-priced home". Second line: "318 local authorities, 2015 to Jun 2026. The closest is Mansfield terraced at 5.88%. Buying below the median brings back 2 to 34 areas. Use the Screener sliders to see which assumption changes the answer." It describes the default settings only. The count also needs real price growth. Terraced homes in County Durham, Middlesbrough and Newcastle upon Tyne, and flats in Sunderland, reach 6%, but real prices there fell since 2015, so they do not pass. "Closest" is among areas with real price growth.
- **Two counts:** the Answer page always shows the default count. The Screener count follows the sliders and the home type selector.
- **Headline layout:** the count as its own large number, then the near misses, then what has to give. If the reader moves a setting, the two default views no longer apply: hide them or label them "at the default settings".
- **Naira page label:** `label` in `naira_headline`, "Exchange-rate effect, not a real return".
- **Naira wording:** use `headline_text` and `note` from `naira_headline`. Not part of the headline.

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
| Read any of the 27 `pbi` views | Allowed |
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
