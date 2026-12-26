# Phase 3 result: warehouse, MERGE and tuning

**England & Wales vs Lagos Property: Prices, Rents and Gross Yields for Diaspora Investors**

25 December 2026. **Status: approved with fixes; the fixes are included below and listed in section 10.** The star schema is built in SQL Server Express (database `uk_lagos`), all 66 tests pass, and every stored median matches DuckDB. No Power BI work has started.

## 1. Tables

| Table | Rows | One row is |
|---|---:|---|
| `dw.fact_sale` | 9,977,127 | One category A transaction, January 2015 to 30 October 2026 |
| `dw.fact_rent_pipr` | 420,849 | Area, month, and property type or bedrooms |
| `dw.fact_hpi` | 8,520 | Region or country, month, property type |
| `dw.fact_earnings_ratio` | 7,920 | Area, year ending September |
| `dw.fact_npc_lagos` | 1,355 | Lagos area, home type, bedrooms, month, price or rent |
| `dw.fact_fx_monthly` | 602 | Currency, month |
| `dw.fact_cpih` | 143 | Month, January 2015 to November 2026. ONS index, 2015 = 100 |
| `dw.dim_date` | 10,957 | Day, 2001-2030, key `yyyymmdd` |
| `dw.dim_geography` | 373 | Area. **Unknown = -1** |
| `dw.dim_property_type` | 7 | Property type |
| `dw.dim_tenure_newbuild` | 6 | Tenure, and new or existing |
| `dw.dim_source_version` | 25 | Source file: dataset, release date, vintage, provisional flag |
| `agg.sale_summary` | 257,770 | Pre-calculated count, median and mean |
| `agg.la_period_input` | 19,080 | Added in Phase 5b: sales, median and yearly rent for each screener period, area and home type |

- **Unknown geography:** 2,042 sales use key -1, of which 1,916 are from 2015-2025. They count towards the England and Wales total but not towards any region, so **region totals do not add up to the national total**. This is recorded in the [Power BI notes](power_bi_notes.md).
- **No address data:** no address or postcode column exists in any table or view. The loader uses the postcode outside SQL Server to find the authority, then drops it.
- `rebuilt_from_archive` and listing counts are on every Lagos row.
- Lagos areas share the geography table, but `market` and `geography_level` keep them out of England and Wales lists.

### Keys

Every fact table uses integer keys, with a foreign key to each dimension that SQL Server has checked against every row ("trusted"). From [01_tables.sql](../sql/01_tables.sql):

```sql
CREATE TABLE dw.fact_sale (
    transaction_id      uniqueidentifier NOT NULL,   -- primary key: one row per sale
    date_key            int              NOT NULL,   -- yyyymmdd
    geography_key       int              NOT NULL,   -- -1 = Unknown
    property_type_key   smallint         NOT NULL,
    tenure_newbuild_key smallint         NOT NULL,
    source_version_key  int              NOT NULL,   -- the file that last set this row
    price_gbp           int              NOT NULL,
    record_status       char(1)          NOT NULL CHECK (record_status = 'A'), ...);

CREATE TABLE dw.fact_hpi (
    date_key           int      NOT NULL REFERENCES dw.dim_date,
    geography_key      int      NOT NULL REFERENCES dw.dim_geography,
    property_type_key  smallint NOT NULL REFERENCES dw.dim_property_type,
    source_version_key int      NOT NULL REFERENCES dw.dim_source_version, ...);
```

The excerpts are shortened. The five foreign keys on `fact_sale` are added after loading, by [build_warehouse.py](../src/build_warehouse.py):

```sql
ALTER TABLE dw.fact_sale WITH CHECK ADD CONSTRAINT fk_sale_source_version
    FOREIGN KEY (source_version_key) REFERENCES dw.dim_source_version (source_version_key);
```

### From a sale to its file and load

This link already existed; it now has its own test. `fact_sale.source_version_key` leads to `dim_source_version` (file, release date, hash) and to `etl.load_log` (when it was loaded, and how many rows).

| Example: key | File | Released | Provisional | Load | Sales in the table |
|---:|---|---|---|---:|---:|
| 2 | `pp-2015.csv` | 27 Nov 2026 | No | 1 | 918,972 |
| 11 | `pp-2024.csv` | 27 Nov 2026 | No | 10 | 764,804 |
| 12 | `pp-2025.csv` | 27 Nov 2026 | Yes | 11 | 831,521 |
| 25 | Monthly update, October 2026 | 27 Nov 2026 | Yes | 13 | 0 |

The monthly update owns no rows because the yearly files already included its changes. When an update does add or change a sale, that sale takes the update's key.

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

**A full rebuild applies past updates again.** HM Land Registry reuses one file name every month, so each file is copied to `data/raw/ppd/monthly` and listed in [monthly_updates.csv](monthly_updates.csv). `build_warehouse.py` loads the yearly files, then every listed update in order, then calculates the medians.

| Full rebuild test | Result |
|---|---|
| A made-up November update (60 changed, 60 deleted, 50 added) was applied, then the whole warehouse was rebuilt | **Identical** in every fact, dimension and median table |
| The same rebuild without that update in the log | Refused before anything was dropped |
| Made-up update removed, then rebuilt again | **Identical to the original** |

- The October file changes nothing, so it could not prove this alone. That is why a made-up update was used.
- The rebuild also stops if an archived file is altered. A missing file is skipped, with a message, if the yearly files already include its month. If it holds newer sales, the rebuild stops. Updates older than the yearly files are skipped, because those files already include them.
- **The archived files are only on this computer** (not in git). If one is lost, download the yearly files again.
- Medians are recalculated only for years that changed. If that is interrupted, the unfinished years stay on a list and can be completed with `EXEC etl.refresh_pending`.

## 4. Power BI views

The login **`pbi_reader`** can read the 14 `pbi` views and nothing else. It was tested by acting as the login: every table and view in `dw`, `agg`, `etl` and `stg` is denied, and so are changes, load procedures and the other databases.

**Decision: the server stays on Windows authentication only.** Power BI connects with Windows sign-in and imports only the `pbi` views. The rights belong to the role `pbi_read_role`, so they can be given to any login; `pbi_reader` is a member, kept for permission tests. Details are in the [Power BI notes](power_bi_notes.md). No password is stored in the repository.

| View | Rows | Content |
|---|---:|---|
| `pbi.sales_la_month` | 224,342 | Local authority x month x property type |
| `pbi.sales_region_month` | 8,520 | Region, England, and England and Wales, by month |
| `pbi.sales_year` | 21,267 | By year; new and existing homes from region level up |
| `pbi.affordability` | 3,300 | Our price-to-earnings ratio beside the ONS one |
| `pbi.npc_lagos` | 1,355 | Lagos figures in ₦, £ and US$, with `rebuilt_from_archive` and a tooltip note |
| `pbi.lagos_yield` | 66 | Three-month and November-only yields, with the 100-listing rule applied |
| `pbi.rent_pipr`, `pbi.hpi`, `pbi.fx_month` | | Official rents, prices and exchange rates |
| `pbi.cpih_month` | 143 | ONS inflation index. **England and Wales prices only, never naira** |
| `pbi.dim_month`, `dim_geography`, `dim_property_type`, `dim_source_version` | | Dimensions |

- **Under 30 sales:** the price is blank, the count stays, and `price_status` gives the reason. This hides 54,023 of 224,342 authority-month rows (24%), so **authority charts should mostly use years**.
- **2026 prices were blank** in Phase 3 ("Incomplete year"). Phase 4 replaced this with labels by month: see [phase4_result.md](phase4_result.md#8-review-decisions). 2025 is flagged provisional.

## 5. Columnstore or rowstore

**Columnstore.** It was faster on five of six queries (up to 16 times) and uses 418 MB in total against 1,444 MB. The rowstore was faster at looking up one authority. Power BI imports ready-made medians, so this choice mainly affects refresh and rebuild time. Details are in [tuning_result.md](tuning_result.md).

## 6. Tests

66 passed: 36 for the warehouse and 30 for the source files.

| Requirement | Result |
|---|---|
| Row counts match DuckDB | Yes: count, total value and highest price in every month, authority, type, tenure and build group |
| Medians match DuckDB | **All 257,770** (232,862 monthly, 21,267 yearly, 3,641 for years ending September) |
| MERGE can be run twice | Yes, with the real file, plus ten made-up cases for the rules |
| Unknown geography present | Yes, key -1, 2,042 sales |
| No address columns in SQL | None, in any table or view |
| Rebuild gives the same warehouse | Yes, including monthly updates (section 3) |
| Keys | Integer, with trusted foreign keys, on all seven fact tables |
| Each sale links to its file and load | Yes, all 9,977,127 |
| Read-only login | Reads 14 views; denied everything else |
| CPIH | 143 months match the ONS file; yearly averages are the ones ONS publishes; no view combines it with Lagos figures or exchange rates |
| Regions plus Unknown equal the national count | Yes, in every month and property type |

## 7. Timings

| Step | Time |
|---|---:|
| Dimensions and small tables | 4 s |
| Load 12 yearly files | 2 min 39 s |
| Primary key and foreign keys | 21 s |
| Monthly updates applied again | 13 s |
| All medians | 3 min 8 s |
| **Full rebuild** | **about 6.5 min**, up to 12 when the computer is busy |
| Monthly file with no changes | 15 s |

A monthly file that changes sales in every year will also need the full median time.

## 8. Issues

| Issue | Treatment |
|---|---|
| Medians first took 30 minutes in one long transaction | Now one transaction for each year |
| Phase 0 test tables held address columns | Dropped in the Phase 2 fixes |
| Foreign keys on the small tables were not "trusted", because bulk loading skips the check | Found by a new test. Every row is now checked after loading |
| Averaging the rounded monthly CPIH gives 132.8 for 2024; ONS publishes 132.9 | The yearly figure published by ONS is stored and used |
| A rebuild that fails partway leaves the warehouse incomplete | Run it again: it always starts from the source files |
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

`build_warehouse.py` drops and rebuilds the schemas `dw`, `agg`, `etl`, `stg` and `pbi`. Monthly updates in the log are applied again automatically.

## 10. Fixes after review

| Fix | Where |
|---|---|
| Rebuild applies logged monthly updates again | Section 3 |
| Q2 plan explained: temporary work tables, not key lookups. Claims based on untested estimates removed or labelled, memory setting stated | [tuning_result.md](tuning_result.md) |
| Read-only login `pbi_reader` | Section 4 and [power_bi_notes.md](power_bi_notes.md) |
| Integer keys, and the link from each sale to its file and load | Section 1 |
| CPIH table | Sections 1 and 4 |
| Region totals and the national total | [power_bi_notes.md](power_bi_notes.md) |
