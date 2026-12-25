# Phase 4 result: validation against official figures

**England & Wales vs Lagos Property: Prices, Rents and Gross Yields for Diaspora Investors**

25 December 2026. **Status: for review.** Of 15 checks, **7 pass and 8 fail**. The failures are kept as failures: no tolerance or figure was changed after the results were seen.

- **Prices are sound.** Settled medians for England and Wales match ONS within 0.41%. Regional medians for years ending September 2016 to 2024 match ONS's latest workbook within 0.30%.
- **CPIH and Lagos figures match exactly.**
- **Most failures come from late registrations.** Our files are newer than the official figures, so they hold sales that were registered later.
- **One gap is only partly explained:** UK HPI counts about 2-3% more existing homes than we do. One recent gap (2026) is not explained. See [section 5](#5-what-is-not-proven).

## 1. Pass or fail

A check passes only if **every** cell is inside its tolerance. Gap = our figure / official figure - 1.

| Check | Compared with | Tolerance | Cells | Outside | Middle gap | Lowest to highest | Result |
|---|---|---|---:|---:|---:|---|---|
| **S1** Sales counts, years ending Dec 2015 to Sep 2021 | ONS dataset 6 | ±1% | 288 | 49 | 0.11% | 0.02% to 2.66% | **FAIL** |
| **S2** Same, by property type | ONS dataset 6 | ±2% | 1,152 | 70 | 0.12% | -0.05% to 6.87% | **FAIL** |
| **S3** Sales counts, years ending Dec 2021 to Mar 2023 | ONS dataset 6 | -1% to +15% | 72 | 25 | 10.34% | 2.48% to 28.75% | **FAIL** |
| **S4** Monthly counts, Jan 2015 to Dec 2024 | UK HPI volumes | ±2% | 1,440 | 749 | -1.43% | -7.49% to 12.57% | **FAIL** |
| **S5** Monthly counts, Jan 2025 to Aug 2026 | UK HPI volumes | ±5% | 240 | 67 | -2.76% | -18.08% to 0.47% | **FAIL** |
| **S6** Regions plus Unknown = England and Wales | Internal | Exact | 142 | 0 | 0 | 0 | **PASS** |
| **M1** Median, England and Wales, and England, to Sep 2021 | ONS dataset 9 | ±0.5% | 48 | 0 | 0.00% | 0.00% to 0.41% | **PASS** |
| **M2** Median, regions and Wales, to Sep 2021 | ONS dataset 9 | ±1% | 240 | 2 | 0.00% | -0.49% to 1.08% | **FAIL** |
| **M3** Median by property type, to Sep 2021 | ONS dataset 9 | ±2% | 1,152 | 2 | 0.00% | -0.51% to 2.08% | **FAIL** |
| **M4** Median, years ending Dec 2021 to Mar 2023 | ONS dataset 9 | ±2% | 72 | 22 | 1.38% | -1.87% to 8.20% | **FAIL** |
| **M5** Median, years ending Sep 2016 to 2024 (seen before) | ONS earnings workbook | ±1% | 108 | 0 | 0.00% | 0.00% to 0.30% | **PASS** |
| **M6** Median, year ending Sep 2025 (seen before) | ONS earnings workbook | ±3% | 12 | 0 | 1.18% | 0.52% to 2.33% | **PASS** |
| **C1** CPIH, every month and year (seen before) | ONS L522 | Exact | 154 | 0 | 0 | 0 | **PASS** |
| **N1** Lagos figures traced to source (seen before) | NPC pages | 0 errors | 1,355 | 0 | | | **PASS** |
| **N2** 20 / 100 listing minimums are flags (seen before) | Project rule | 0 errors | 1,355 | 0 | | | **PASS** |

- **Tolerances and reasons** are in [validation_rules.json](validation_rules.json). They were committed (`1270fc7`) before these gaps were calculated, and a test fails if the file changes.
- **"Seen before"** means a similar comparison was made in an earlier phase, so the check confirms a known result and is not a blind test. S6 is also in this group.
- **Every one of the 986 mismatches** is listed with its size and cause in [validation_mismatches.csv](validation_mismatches.csv). Totals are in [validation_summary.csv](validation_summary.csv).
- **No official body publishes a median by region for single months.** The finest official medians cover rolling 12 months, each quarter, up to March 2023. Monthly regional **counts** can be compared only with UK HPI volumes.

## 2. Late registrations

A sale appears in Price Paid Data only when it is registered. HM Land Registry says this usually takes 2 weeks to 2 months, and longer for new homes. Its first monthly estimate uses about 40% of the final sales, the second about 80% and the third about 85% ([method](https://www.gov.uk/government/publications/about-the-uk-house-price-index/about-the-uk-house-price-index)).

**So recent months show fewer sales than later releases will.** Our own files show it. This is what the October 2026 update added, by month of sale:

| Month of sale | Sales now | Added by this one update | Share |
|---|---:|---:|---:|
| October 2026 | 19,260 | 19,260 | 100% |
| September 2026 | 40,059 | 21,591 | 54% |
| August 2026 | 44,978 | 3,154 | 7% |
| July 2026 | 50,639 | 1,270 | 3% |
| June 2026 | 49,107 | 5,453 | 11% |
| May 2026 | 49,521 | 4,298 | 9% |
| December 2025 | 68,611 | 5,674 | 8% |

- October 2025 now has 80,771 sales, against 19,260 for October 2026. That is **not** a 76% fall in the market.
- **New homes take far longer.** Of the 5,674 sales added for December 2025, 3,875 were new homes. Only 1,676 new homes sold in January to August 2026 are registered so far, against 60,857 for all of 2025.
- **Effect on prices:** new homes usually cost more, so early medians tend to rise later. The year ending September 2025 has already risen by 0.5% to 2.3% since ONS published it (M6).

## 3. Why the ONS checks failed (S1, S2, S3, M2, M3, M4)

ONS last published these tables on 20 September 2023. Our files run to October 2026 and hold the sales registered in between.

| England and Wales, year ending | ONS count | Our count | Extra | Of which new homes | Gap, new homes | Gap, existing homes |
|---|---:|---:|---:|---:|---:|---:|
| Dec 2018 | 874,959 | 875,575 | 616 | 99 | 0.1% | 0.1% |
| Dec 2019 | 841,359 | 843,048 | 1,689 | 541 | 0.5% | 0.2% |
| Dec 2020 | 743,790 | 753,695 | 9,905 | 5,015 | 5.3% | 0.8% |
| Sep 2021 | 1,125,783 | 1,151,767 | 25,984 | 13,339 | 11.8% | 1.3% |
| Mar 2022 | 951,024 | 999,264 | 48,240 | 25,002 | 29.0% | 2.7% |
| Mar 2023 | 701,373 | 873,352 | 171,979 | 87,605 | 353.8% | 12.5% |

- **The pattern fits late registration.** The gap is close to zero in old years and grows as the year gets closer to ONS's publication date. New homes are about one sale in eight but about half of the extra sales.
- **Counts (S1, S2, S3):** all 144 failures are for years ending in 2020 or later, and in every one ours is higher.
- **Medians (M2, M3, M4):** we compared existing homes only, using ONS dataset 11. **All 26 failing cells then fall within 1.7%, and the four in M2 and M3 become exactly 0.** The failures come from new homes registered late.
- **Two of our tolerances were too tight.** We expected years up to September 2021 to be settled by September 2023, and at most 15% to be missing from later years. The backlog for new homes was larger than that. The tolerances stay as they were, and the checks stay failed.

## 4. Why the UK HPI counts failed (S4, S5)

UK HPI volumes are the only official count by region and month. Three different things are going on.

| England and Wales | Gap, new homes | Gap, existing homes |
|---|---:|---:|
| 2017 | +0.3% | -2.3% |
| 2018 | +0.2% | -2.3% |
| 2019 | +1.6% | -2.9% |
| 2020 | **+45.1%** | +0.2% |
| 2021 | +5.3% | -2.8% |
| 2022 | +6.6% | -1.7% |
| 2023 | **+34.9%** | +3.7% |
| 2024 | +14.3% | 0.0% |
| 2025 | -1.0% | -1.5% |
| 2026, January to August | -71.2% | -6.5% |

1. **Ours is higher: 262 cells, mostly 2020, 2023 and 2024. Late registrations.** UK HPI revises a month for 12 months and then fixes it, with one extra catch-up in September 2024 that went back to January 2022. We keep adding late sales. The data shows this clearly: the shortfall of new homes in UK HPI grows each month to 14,852 against 7,627 in December 2020, then falls back in January 2021. The same step appears between March and April 2016, which explains the six cells for December 2015.
2. **Ours is lower: 487 cells in 2015 to 2024. UK HPI counts more existing homes than category A.** The gap is steady at 2-3% a year. Our count is not short, because ONS's own count from Price Paid Data agrees with ours: for 2018, ONS has 874,959, we have 875,575 and UK HPI has 893,383. Repossessions are category B, so we leave them out, and they are part of the reason (section 5).
3. **Ours is lower: 67 cells, December 2025 to August 2026. Not explained** (section 5).

## 5. What is not proven

- **Which extra existing homes UK HPI counts.** From May 2016 to December 2019 it has 68,746 more than we do. HM Land Registry's published repossession volumes for the same months are 30,539, so they could explain **at most 44%**. The link is strong (correlation 0.79 by region and month, and both are highest in the North East), but the published method does not say whether volumes include them. The other 56% or more is unexplained.
- **The 2026 gap, up to 18% in July 2026.** UK HPI was published on 16 December and our files on 27 November, so UK HPI may simply hold later registrations. We cannot confirm this, because the UK HPI cut-off date is not stated. The next Price Paid release will show whether the gap closes.
- **Late registration in S4 for 2023 and 2024** rests on the revision policy and the pattern. There are no ONS counts after March 2023 to confirm it.

## 6. UK HPI prices: sense check only

UK HPI is not expected to match our medians, so it has no pass or fail. All three expectations set beforehand were met, across 10 regions (with Wales) and 2015 to 2025:

| Expectation | Result |
|---|---|
| (a) Every region and year within 25% | Our median is 12.1% below to 21.0% above UK HPI |
| (b) Regions in nearly the same price order, rank correlation at least 0.9 | Lowest year 0.948 |
| (c) Yearly changes in the same direction at least 80% of the time | 92.9% of 84 cases |

| 2025 | Our median | UK HPI average | Gap |
|---|---:|---:|---:|
| North East | £178,000 | £158,433 | +12.4% |
| North West | £230,000 | £211,851 | +8.6% |
| Yorkshire and The Humber | £220,000 | £203,057 | +8.3% |
| East Midlands | £252,450 | £237,373 | +6.4% |
| West Midlands | £257,000 | £245,005 | +4.9% |
| East of England | £350,000 | £333,748 | +4.9% |
| London | £530,000 | £562,498 | -5.8% |
| South East | £385,000 | £379,281 | +1.5% |
| South West | £314,160 | £300,259 | +4.6% |
| Wales | £220,000 | £208,687 | +5.4% |
| **England and Wales** | £299,999 | £283,473 | +5.8% |

**Why they differ:** UK HPI is a geometric mean for a fixed mix of homes. Ours is the middle price of the homes that actually sold, so it moves when the mix changes. We have not measured how much of each region's gap comes from each reason. Use UK HPI for price **growth**, and our median for what buyers **paid**.

## 7. CPIH and Lagos

- **CPIH:** all 143 months and 11 yearly figures equal the ONS file, which the check reads again without using our loading code.
- **Lagos:** all 1,355 rows trace to a page address, a month and the date we read it. Value, price range, listing count and release date all match the figures taken from that page. No published figure in the three months is missing.
- **This trace is offline.** It uses the figures saved when we read the pages in Phase 2, because we agreed not to fetch the pages again. It proves that nothing changed on the way to the warehouse, not that NPC's pages still show the same figures.
- **Listing minimums:** the 20 and 100 flags were worked out again for every row and all match. Rows below the minimum are still in the table, and no yield uses fewer than 100 listings.

## 8. Decisions for you

1. **Recent months in Power BI.** I suggest marking sales counts for the latest three months (August to October 2026) as "incomplete", and showing no new-home figures for 2026.
2. **The UK HPI volume gap.** I suggest using our category A counts as the sales figure, because they agree with ONS, and not showing UK HPI volumes beside them.

## 9. How to repeat

```
python src/validate.py --causes
python -m pytest tests/test_validation.py
```

- The script takes about 40 seconds and needs the warehouse. `--causes` prints the evidence tables behind sections 2 to 5. Causes are worked out after pass or fail and cannot change it.
- Files used only for validation are listed in [validation_sources.csv](validation_sources.csv). They are not loaded into the warehouse.
- Sources: ONS House Price Statistics for Small Areas, datasets 6, 7, 9 and 11, and HM Land Registry repossession volumes, both under the Open Government Licence v3.0.
