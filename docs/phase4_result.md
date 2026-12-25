# Phase 4 result: validation against official figures

**England & Wales vs Lagos Property: Prices, Rents and Gross Yields for Diaspora Investors**

25 December 2026. **Status: accepted; review decisions are included ([section 8](#8-review-decisions)).**

| Status | Checks | Which |
|---|---:|---|
| **Pass** | 7 | S6, M1, M5, M6, C1, N1, N2 |
| **Fail-explained** | 6 | S1, S2, S3, M2, M3, M4 |
| **Fail-partly explained** | 1 | S4 |
| **Fail-unexplained** | 1 | S5 |

**Six of the seven passes were not blind tests.** S6, M5, M6, C1, N1 and N2 repeat comparisons already made in earlier phases, so we expected them to pass. **Only M1 was a blind test that passed.** All eight failures were blind.

No tolerance or figure was changed after the results were seen. "Explained" describes the cause; the check still failed.

- **Prices are sound.** Settled medians for England and Wales match ONS within 0.41% (M1, blind). Regional medians for years ending September 2016 to 2024 match ONS's latest workbook within 0.30% (M5, seen before).
- **CPIH and Lagos figures match exactly** (seen before).
- **Most failures come from late registrations.** Our files are newer than the official figures, so they hold sales that were registered later.
- **One gap is only partly explained:** UK HPI counts about 2-3% more existing homes than we do. One recent gap (2026) is not explained. See [section 5](#5-known-limitations).

## 1. Pass or fail

A check passes only if **every** cell is inside its tolerance. Gap = our figure / official figure - 1.

| Check | Compared with | Tolerance | Cells | Outside | Middle gap | Lowest to highest | Status |
|---|---|---|---:|---:|---:|---|---|
| **S1** Sales counts, years ending Dec 2015 to Sep 2021 | ONS dataset 6 | ±1% | 288 | 49 | 0.11% | 0.02% to 2.66% | **Fail-explained** |
| **S2** Same, by property type | ONS dataset 6 | ±2% | 1,152 | 70 | 0.12% | -0.05% to 6.87% | **Fail-explained** |
| **S3** Sales counts, years ending Dec 2021 to Mar 2023 | ONS dataset 6 | -1% to +15% | 72 | 25 | 10.34% | 2.48% to 28.75% | **Fail-explained** |
| **S4** Monthly counts, Jan 2015 to Dec 2024 | UK HPI volumes | ±2% | 1,440 | 749 | -1.43% | -7.49% to 12.57% | **Fail-partly explained** |
| **S5** Monthly counts, Jan 2025 to Aug 2026 | UK HPI volumes | ±5% | 240 | 67 | -2.76% | -18.08% to 0.47% | **Fail-unexplained** |
| **S6** Regions plus Unknown = England and Wales (seen before) | Internal | Exact | 142 | 0 | 0 | 0 | **Pass** |
| **M1** Median, England and Wales, and England, to Sep 2021 | ONS dataset 9 | ±0.5% | 48 | 0 | 0.00% | 0.00% to 0.41% | **Pass** |
| **M2** Median, regions and Wales, to Sep 2021 | ONS dataset 9 | ±1% | 240 | 2 | 0.00% | -0.49% to 1.08% | **Fail-explained** |
| **M3** Median by property type, to Sep 2021 | ONS dataset 9 | ±2% | 1,152 | 2 | 0.00% | -0.51% to 2.08% | **Fail-explained** |
| **M4** Median, years ending Dec 2021 to Mar 2023 | ONS dataset 9 | ±2% | 72 | 22 | 1.38% | -1.87% to 8.20% | **Fail-explained** |
| **M5** Median, years ending Sep 2016 to 2024 (seen before) | ONS earnings workbook | ±1% | 108 | 0 | 0.00% | 0.00% to 0.30% | **Pass** |
| **M6** Median, year ending Sep 2025 (seen before) | ONS earnings workbook | ±3% | 12 | 0 | 1.18% | 0.52% to 2.33% | **Pass** |
| **C1** CPIH, every month and year (seen before) | ONS L522 | Exact | 154 | 0 | 0 | 0 | **Pass** |
| **N1** Lagos figures traced to source (seen before) | NPC pages | 0 errors | 1,355 | 0 | | | **Pass** |
| **N2** 20 / 100 listing minimums are flags (seen before) | Project rule | 0 errors | 1,355 | 0 | | | **Pass** |

- **Tolerances and reasons** are in [validation_rules.json](validation_rules.json). They were committed (`1270fc7`) before these gaps were calculated, and a test fails if the file changes.
- **"Seen before"** means a similar comparison was made in an earlier phase, so the check confirms a known result.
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
- **Two of our tolerances were too tight.** We expected years up to September 2021 to be settled by September 2023, and at most 15% to be missing from later years. The backlog for new homes was larger than that. The tolerances stay as they were, and the checks still count as failed.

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
2. **Ours is lower: 487 cells in 2015 to 2024. UK HPI counts more existing homes than category A.** The gap is steady at 2-3% a year. Our count is not short, because ONS's own count from Price Paid Data agrees with ours: for 2018, ONS has 874,959, we have 875,575 and UK HPI has 893,383. Repossessions are category B, so we leave them out, and they may be part of the reason (section 5).
3. **Ours is lower: 67 cells, December 2025 to August 2026. Not explained** (section 5).

## 5. Known limitations

### L1. UK HPI counts 2-3% more existing homes than we do (S4, partly explained)

**Adding category B does not close the gap.** Category B holds repossessions, many buy-to-lets and company purchases. We tested category A plus B, homes only, against UK HPI volumes:

| England and Wales | UK HPI | Category A | Gap | A plus B | Gap |
|---|---:|---:|---:|---:|---:|
| 2015 | 939,500 | 918,972 | -2.2% | 991,832 | +5.6% |
| 2017 | 925,516 | 906,897 | -2.0% | 990,799 | +7.1% |
| 2019 | 862,805 | 843,048 | -2.3% | 944,886 | +9.5% |
| 2021 | 1,108,739 | 1,087,126 | -1.9% | 1,211,776 | +9.3% |
| 2025 | 844,016 | 831,521 | -1.5% | 951,363 | +12.7% |

- A plus B is too high in **every** year from 2015 to 2026. It puts **none** of the 1,440 S4 cells within 2%, against 691 for category A alone.
- So UK HPI does not count all of category B. It could count a small part of it, but Price Paid Data does not say which category B sales are repossessions, so we cannot test that directly.
- **Repossessions could explain at most 44%.** From May 2016 to December 2019 UK HPI has 68,746 more existing homes than we do, and published repossessions are 30,539. The two move together (correlation 0.79 by region and month), but the published method does not say whether volumes include them.
- **Effect:** none on prices. Our counts agree with ONS, so the dashboard uses ours.

### L2. The 2026 gap (S5, unexplained)

- UK HPI holds more sales than we do from December 2025, by up to 18% in one region in July 2026. All 67 cells outside the tolerance are in December 2025 to August 2026.
- UK HPI was published on 16 December and our files on 27 November, so UK HPI may simply hold later registrations. Its cut-off date is not stated, so we cannot confirm this.
- **Plan: run S5 again when the next Price Paid release (November 2026 data) is loaded.** Same 240 cells, same October 2026 UK HPI edition, same 5% tolerance:
  - If the gap shrinks to the usual 1-3%, late registration is the cause and S5 becomes explained or passes.
  - If it does not shrink, it stays unexplained, and we ask HM Land Registry.

### L3. Late registration after March 2023

For 2023 and 2024, the late-registration cause in S4 rests on the UK HPI revision policy and the pattern. There are no ONS counts after March 2023 to confirm it.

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

## 8. Review decisions

**Recent sales in Power BI.** These rules apply to counts and medians. They are set in one place, the view `agg.sale_summary_safe`, and every sales view carries `data_status` and a `status_note`:

| Month of sale | Shown as |
|---|---|
| To December 2024 | Settled |
| January 2025 to February 2026 | Provisional (rule from earlier phases, kept) |
| March to July 2026 | **Provisional** |
| August and September 2026 | **Incomplete** |
| October 2026 | **Left out** |
| New builds, 2025 | **Provisional** |
| New builds, 2026 | **Hidden** |

- **This replaces the earlier rule** that left all 2026 prices blank. Monthly medians for January to September 2026 are now shown, with their label.
- **2026 medians can look too low.** Hardly any new builds are registered yet, and new builds usually cost more. The `status_note` says so.
- **The year 2026 has no row** in the yearly view, because it is unfinished and would include October.
- **The month rules move forward by themselves.** When November 2026 is loaded, November is left out and October becomes "Incomplete". The new-build rule does not move: 2026 stays hidden until someone checks and changes it.

**Sales counts.** The dashboard uses our own counts. UK HPI volumes were removed from `pbi.hpi` and are now only in `pbi.validation_hpi_volume`, for the validation page.

**New views for Power BI:**

| View | Rows | Holds |
|---|---:|---|
| `pbi.validation_check` | 15 | Check, tolerance, cells, cells outside, status, seen before, reason |
| `pbi.validation_hpi_volume` | 1,680 | Our count and UK HPI volume by region and month |
| `pbi.data_as_of` | 15 | Each source's release date, download date and last date covered |

## 9. How to repeat

```
python src/validate.py --causes
python -m pytest tests/test_validation.py
```

- The script takes about a minute and needs the warehouse. `--causes` prints the evidence tables behind sections 2 to 5. Causes are worked out after pass or fail and cannot change it.
- The script also saves the results to the warehouse, for the validation page. A rebuild loads them again.
- Files used only for validation are listed in [validation_sources.csv](validation_sources.csv). They are not loaded into the warehouse.
- Sources: ONS House Price Statistics for Small Areas, datasets 6, 7, 9 and 11, and HM Land Registry repossession volumes, both under the Open Government Licence v3.0.
