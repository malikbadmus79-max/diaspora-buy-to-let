# Phase 0 result: data and feasibility check

All sources accessed **24 December 2026**. Sizes are in bytes or decimal MB unless stated; SQL Server sizes are in MiB.

## Recommendation: GO WITH CHANGES

The UK side is ready. The Lagos side is usable, but it is a snapshot and not a history.

1. **UK: January 2015 to 2026.** ONS local rents start in January 2015, so this is the longest range that supports yields. Use 2015-2025 for full-year comparisons and label 2026 as part-year (sales to 30 October 2026, with recent months still filling up).
2. **Lagos: Q3 and Q4 2026 only**, unless another licensed source is found. Do not show a Lagos trend beside the UK trend. Take Q4 figures after the quarter closes on 31 December 2026.
3. **Label the price types.** UK prices are completed sales; UK rents cover new and existing tenancies; Lagos prices and rents are asking figures. The two gross yields are not like for like.
4. **Compare yields by property type, not by bedrooms.** Price Paid has no bedroom count.
5. **Publish UK results by local authority only**, with no addresses or postcodes (see the licence note in check 1).

**Decision needed before Phase 1:** accept a Lagos snapshot, or look at NPC's monthly average-price pages as a possible longer series. Those pages fall under the same CC BY 4.0 licence, but they were not opened in Phase 0, so their history is unknown.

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
| 2 | Monthly update | Pass (MERGE drafted, not run) | 95,542 rows: 90,316 A, 3,818 C, 1,408 D | A missed month leaves the table out of date |
| 3 | SQL Server Express | Pass | 2015-2026 estimate: 1.6 GiB rowstore, 0.3-0.5 GiB columnstore | Low memory produces small rowgroups |
| 4 | Postcode to local authority | Pass | 99.99% of postcoded sales matched | 0.3% of sales have no postcode |
| 5 | ONS private rents (PIPR) | Pass | 99.66% of sales reach a rent | "In development" statistics; no bedroom by type split |
| 6 | Earnings ratio | Pass | 318 of 318 authority codes match | Annual only, to 2025 |
| 7 | CBN exchange rates | Pass, reuse terms unclear | Daily USD and GBP since 10 Dec 2001 | Rate spikes; no reuse licence found |
| 8 | Nigeria Property Centre | Pass, limited | 2 quarterly reports | No long history |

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
- **Coverage is England and Wales only.** The project title says "UK"; the dashboard should say "England and Wales" for prices and yields.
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
- Draft logic is in `sql/merge_ppd_monthly_DRAFT.sql`. **It has not been run or syntax-checked.** It is written to be safe to rerun and to handle dates that move in or out of range.
- **If a month is missed,** reload the yearly files. The update can touch any year.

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

Pages read: the [terms of use](https://nigeriapropertycentre.com/terms-of-use), robots.txt and the [market reports list](https://nigeriapropertycentre.com/market-reports). No listings or report pages were opened by the project. A general web search also returned short extracts from NPC reports; none of those figures are used here.

| Report | URL | Published | Covers | Status |
|---|---|---|---|---|
| Q4 2026 | https://nigeriapropertycentre.com/market-reports/q4-2026 | 3 Oct 2026, updated 21 Dec 2026 | 1 Oct to 31 Dec 2026 | **Not final** |
| Q3 2026 | https://nigeriapropertycentre.com/market-reports/q3-2026 | 7 Aug 2026, updated 28 Sep 2026 | 1 Jul to 30 Sep 2026 | Quarter closed |

- **Licence:** published market data is CC BY 4.0, including commercial use. Credit NPC, link to the report and the licence, and say if figures were changed. Separate permission is not needed for this data.
- **Automated access** is allowed for market data pages at a reasonable rate. It is not allowed for the rest of the site, and listings are not covered by the licence.
- **Method:** figures are median asking prices in naira. Groups with fewer than 20 listings and listings priced in US dollars are left out, which may under-represent the top of the Lagos market.
- **Reports are revised after publication,** so save the access date with every figure.

## Attribution to carry into the dashboard

- Contains HM Land Registry data (c) Crown copyright and database right 2021. This data is licensed under the Open Government Licence v3.0. *(Wording and year as given on the HM Land Registry page.)*
- Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data (c) Crown copyright and database right 2026. Contains Royal Mail data (c) Royal Mail copyright and database right 2026.
- Source: Nigeria Property Centre, CC BY 4.0, with a link to the report used.
- Source: Central Bank of Nigeria.

## Reproduce

```
python src/download_ppd.py
python src/build_ppd_parquet.py
python src/build_ons_parquet.py
python src/load_sqlserver_test.py 2024
python src/check_joins.py geo rows monthly
python -m pytest
```

The NSPL, PIPR, earnings-ratio and CBN files were downloaded separately with curl from the sources above into `data/raw`. Tests: 8 passed.
