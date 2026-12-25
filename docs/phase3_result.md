# Phase 3 result: warehouse, MERGE and tuning

**England & Wales vs Lagos Property: Prices, Rents and Gross Yields for Diaspora Investors**

25 December 2026. **Status: complete, ready for review.** The star schema is built in SQL Server Express (database `uk_lagos`), all 57 tests pass, and every stored median matches DuckDB. No Power BI work has started.

## 1. Tables

| Table | Rows | One row is |
|---|---:|---|
| `dw.fact_sale` | 9,977,127 | One category A transaction, January 2015 to 30 October 2026 |
| `dw.fact_rent_pipr` | 420,849 | Area, month, and property type or bedrooms |
| `dw.fact_hpi` | 8,520 | Region or country, month, property type |
| `dw.fact_earnings_ratio` | 7,920 | Area, year ending September |
| `dw.fact_npc_lagos` | 1,355 | Lagos area, home type, bedrooms, month, price or rent |
| `dw.fact_fx_monthly` | 602 | Currency, month |
| `dw.dim_date` | 10,957 | Day, 2001-2030, key `yyyymmdd` |
| `dw.dim_geography` | 373 | Area. **Unknown = -1** |
| `dw.dim_property_type` | 7 | Property type |
| `dw.dim_tenure_newbuild` | 6 | Tenure, and new or existing |
| `dw.dim_source_version` | 25 | Source file: dataset, release date, vintage, provisional flag |
| `agg.sale_summary` | 257,770 | Pre-calculated count, median and mean |

- **Unknown geography:** 2,042 sales use key -1, of which 1,916 are from 2015-2025. They count towards England and Wales totals but not towards any region.
- **No address data:** no address or postcode column exists in any table or view. The loader uses the postcode outside SQL Server to find the authority, then drops it.
- `rebuilt_from_archive` and listing counts are on every Lagos row.
- Lagos areas share the geography table, but `market` and `geography_level` keep them out of England and Wales lists.

## 2. 2023 boundaries

ONS lookups map all 368 authority codes used from 2011 to 2025 to the **318 authorities of April 2023**. Examples: Allerdale, Carlisle and Copeland become Cumberland; Barrow-in-Furness, Eden and South Lakeland become Westmorland and Furness.

- **Barnsley and Sheffield were given new codes in 2025.** The source files use the new ones, so they are mapped back to 2023.
- **Small limitation:** the mapping changes codes, not places. Any address that moved between those two in 2025 is counted under its current authority.

## 3. Monthly update

`src/load_monthly_update.py` fills a staging table and runs the MERGE procedure `etl.merge_sales_monthly`.

| Row in the file | Result |
|---|---|
| A (added) or C (changed) | Added or updated, **always stored as `A`** |
| D (deleted) | Removed |
| Changed so it is no longer category A, or is dated before 2015 | Removed |
| Already identical | Not touched |
| Duplicate ID, unknown status, empty file, or an older release than the last one loaded | Whole file rejected |

**Test with the real October 2026 file** (95,542 rows). The update was first undone in the table, then applied twice. All of it was rolled back afterwards.

| Step | Added | Changed | Deleted | Compared with the yearly files |
|---|---:|---:|---:|---|
| First run | 72,400 | 1,726 | 1,107 | Identical |
| **Second run** | **0** | **0** | **0** | Identical |

The other rows are category B, dated before 2015, or deletions of sales not held.

- The loader was also run once for real. It changed nothing, as expected, because the yearly files already include October.
- Medians are recalculated only for years that changed. If that is interrupted, the unfinished years stay on a list and can be completed with `EXEC etl.refresh_pending`.

## 4. Power BI views

The role `pbi_reader` can read the `pbi` views only, not the sales. **Power BI must sign in with that role;** an administrator account can still see everything.

| View | Rows | Content |
|---|---:|---|
| `pbi.sales_la_month` | 224,342 | Local authority x month x property type |
| `pbi.sales_region_month` | 8,520 | Region, England, and England and Wales, by month |
| `pbi.sales_year` | 21,267 | By year; new and existing homes from region level up |
| `pbi.affordability` | 3,300 | Our price-to-earnings ratio beside the ONS one |
| `pbi.npc_lagos` | 1,355 | Lagos figures in ₦, £ and US$, with `rebuilt_from_archive` and a tooltip note |
| `pbi.lagos_yield` | 66 | Three-month and November-only yields, with the 100-listing rule applied |
| `pbi.rent_pipr`, `pbi.hpi`, `pbi.fx_month` | | Official rents, prices and exchange rates |
| `pbi.dim_month`, `dim_geography`, `dim_property_type`, `dim_source_version` | | Dimensions |

- **Under 30 sales:** the price is blank, the count stays, and `price_status` gives the reason. This hides 54,023 of 224,342 authority-month rows (24%), so **authority charts should mostly use years**.
- **2026 prices are blank** ("Incomplete year"), because too few sales are registered. Counts are shown. 2025 is flagged provisional.

## 5. Columnstore or rowstore

**Columnstore.** It was faster on five of six queries (up to 16 times) and uses 418 MB in total against 1,444 MB. The rowstore was faster at looking up one authority. Details are in [tuning_result.md](tuning_result.md).

## 6. Tests

57 passed: 27 for the warehouse and 30 for the source files.

| Requirement | Result |
|---|---|
| Row counts match DuckDB | Yes: count, total value and highest price in every month, authority, type, tenure and build group |
| Medians match DuckDB | **All 257,770** (232,862 monthly, 21,267 yearly, 3,641 for years ending September) |
| MERGE can be run twice | Yes, with the real file, plus ten made-up cases for the rules |
| Unknown geography present | Yes, key -1, 2,042 sales |
| No address columns in SQL | None, in any table or view |
| Rebuild gives the same warehouse | Yes: a second full build matched on all 13 tables compared |

## 7. Timings

| Step | Time |
|---|---:|
| Dimensions and small tables | 3 s |
| Load 12 yearly files | 3 min 47 s |
| Primary key and foreign keys | 42 s |
| All medians | 3.5-7 min |
| **Full rebuild** | **about 12 min** |
| Monthly file with no changes | 15 s |

A monthly file that changes sales in every year will also need the full median time.

## 8. Issues

| Issue | Treatment |
|---|---|
| Medians first took 30 minutes in one long transaction | Now one transaction for each year |
| Phase 0 test tables held address columns | Dropped in the Phase 2 fixes |
| The inflation index (CPIH) was not in the Phase 3 table list, so it is not in SQL Server | **The optional "real prices" view needs it.** It would be one small table |
| UK HPI has no November 2026 yet | Lagos yields are ready; the England and Wales side of version 1 waits for the release due 20 January 2027 |
| NPC listing teaser in the local chat log | Left as is, by decision of the project owner. See [data_log.md](data_log.md) |

Max server memory is still 1024 MB. Only the `uk_lagos` database was changed. The tuning test cleared the instance's data cache, which affects speed for a short time, not data.

## 9. Reproduce

```
python src/ingest_geography.py
python src/build_warehouse.py
python src/load_monthly_update.py <file.csv> 2026-11 <publication date>
python -m pytest
```

`build_warehouse.py` drops and rebuilds the schemas `dw`, `agg`, `etl`, `stg` and `pbi`. Monthly files applied since the last yearly download would need to be applied again.
