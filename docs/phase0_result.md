# Phase 0 result: data and feasibility check

Project: **England & Wales vs Lagos Property: Prices, Rents and Gross Yields for Diaspora Investors**

Includes Phase 0b (NPC coverage, MERGE test, scope decisions) and Phase 0c (snapshot window, MERGE fix). Check 9 (UK House Price Index) was added in Phase 1. All sources accessed **24 December 2026**. Sizes are in bytes or decimal MB unless stated; SQL Server sizes are in MiB.

## Recommendation: GO WITH CHANGES

The England and Wales side is ready. The Lagos side is usable, but it is a snapshot and not a history.

1. **England and Wales: January 2015 to 2026.** ONS local rents start in January 2015, so this is the longest range that supports yields. Use 2015-2025 for full-year comparisons and label 2026 as part-year (sales to 30 October 2026, with recent months still filling up).
2. **Lagos: snapshot only, September-November 2026,** extended to December when published. Phase 0b found just three comparable months (check 8). Do not show a Lagos trend or growth rate.
3. **Label the price types.** England and Wales prices are completed sales; rents there cover new and existing tenancies; Lagos prices and rents are asking figures. The two gross yields are not like for like.
4. **Compare yields by property type, not by bedrooms.** Price Paid has no bedroom count.
5. **Publish England and Wales results by local authority only**, with no addresses or postcodes (see the licence note in check 1).

## Scope decisions (Phase 0b)

| Topic | Decision |
|---|---|
| Price labels | Every England and Wales price is labelled **"sold price"**; every Lagos price or rent is labelled **"asking"**. They are never merged into one unlabelled measure. |
| Yields | **Gross only:** yearly rent / price, before service charge, maintenance, agency fees, empty months and tax. No net yields. Lagos gross yields are asking rent over asking price. |
| ONS rents (PIPR) | Average rent across **all current tenancies, existing and new**. It is **not a new-let or advertised rent**, so it may sit below what a new landlord could charge. Lagos rents are asking rents for homes on the market. State this beside every yield comparison. |
| Exchange rates | CBN **monthly medians only**, calculated from the daily central rate and credited to CBN. The raw daily series is not republished. |
| Sales included | Price Paid **category A only**. Category B and property type O are left out. |
| Recent months | The **latest 2-3 months are provisional** and marked as such, because sales are registered late and PIPR can be revised. |
| Geography | Lagos is shown by **NPC area** (such as Lekki or Ikeja). These are market areas, **not equivalents of local authorities**, and are never ranked in one list with them. |
| Lagos time range | **Snapshot only,** using the window below. No Lagos trend or growth rates. This replaces the earlier "H2 2026" window. |
| Attribution | OGL v3.0 statements for HM Land Registry and ONS, and NPC credit under CC BY 4.0, on the dashboard and in the README. Wording is at the end of this document. |

## Snapshot window (Phase 0c)

| Topic | Decision |
|---|---|
| Lagos source | NPC **monthly index, new method only** (September 2026 onwards). The quarterly reports and the older yearly figures are not used. |
| Window | **The same months on both sides:** September-November 2026 now, extended to September-December 2026 when NPC publishes December (due 6 January 2027). |
| England and Wales prices | **Changed in Phase 1:** UK House Price Index average price by region and property type (check 9). This replaces Price Paid category A for the snapshot. |
| England and Wales rents | **Average of the monthly PIPR rents** for the same months |
| Provisional | The latest 2-3 months are marked provisional, because sales are registered late. **For now that is the whole window.** |
| Lagos label | **"Asking prices"** (and asking rents) |
| Bedrooms | Bedroom counts are shown **on the Lagos side only** |
| Type and bedroom mapping | Any link between England and Wales property types and Lagos bedroom sizes is labelled **"approximate"** |

### Data available for this window on 24 December 2026

| Source | September | October | November | December |
|---|---|---|---|---|
| NPC monthly index | Yes (reconstructed) | Yes (labelled reconstructed on the Lagos pages) | Yes | Due 6 January 2027 |
| ONS PIPR rents | Yes | Yes | Yes | Due 20 January 2027 |
| Price Paid, category A homes | 40,059 sales | 19,260 sales, incomplete | **None yet** | None yet |

**Risks** *(these concern Price Paid and led to the Phase 1 switch to UK HPI)*
- **November sales are missing.** The current Price Paid release stops at 30 October 2026. Until the next one is loaded, the window cannot match on both sides, and any figure would rest on September and October only.
- **Counts are still low.** September and October 2025 now hold 69,569 and 80,771 comparable sales.
- **Many local authority figures would be too thin.** Out of 318 authorities, these have fewer than 30 sales in the window so far: flats 224, detached 111, terraced 90, semi-detached 74. The gaps will shrink as sales are registered. Until then, regions or England and Wales as a whole are safer for the comparison.
- **Extending to December makes this worse at first,** because December sales will be the least complete.

## Machine and versions

| Item | Value |
|---|---|
| Disk (C:) | 92.7 GiB free at the start, about 90 GiB after |
| RAM | 7.33 GiB total, 0.76-0.83 GiB free. **This is the main machine constraint.** |
| Python / DuckDB / pandas / pyarrow | 3.12.10 / 2.0.1 / 3.1.2 / 27.0.0 |
| requests / pytest / pyodbc | 2.34.2 / 9.2.0 / 5.5.0 (full list in `requirements.txt`) |
| SQL Server | 2022 Express RTM 16.0.1000.6, ODBC Driver 18, max server memory 1024 MB (unchanged) |

## Summary

| # | Check | Status | Main number | Main risk |
|---|---|---|---|---|
| 1 | Price Paid yearly files | Pass | 11,766,943 rows, 273.4 MB Parquet | Address licence; 2026 incomplete |
| 2 | Monthly update | Pass (fixed MERGE matches the yearly file exactly) | 95,542 rows: 90,316 A, 3,818 C, 1,408 D | A missed month leaves the table out of date |
| 3 | SQL Server Express | Pass | 2015-2026 estimate: 1.6 GiB rowstore, 0.3-0.5 GiB columnstore | Low memory produces small rowgroups |
| 4 | Postcode to local authority | Pass | 99.99% of postcoded sales matched | 0.3% of sales have no postcode |
| 5 | ONS private rents (PIPR) | Pass | 99.66% of sales reach a rent | "In development" statistics; no bedroom by type split |
| 6 | Earnings ratio | Pass | 318 of 318 authority codes match | Annual only, to 2025 |
| 7 | CBN exchange rates | Pass, reuse terms unclear | Daily USD and GBP since 10 Dec 2001 | Rate spikes; no reuse licence found |
| 8 | Nigeria Property Centre | Pass, snapshot only | 3 comparable months, 2 quarterly reports | Method changed in September 2026 |
| 9 | UK House Price Index | Pass | All regions and types to October 2026 | Revised for 12 months, usually down |

## 1. HM Land Registry Price Paid Data

| Item | Finding |
|---|---|
| Page | https://www.gov.uk/government/statistical-data-sets/price-paid-data-downloads |
| Files | `http://prod1.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-YYYY.csv` |
| Release | October 2026 data; files last modified 27 November 2026 |
| Licence | Open Government Licence v3.0, with separate limits on address fields |
| Integrity | Every file matched its published size and S3 checksum |
| Conversion | 2,047.1 MB CSV to 273.4 MB Parquet (zstd) in 26.2 s; peak process memory 1,004.8 MB with DuckDB capped at 1 GB and 4 threads |

**Layout (no header, 16 columns):** transaction ID, price, transfer date, postcode, property type (D, S, T, F, O), new build (Y/N), tenure (F/L), PAON, SAON, street, locality, town, district, county, PPD category, record status.

- **Category A** is a standard sale at full market value. **Category B** is an additional entry, such as a repossession, buy-to-let or company purchase. Category B is 9% of 2015 rows and 17% of 2025 rows, so headline medians should use category A.
- **Record status** is always `A` in the yearly files, because changes have already been applied.
- **Type O** (other, often commercial) should be left out of housing measures.

| Year | File bytes | Rows | Category A | Category B | Type O | No postcode |
|---|---:|---:|---:|---:|---:|---:|
| 2015 | 175,212,142 | 1,011,807 | 918,972 | 92,835 | 19,975 | 904 |
| 2016 | 181,690,195 | 1,046,907 | 922,835 | 124,072 | 45,911 | 3,294 |
| 2017 | 185,364,745 | 1,067,701 | 906,897 | 160,804 | 76,902 | 5,750 |
| 2018 | 180,185,473 | 1,037,678 | 875,575 | 162,103 | 71,513 | 5,134 |
| 2019 | 176,130,639 | 1,012,324 | 843,048 | 169,276 | 67,438 | 4,411 |
| 2020 | 156,407,216 | 898,370 | 753,695 | 144,675 | 56,355 | 3,225 |
| 2021 | 223,373,659 | 1,282,325 | 1,087,126 | 195,199 | 70,549 | 3,877 |
| 2022 | 187,984,456 | 1,077,653 | 910,157 | 167,496 | 61,174 | 2,957 |
| 2023 | 150,455,790 | 862,007 | 708,606 | 153,401 | 52,338 | 2,226 |
| 2024 | 162,693,950 | 932,974 | 764,804 | 168,170 | 54,349 | 2,735 |
| 2025 | 174,982,097 | 1,004,363 | 831,521 | 172,842 | 53,000 | 2,590 |
| 2026 (to 30 Oct) | 92,646,790 | 532,834 | 453,891 | 78,943 | 17,793 | 754 |

**Risks**
- **Coverage is England and Wales only.** The project was renamed in Phase 0b to reflect this.
- **Address data:** Royal Mail and Ordnance Survey allow personal or non-commercial use, and display for residential property price information services. Any other use needs Royal Mail's agreement.
- **Late registrations:** the monthly file still adds many 2025 sales, so recent totals will rise.

## 2. Monthly update file

`pp-monthly-update-new-version.csv` (same host), 16,670,465 bytes, same 16 columns, OGL v3.0.

| Status | Meaning | Rows | Dated before 2015 | How to apply |
|---|---|---:|---:|---|
| A | Added | 90,316 | 196 | Insert |
| C | Changed; the full replacement row is supplied | 3,818 | 1,263 | Overwrite by transaction ID |
| D | Deleted; the full old row is supplied | 1,408 | 13 | Delete by transaction ID |

- There were no duplicate transaction IDs in the file.
- **Tested against the yearly files (2015 onwards):** all 90,120 added and 2,555 changed rows are present with the same price, and none of the 1,395 deleted rows remain. The yearly files therefore already include this update.
- Draft logic is in `sql/merge_ppd_monthly_DRAFT.sql`, tested below.
- **If a month is missed,** reload the yearly files. The update can touch any year.

### First MERGE test (Phase 0b)

Run once on `phase0.ppd_columnstore` (2024 sales). The file is the current release, downloaded in Phase 0. No newer one had been published on 24 December 2026.

**The table was rewound first.** The 2024 yearly file already includes this update, so a direct run would have proved little. The test removed the 878 rows the update had added, restored the 113 it had deleted, and gave its 194 changed rows a dummy price of 1. The update does not supply old values, so the changed rows are a simulation. The untouched rowstore table served as the answer key.

| Action | Expected | Applied | Of which 2024 sales |
|---|---:|---:|---:|
| Added (insert) | 92,481 | 92,481 | 878 |
| Changed (update) | 194 | 194 | 194 |
| Deleted | 113 | 113 | 113 |

- The inserts are 90,120 `A` rows and 2,361 `C` rows. Most are for other years, because the draft accepts any sale from 2015 and the test table held only 2024. A full table would already hold the `C` rows and update them.
- It took 4.2 seconds, left no open transaction and created no duplicate IDs.
- **Result: all 932,974 sales from 2024 came back, with every field correct except one.**

**Issue found:** the 194 changed rows kept status `C`, but the yearly files store every live row as `A`. A table kept current by MERGE would slowly drift from one rebuilt from the yearly files. The draft was changed to store `A`.

### Fixed MERGE (Phase 0c): exact match

The columnstore test table was reloaded from `pp-2024.csv` and rewound as before. Only the update's 2024 rows were staged this time, so that the whole table could be compared with the 2024 file.

| Step | Rows |
|---|---:|
| 2024 yearly file | 932,974 |
| Before the MERGE (rewound) | 932,209 |
| Added | +878 |
| Changed (now stored as `A`) | 194 |
| Deleted | -113 |
| **After the MERGE** | **932,974** |

- **The table matches the 2024 yearly file exactly.** A hash of all 16 columns was compared for every row against the CSV: 0 rows only in the file, 0 only in the table, no duplicates. Letter case and spaces count in this comparison.
- All 932,974 rows have status `A`. The MERGE took 1.2 seconds.
- `tests/test_merge_result.py` repeats these checks. The database tests are skipped on a machine without the test table.
- **Limits:** the old values of changed rows were simulated with a dummy price. Still untested are a changed sale whose date moves before 2015, the duplicate-ID stop, and running the same file twice.

> **Later change (Phase 2 review):** the `phase0` test tables held address columns, so they were dropped from SQL Server and their scripts (`load_sqlserver_test.py`, `run_merge_test.py`, `test_merge_result.py`) were removed. They remain in the git history. Phase 3 replaces them, including the draft MERGE script.

## 3. SQL Server Express (database `uk_lagos`, 2024 sample)

| Table | Rows | Load time | Size | 2015-2026 estimate | Share of 10 GB limit |
|---|---:|---:|---:|---:|---:|
| Rowstore (clustered key on transaction ID) | 932,974 | 127.7 s | 126.5 MB | about 1,600 MB, 27 min | about 16% |
| Clustered columnstore, just after load | 932,974 | 25.1 s | 40.6 MB | about 510 MB, 5 min | about 5% |
| Clustered columnstore, once settled | 932,974 | - | 27.4 MB | about 345 MB | about 3% |

- Estimates scale by rows (11,766,943 / 932,974 = 12.6). Extra indexes and staging tables are not included, but there is ample room.
- Timings are single runs while downloads were using the disk and network, and rowstore ran first. Treat the gap as indicative.
- Rowgroups closed at 202,000-216,000 rows (`MEMORY_LIMITATION`) against an ideal of about 1 million. This is acceptable at this size.
- **Recommendation:** use columnstore for the sales fact table.
- The two test tables remain in schema `phase0` and can be dropped in Phase 1.

## 4. Postcode to local authority

| Item | Finding |
|---|---|
| Source | National Statistics Postcode Lookup, November 2026: https://www.arcgis.com/home/item.html?id=e1091ffdb7cd4755adf3d3fe48e4ebde (ONS Open Geography) |
| Size | 185,327,024 bytes zipped; main CSV 967,208,337 bytes; 2,731,804 postcodes |
| Licence | OGL v3.0, https://www.ons.gov.uk/methodology/geography/licences. Needs OS, Royal Mail and ONS attribution. Commercial use of Northern Ireland (BT) postcodes needs a separate licence; they are not needed here. |
| Join | `postcode` = `pcds`, returning `lad26cd` |

| 2024 result | Count | Share |
|---|---:|---:|
| All sales | 932,974 | 100% |
| Sales with a postcode | 930,239 | 99.71% |
| Sales matched | 930,149 | 99.70% of all, **99.99% of postcoded** |
| Distinct postcodes matched | 526,621 of 526,649 | 99.99% |

- Closed postcodes must be kept in the lookup: 929 sales in 2024 use one.
- The lookup gives today's boundaries for every year. That keeps trends consistent, but older district names in Price Paid will differ.
- Most unmatched sales are category B rows without a postcode. Report them as "unknown" and do not guess.

## 5. ONS Price Index of Private Rents (PIPR)

| Item | Finding |
|---|---|
| Page | https://www.ons.gov.uk/economy/inflationandpriceindices/datasets/priceindexofprivaterentsukmonthlypricestatistics |
| File | 16 December 2026 edition, 19,016,471 bytes (xlsx); next release 20 January 2027 |
| Licence | OGL v3.0 |
| Content | Average monthly rent (GBP) and index, by bedrooms (1, 2, 3, 4+) **and separately** by type (detached, semi, terraced, flat) |
| Range | January 2015 to November 2026, monthly; 143 months for every authority with no missing overall rents |
| Geography | 294 English and 22 Welsh authorities, regions and countries; Scotland by rental market area |

- **Join: 99.66% of 2024 sales reach a rent.** The only authorities without one are City of London (339 sales) and Isles of Scilly (27).
- PIPR's types match Price Paid's D, S, T and F.
- **Yield test, 2025** (annual rent / median category A price, current-year values, 316 authorities per type). These are feasibility figures, not results:

| Type | Middle authority | 5th to 95th percentile | Authorities with under 30 sales |
|---|---:|---:|---:|
| Flat | 6.01% | 4.80-7.51% | 8 |
| Terraced | 4.99% | 3.92-6.71% | 0 |
| Semi-detached | 4.43% | 3.59-5.30% | 3 |
| Detached | 3.73% | 2.80-4.52% | 9 |

**Risks**
- PIPR is labelled "official statistics in development" and can be revised.
- Rents include existing tenancies, so they may sit below what a new landlord could charge.
- The homes sold and the homes rented are different mixes. Hide yields based on fewer than 30 sales.

## 6. House price to residence-based earnings ratio

| Item | Finding |
|---|---|
| Page | https://www.ons.gov.uk/peoplepopulationandcommunity/housing/datasets/ratioofhousepricetoresidencebasedearningslowerquartileandmedian |
| File | `aff2ratioofhousepricetoresidencebasedearnings.xlsx`, 438,156 bytes; released 26 March 2026, next due March 2027 |
| Licence | OGL v3.0 |
| Content | Median ratio by authority, 2002-2025 (Table 5c), with the median prices behind it (Table 5a) |
| Join | All 318 codes match the 2024 Price Paid authorities |

For validation, compare our medians with Table 5a, which uses years ending September, not calendar years.

## 7. CBN exchange rates

| Item | Finding |
|---|---|
| Page | https://www.cbn.gov.ng/rates/ExchRateByCurrency.html |
| Data | `https://www.cbn.gov.ng/api/GetAllExchangeRates`, the JSON feed the page itself loads; 8,251,710 bytes, 63,034 rows |
| Access | Not blocked; robots.txt does not exclude it. One request returns the whole history. |
| USD | 6,136 daily rows, 10 December 2001 to 24 December 2026 |
| GBP | 6,129 daily rows, same range |
| Fields | Buying, central and selling rate |
| Licence | **No reuse terms found** on the pages checked. Credit CBN and confirm the terms before republishing the raw series. |

- From 2015 no month is missing. The only gap over 6 days is 10-21 May 2021.
- There are 5 (USD) and 6 (GBP) duplicate dates, and three GBP days where buying is above selling. These need cleaning.
- The rate jumped by over 12% in a day 22 times for USD since 2015, mostly between October 2023 and April 2024, often reversing within days. **Use monthly medians, not single days.**
- The median USD rate went from 415.9 in 2022 to 1,537.9 in 2024. Show Lagos figures in both naira and pounds.
- These are official rates. The rate an investor actually got may have differed, especially before the June 2023 change.
- A second feed (`/api/GetAllNFEM_Rates`, 146,388 bytes, 518 rows) covers USD market trades only and is not needed.

## 8. Nigeria Property Centre

Pages read in Phase 0: the [terms of use](https://nigeriapropertycentre.com/terms-of-use), robots.txt and the [market reports list](https://nigeriapropertycentre.com/market-reports). In Phase 0b: eight average-price pages (listed below). No listings were opened, and no prices, rents or yields are recorded here.

### Quarterly reports

| Report | URL | Published | Covers | Status |
|---|---|---|---|---|
| Q4 2026 | https://nigeriapropertycentre.com/market-reports/q4-2026 | 3 Oct 2026, updated 21 Dec 2026 | 1 Oct to 31 Dec 2026 | **Not final** |
| Q3 2026 | https://nigeriapropertycentre.com/market-reports/q3-2026 | 7 Aug 2026, updated 28 Sep 2026 | 1 Jul to 30 Sep 2026 | Quarter closed |

- **Licence:** published market data is CC BY 4.0, including commercial use. Credit NPC, link to the report and the licence, and say if figures were changed. Separate permission is not needed for this data.
- **Automated access** is allowed for market data pages at a reasonable rate. It is not allowed for the rest of the site, and listings are not covered by the licence.
- **Method:** figures are median asking prices in naira. Groups with fewer than 20 listings and listings priced in US dollars are left out, which may under-represent the top of the Lagos market.
- **Reports are revised after publication,** so save the access date with every figure.

### Monthly index for Lagos (Phase 0b)

**Result: snapshot only.** There are 3 comparable months, against the 12 needed for even a short trend.

| Period | What is published for Lagos | Method | Usable as a trend? |
|---|---|---|---|
| 2012-2025 | **One figure per year**, not monthly | Previous | No |
| August 2026 | One figure | Previous | No |
| September-November 2026 | **3 consecutive months**, asking price and asking rent | Version 2 | No, too short |
| December 2026 | Due 6 January 2027 | Version 2 | - |

- **The method changed in September 2026.** Before, the figure was the median asking price of listings created in the previous six months. Now it is a grouped median of flats and houses with 1-5 bedrooms that were live or first published in the month. NPC says the two cannot be compared and calculates no change across the break.
- **Reconstructed months:** the Lagos pages label both September and October 2026 "Reconstructed" (worked out later from archived listings). The methodology page mentions only September.
- **Earliest dates under the 12 and 24 month rule:** 12 comparable months arrive with the August 2027 figures (a "short trend"), and 24 with August 2028.

| Lagos areas, November 2026 | Rent | Sale |
|---|---:|---:|
| Areas listed | 47 | 49 |
| With a published figure | 30 | 41 |
| With 100 or more listings | 20 | 25 |

**20 areas have at least 100 listings for both rent and sale:** Lekki, Ikoyi, Ajah, Victoria Island, Ikeja, Ibeju Lekki, Magodo, Gbagada, Yaba, Surulere, Maryland, Ogudu, Isolo, Ketu, Ikorodu, Shomolu, Ojodu, Isheri North, Ilupeju and Eko Atlantic City. These are the best candidates for the snapshot. The rest have small samples, 3-month pooled figures or no figure.

- **Did the area set change?** NPC does not say. The pages checked in detail (Lagos, Lekki and Ikeja) all have the same periods and the same break. Areas with too few listings can drop in or out each month. The quarterly reports went from 47 areas nationally in Q3 to 45 in Q4.
- **Bedrooms and type:** Lagos figures are also split by flat or house and by 1-5 bedrooms. NPC publishes its own gross yields where both sides have 100 or more listings.

**Why the monthly index was chosen (Phase 0c)**
- The monthly index covers only September onwards in the current method. July and August are available only through the Q3 quarterly report, so the window starts in September.
- The quarterly reports and monthly index use **different methods** (for example, quarterly leaves out US dollar listings; monthly converts them). They are not mixed: only the monthly index is used.

Pages opened: [index](https://nigeriapropertycentre.com/market-trends/average-prices), [methodology](https://nigeriapropertycentre.com/market-trends/average-prices/methodology), and the rent and sale pages for [Lagos](https://nigeriapropertycentre.com/market-trends/average-prices/for-rent/lagos), [Lekki](https://nigeriapropertycentre.com/market-trends/average-prices/for-rent/lagos/lekki) and [Ikeja](https://nigeriapropertycentre.com/market-trends/average-prices/for-rent/lagos/ikeja).

## 9. UK House Price Index (added in Phase 1)

**Status: pass.** It covers every region and property type needed, plus an England and Wales total.

| Item | Finding |
|---|---|
| Page | https://www.gov.uk/government/statistical-data-sets/uk-house-price-index-data-downloads-october-2026 |
| Main file | https://publicdata.landregistry.gov.uk/market-trend-data/house-price-index-data/UK-HPI-full-file-2026-10.csv |
| Format | CSV with header, 54 columns, 35,350,468 bytes, 153,135 rows. Dates are DD/MM/YYYY. |
| By property type only | `Average-prices-Property-Type-2026-10.csv`, 16,541,856 bytes |
| Edition | October 2026, published 16 December 2026 |
| Licence | OGL v3.0 |
| Latest month | **October 2026.** November is due 20 January 2027 (date from the project brief; not confirmed on GOV.UK). |
| Range | England and Wales from 1995 |
| Property types | Detached, semi-detached, terraced, flat and all |
| Geography | 9 English regions, Wales, England, **England and Wales total (K04000001)** and local authorities |
| Completeness | January 2015 to October 2026: all 142 months, for every region and type |
| Joins | All PIPR regions and authorities match by code. Of the 318 Price Paid authorities, only Isles of Scilly is missing. |

**Revision policy**
- The previous 12 months are revised every month. The whole series can also be revised for method changes or errors.
- The first estimate uses about 40% of eventual sales, the second about 80% and the third about 85%.
- First estimates tend to fall. In past data for England, the 13th estimate was typically 1.6% below the first, but the third was only 0.2% below. **A March 2027 re-pull will therefore catch only part of the revision.**

**Risks**
- The average price is a mix-adjusted **geometric mean**. It must not be mixed with Price Paid medians.
- Sales volumes and new-build prices are held back for the latest two months.
- PIPR has no England and Wales combined rent, so a combined yield cannot be read straight from the sources.
- New builds register late: they are 0.4% of 2026 category A sales so far, against 7.3% of 2025 and 13.5% of 2019.

**Checksum of the main file (SHA-256):** `5e8af0b316c6a7ab2495d85f36445b86b758f826f2dac272a5d37fc44d573e35`

## Attribution to carry into the dashboard

- Contains HM Land Registry data (c) Crown copyright and database right 2021. This data is licensed under the Open Government Licence v3.0. *(Wording and year as given on the HM Land Registry page.)*
- UK House Price Index: Contains HM Land Registry data (c) Crown copyright and database right 2020. This data is licensed under the Open Government Licence v3.0. *(Year as given on the UK HPI page.)*
- Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data (c) Crown copyright and database right 2026. Contains Royal Mail data (c) Royal Mail copyright and database right 2026.
- Source: Nigeria Property Centre, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with the series, month and a link to the page or report used, and a note if figures were changed (for example, converted to pounds).
- Exchange rates: Central Bank of Nigeria; monthly medians calculated by this project.

## Reproduce

```
python src/download_ppd.py
python src/build_ppd_parquet.py
python src/build_ons_parquet.py
python src/load_sqlserver_test.py 2024
python src/run_merge_test.py
python src/check_joins.py geo rows monthly
python src/check_ons_ratio.py
python -m pytest
```

The UK HPI, NSPL, PIPR, earnings-ratio and CBN files were downloaded separately with curl from the sources above into `data/raw`. Tests: 14 passed.
