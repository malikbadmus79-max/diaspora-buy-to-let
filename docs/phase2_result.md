# Phase 2 result: ingestion

**England & Wales vs Lagos Property: Prices, Rents and Gross Yields for Diaspora Investors**

24 December 2026. **Status: approved, with the fixes in section 7.** Sections 1-6 describe the position before those fixes.

## 1. Tables

All files are in `data/interim`, on this machine only (git-ignored).

| Source | Output | Rows | Period | Time |
|---|---|---:|---|---:|
| Price Paid | `price_paid.parquet` (131 MB) | 11,766,943 | Jan 2015 - 30 Oct 2026 | 44-52 s |
| Price Paid addresses, **local only** | `price_paid_address.parquet` (226 MB) | 11,766,943 | as above | 25-26 s |
| ONS postcode lookup | `postcode_lookup.parquet` | 2,416,255 | November 2026 | 12-13 s |
| ONS PIPR rents | `pipr_rents.parquet` | 420,849 | Jan 2015 - Nov 2026 | 30 s |
| ONS price to earnings | `house_price_earnings.parquet` | 7,920 | 2002-2025 | 1 s |
| UK House Price Index | `uk_hpi.parquet` | 8,520 | Jan 2015 - Oct 2026 | 5 s |
| ONS CPIH | `cpih.parquet` | 505 | 1988 - Nov 2026 | under 1 s |
| CBN exchange rates, monthly medians | `fx_monthly.parquet` | 602 | Dec 2001 - Dec 2026 (part) | 1 s |
| NPC Lagos index | `npc_lagos.csv` | 1,355 | Sep - Nov 2026 | about 50 min, including pauses and restarts |

Source URL, file hash, row count, release and pull date for all 19 source files are in [data_vintage.csv](data_vintage.csv).

**What each table holds**
- **Price Paid:** typed columns, category A flag, new-build flag, local authority and region codes. Address fields are kept out of this table. Record status is `A` on every row, and the script stops if any other value appears.
- **PIPR:** 327 England and Wales areas x 143 months x 9 categories (all, 4 bedroom sizes, 4 property types).
- **UK HPI:** 9 English regions, Wales, England, and the England and Wales total, by property type. Each row carries the edition, release date, estimate number and provisional flag.
- **Earnings:** 318 local authorities, 9 regions, England, Wales and the combined total.

## 2. Confirmations on Nigeria Property Centre (NPC)

### 2.1 Access is allowed

Both documents were re-read on 24 December 2026. **Neither is unclear.**

| Document | What it says | Result |
|---|---|---|
| [robots.txt](https://nigeriapropertycentre.com/robots.txt) | The only rule for general visitors is `Disallow: *report/create*` | All 843 pages opened are allowed |
| [Terms of use](https://nigeriapropertycentre.com/terms-of-use), last updated 15 October 2026 | Automated software is not allowed in general, with an exception for pages that publish Market Data: "you may access them with automated software at a reasonable rate that does not disrupt our website and that follows our robots.txt file" | Average-price pages are named as Market Data, licensed CC BY 4.0 |

The script made one request at a time, with a pause of at least 1.5 seconds, and stops if NPC refuses. Only Lagos index pages were opened.

### 2.2 Month coverage

A cell is one area, home type and bedroom size, for either price or rent.

| Cells | Total | All three months | Two months | One month |
|---|---:|---:|---:|---:|
| **Area x bedroom, asking price** | 153 | **137** | 6 | 10 |
| **Area x bedroom, asking rent** | 118 | **99** | 15 | 4 |
| **Area x bedroom, total** | **271** | **236** | 21 | 14 |
| Area, all sizes | 180 | 159 | 15 | 6 |
| Lagos state | 26 | 26 | 0 | 0 |
| **All cells** | **477** | **421** | 36 | 20 |

- **35 area x bedroom cells have gaps** (56 of all cells). Every gap is at the start: 36 lack September only, and 20 lack September and October.
- Rows by month: September 421, October 457, November 477.
- **Cells without a November figure were opened too,** and none showed a new-method figure for September or October. NPC shows an older-style page or a redirect in those cases, so an earlier figure that it has since stopped showing could not be seen.

**Pages opened: 843**

| Page type | Pages | Used? |
|---|---:|---|
| New-method index table | 477 | Yes |
| Old-style page from NPC's previous method | 341 | No |
| Redirect to a wider page | 25 | No |

**Minimums, applied as flags (no rows deleted)**

| Cells meeting the minimum in all three months | Price | Rent |
|---|---:|---:|
| 20 or more listings, area x bedroom | 133 | 95 |
| 100 or more listings, area x bedroom | 59 | 42 |

- NPC's 67 "3-month figures" fail both minimums, because they pool several months.
- **Yields (100 or more on both sides, all three months):** 35 area x bedroom cells. With "all sizes" and Lagos state included, 66 cells. They cover **12 areas:** Ajah, Gbagada, Ibeju Lekki, Ikeja, Ikoyi, Lekki, Magodo, Maryland, Ogudu, Surulere, Victoria Island and Yaba.
- This is fewer than the 20 areas counted in Phase 0, because yields need flats and houses kept apart and 100 listings in every month.

### 2.3 No page HTML or listing data saved

Check run: `python src/check_npc.py`. It searches the text files under `data/` and `docs/` for HTML tags, and the NPC files for listing text (such as "live listing", "per sqm", phone, email and WhatsApp links). It also checks that the cache holds only the expected index fields. It skips the HM Land Registry and UK HPI files, which do not come from NPC.

```
text files scanned 14; with HTML or listing text: none; pages in cache 843;
unexpected fields: none; longest stored value 113 characters
```

- The cache `data/raw/npc/index_rows.jsonl` holds only the published month rows, page paths and area names.
- A separate search of the whole project found HTML patterns only in `src/ingest_npc.py` and `tests/test_ingest.py`. These are the parser and its made-up test example.
- **Outside the project:** 15 NPC pages saved to a temporary folder during earlier checks, some showing live listing teasers, were found and deleted. A repeat search found none.
- **Remaining trace:** the local Claude Code chat log contains a short listing teaser that was printed on screen during an earlier check. It is outside the project and is not committed.

## 3. Repeatability

| Source | Method | Result |
|---|---|---|
| Six other scripts | Each run twice; row counts and a hash of all contents compared | Identical, including the vintage log |
| NPC (a) | `src/ingest_npc.py --offline`: rebuilds the CSV from the figures already extracted, with no network access | **Identical file hash** |
| NPC (b) | `src/check_npc.py --sample`: 10 pages re-read, spread evenly across price, rent, areas and sizes | **0 of 10 changed** |

**NPC pages were not all fetched twice.** Repeating the full read would load NPC's site for little benefit. The sample compares figure, range, listing count and release date for all three months, and saves nothing.

## 4. Tests

34 passed, 0 failed, 0 skipped (20 new in `tests/test_ingest.py`).

| Check asked for | Result |
|---|---|
| Rows per year match Phase 0 | All 12 years match |
| No duplicate transaction IDs | 0 duplicates in 11,766,943 rows |
| Category A sales 2015-2025 have an authority code | **99.980%.** 1,916 of 9,523,236 (0.020%) do not |
| PIPR, UK HPI and CPIH months complete | No gaps |
| FX median for every month, 2015 - Nov 2026 | Complete for USD and GBP; at least 11 trading days in each month |
| NPC rows have a source URL and listing count | All 1,355 |
| Our medians match ONS, 2016-2024 | 40 authorities x 9 years: typical gap 0.000%, 95% within 0.27%, largest 1.16% |

**Extra checks**
- **Regions against ONS:** within 0.3% on price for the six years checked in 2016-2024 (2016, 2018, 2020, 2022, 2023, 2024). 2025 differs by up to 2.3%, as expected for a provisional year.
- **NPC yields:** NPC publishes its own yield for 207 cell-months. Dividing our transcribed rent by price reproduces all of them to within 0.09 percentage points, which supports the transcription.

## 5. Issues

| Issue | Effect | Treatment |
|---|---|---|
| 1,916 category A sales have no authority | "Every sale has a code" is not fully met | 1,822 have no postcode in the source and 94 have one that is not in the lookup. Left blank, not guessed |
| NPC redirects some empty pages to wider ones | Could have recorded wrong figures | Script rejects any redirect. A check for repeated figures found two pairs, both areas where every listing is the same home type |
| NPC serves old-method pages for some empty cells | Would mix methods | Recognised and not used. Any unknown layout stops the script |
| NPC rebuilt September and October from archived listings | Lower certainty | `rebuilt_from_archive` flag on each row |
| NPC figures are rounded (for example ₦320.1M) | Small rounding in yields | Stored as published |
| CBN repeats some dates, occasionally with a different rate | Could skew a median | The latest entry is used |
| UK HPI has no November 2026 yet | Version 1 of the snapshot cannot be completed | Due 20 January 2027 |
| 61 local authority earnings values are missing, 2002-2025 | A few missing affordability ratios | Left blank |

## 6. Reproduce

```
python src/ingest_price_paid.py
python src/ingest_pipr.py
python src/ingest_earnings.py
python src/ingest_ukhpi.py
python src/ingest_cpih.py
python src/ingest_fx.py
python src/ingest_npc.py --offline
python src/check_npc.py
python -m pytest
```

Scripts use the saved source files and download only what is missing. `ingest_npc.py` without `--offline` opens only pages not already extracted. To pull a new release, update the edition in the script or delete the saved file. The CBN and CPIH links always serve the latest data, so a new download will give a new hash.

The Phase 0 files `ppd_2015_2026.parquet`, `pipr.parquet`, `nspl.parquet` and `earnings_ratio.parquet` are replaced by the tables above. They are still used by the Phase 0 scripts and tests.

## 7. Fixes after review

| Fix | Result |
|---|---|
| Flag for rebuilt Lagos months | `rebuilt_from_archive` on all 1,355 rows: true for September (421) and October (457), false for November (477). The script stops if NPC's own label ever disagrees |
| Yield sensitivity | November only against the three-month average, 66 cells: typical gap 0.10 percentage points, largest 0.85. See [lagos_yield_coverage.md](lagos_yield_coverage.md) |
| Rule of 100 listings | 12 areas included and 29 excluded, with reasons, in the same file. No imputation |
| Sales with no local authority | Now `UNKNOWN` in the data and geography key -1 in the warehouse. None are blank |
| Address data | Removed from SQL Server, where the Phase 0 test tables still held it. Royal Mail and Ordnance Survey notice added to the README and requirements |
| Listing teaser in the chat log | Left as is, by decision of the project owner. See [data_log.md](data_log.md) |
