# Metric dictionary

**Your Pounds, Measured in Naira: Where in England & Wales Does Diaspora Buy-to-Let Still Work? (2015–Jun 2026)**

Version 2, 25 December 2026, after the pivot. Scope and labelling rules are in [requirements.md](requirements.md). Default settings and tax rates are in [dashboard_settings.json](dashboard_settings.json).

## Summary

| ID | Metric | Answers | Used on |
|---|---|---|---|
| **S1** | Median sold price | Q1 | Screener |
| **S2** | Yearly rent | Q1 | Screener |
| **S3** | Net yield, and gross yield | Q1, Q3 | Screener |
| **S4** | Interest cover | Q2 | Screener |
| **S5** | Passes every screen | Q1 | Screener, headline |
| **S6** | Real price growth | Q1, Q3 | Screener, growth page |
| **S7** | Stamp duty and cash needed | Q1 | Screener |
| **N1** | Naira multiple, with property and exchange-rate parts | Q4 | Naira page |
| **N2** | Budget in naira | Q4 | Headline |
| **N3** | Lagos asking prices | Context | One card, Naira page |
| **T1** | Sample and data labels | Q5 | Every page, trust page |
| P1-P6, C1 | Price Paid history and registration shortfall | Q5 | Trust page and trends |
| A1, A2 | Price-to-earnings ratio | | Tooltip only |
| H1, H2 | UK HPI | Q5 | Validation page only |
| L1, L2, Y2, F1, F2, C2 | Lagos detail | | Not in the dashboard; kept in the warehouse |

**Period:** calendar years 2015 to 2025, and "12 months to Jun 2026" (July 2025 to June 2026). Every S figure is for one local authority, one period and one home type.

## Screener

### S1. Median sold price
- **Formula:** median(price) of category A sales in the period. See P1 for the source rules.
- **Sample:** hidden below 100 sales, flagged at 100-199.
- **Caveat:** the median of what sold. It can move because the mix of homes changed.

### S2. Yearly rent
- **Formula:** sum of the 12 monthly ONS PIPR rents for the same area, home type and months.
- **Caveats:** the average of **all current tenancies**, so it is usually below rent on a new let. ONS estimates each local figure with a model. No figures for City of London or Isles of Scilly. See R1.

### S3. Net yield, and gross yield
- **Gross yield:** S2 / S1, before costs. No slider moves it, including the new-let rent uplift. Shown for context. Not a screen.
- **Net rent:** S2 x (1 + uplift) x (1 - voids and management) - service charge.
- **Net yield:** net rent / S1. **This is the screen.** Passes at 6% or more.
- **Voids and management:** 20%, an assumption.
- **Service charge:** flats only, £1,500 a year in every area. It is the median for flats in the [English Housing Survey 2023 to 2024](https://www.gov.uk/government/statistics/english-housing-survey-2023-to-2024-leasehold-experience-fact-sheet/english-housing-survey-2023-to-2024-leasehold-experience-fact-sheet) (published 17 July 2025, updated 7 July 2026).
- **Caveats:**
  - **Not after all costs.** Ground rent, repairs, insurance, mortgage interest and tax are not taken off.
  - **The service charge is not local.** The survey covers England only, and people living in the homes they own. Real charges vary widely.
  - An **average** rent over a **median** price, from different homes: those rented and those sold.
  - **"All types" mixes two different markets,** and has no service charge taken off. Compare one home type at a time.

### S4. Interest cover
- **Formula:** net rent (S3) / yearly interest, on an interest-only loan. Yearly interest = S1 x LTV x mortgage rate.
- **Passes** when net rent is at least 1.25 x yearly interest.
- **Rate used:** the mortgage rate the reader chooses (5.5% by default), **not a stressed rate**.
- **Highest rate:** the mortgage rate at which cover is exactly 1.25.
- **How it relates to S3:** at 75% LTV and 1.25 cover, the test needs a net yield of 0.9375 x the mortgage rate. That is 5.16% at a rate of 5.5%. **So with a 6% net yield threshold, interest cover only starts to matter above a rate of 6.4%.**
- **Stress test:** not built. A lender stress test (interest cover of 125% or 145% at a higher stressed rate) would only make the test stricter.
- **Caveat:** not a lending decision. Lenders set their own rates, cover and stress tests, and terms for non-residents differ.

### S5. Passes every screen
- **Formula:** all five are true for the **same home type**: price and rent are available; S1 is within budget; S3 net yield meets the threshold; S4 passes; S6 is above 0 since 2015.
- **Headline:** the number of England & Wales local authorities where **at least one single home type** passes. "All types" is never counted.
- **Budget** is a purchase price. Stamp duty, fees and repairs are extra. The count with non-resident stamp duty inside the budget is a sensitivity figure.
- **No 2015 price, no pass:** growth cannot be worked out if 2015 had under 100 sales.

- **Near miss:** a home type that passes everything except the net yield. **Gap to pass** = threshold - net yield, in percentage points.
- **Break-even:** the value of one setting at which the first local authority passes, the others staying at the defaults. Rounded to the side that still passes.
- **Lower-quartile sensitivity:** the same screens with the 25th percentile price at both ends. Two cases: average rent kept, and rent cut by the same share as the price.

### S6. Real price growth
- **Formula:** (S1 at the end / S1 at the start) / (average CPIH at the end / average CPIH at the start) - 1
- **Default window:** 2015 to the 12 months to Jun 2026. Any two periods can be chosen: `real_price_gbp` at the end / at the start - 1.
- **CPIH:** the ONS yearly average for a calendar year; the mean of the 12 monthly figures for the latest period.
- **Per year:** over 10.5 years, from the middle of 2015 to the middle of the latest period.
- **Flats:** prices fell in real terms in 98 of the 121 flat markets within the default budget. Show this warning beside flats.
- **Caveats:** CPIH covers the whole UK. Growth is not adjusted for a change in the mix of homes sold. The latest period is provisional.

### S7. Stamp duty and cash needed
- **Assumption:** an individual who already owns another home, in the UK or abroad, buys one home at the median price.
- **England, Stamp Duty Land Tax:** 5% to £125,000, 7% to £250,000, 10% to £925,000, 15% to £1.5 million, 17% above. **A buyer who is not UK resident pays 2% more on the whole price.**
- **Wales, Land Transaction Tax:** 5% to £180,000, 8.5% to £250,000, 10% to £400,000, 12.5% to £750,000, 15% to £1.5 million, 17% above. **No non-resident surcharge.**
- **Cash needed:** deposit + stamp duty for a non-resident. Legal fees, survey and repairs are not included.
- **Caveats:** someone who owns no home anywhere pays less. Companies, trusts and leases with rent have other rules.

## Naira page

### N1. Naira multiple
- **Definition:** what a home bought in 2015 is worth in naira now, as a multiple of what it cost in naira then.
- **Formula:** (S1, 12 months to Jun 2026 / S1, 2015) x (naira per £, June 2026 / naira per £, month of purchase)
- **Split:** ln(naira multiple) = ln(£ price multiple) + ln(exchange-rate multiple). The two parts add up exactly.
- **Property share:** ln(£ price multiple) / ln(naira multiple). Blank if the price in pounds fell.
- **Page label:** "Exchange-rate effect, not a real return".
- **Wording:** "8.7×, of which 5.96× is the exchange rate alone" (typical area). Not used in the headline.
- **Purchase month:** June 2015 by default, the middle of the year whose median is used. Other months use `fx_month`.
- **Rent is not included.** This is **price only**: no rent, stamp duty, fees, mortgage or tax.
- **Caveats:**
  - **A naira multiple is not a real gain.** Most of it is the naira losing value. It is not adjusted for inflation in Nigeria: the CPI there was rebased to 2024, and no official linked series for 2015 to 2026 was found.
  - Uses the CBN official rate. The rate a buyer really paid may have been different.
  - A mortgage in pounds would change the result.

### N2. Budget in naira
- **Formula:** budget x naira per £, June 2026 (CBN monthly median)

### N3. Lagos asking prices (one card)
- **Label:** "Asking prices, 3-month snapshot, 12 areas, not comparable"
- **Formula:** for each area, the mean of NPC's monthly asking price for September, October and November 2026, all homes and sizes. The card shows the lowest, middle and highest area.
- **Caveats:** later than the cut-off, by design. Asking prices, not sale prices. NPC rebuilt September and October from archived listings.

## Trust

### T1. Sample and data labels
- **Sample:** "Shown" (200 or more sales), "Shown with care: small sample" (100-199), "Hidden: too few sales" (under 100).
- **Data:** "Settled" to 2024, "Provisional" from January 2025.
- **Trust page only:** labels counted back from the newest month held: "Left out" (newest), "Incomplete" (next two), "Provisional" (next five, and all from 2025).

## Price Paid history

Common rules for P1-P6: HM Land Registry Price Paid Data; **category A only**; property type O left out; authority found from the postcode with the ONS lookup; sales without a match are counted under "Unknown" (key -1). **2025 and 2026 are provisional. Figures based on fewer than 30 sales are hidden** (100 in the screener). "Q" numbers in this section and below refer to the earlier plan.

### P1. Median sold price
- **Definition:** the middle price of homes sold.
- **Formula:** median(price)
- **Grain:** region (also England, Wales, E&W and local authority) x property type (detached, semi-detached, terraced, flat, all) x year
- **Unit / basis:** £ / sold
- **Comparability:** not comparable. Lagos has asking prices only, and no history.
- **Caveats:** not adjusted for the mix of homes, so a change may reflect different homes selling. Hidden below 30 sales. **Not used for the snapshot.** Medians cannot be added up or averaged across areas; recalculate them.

### P2. Mean sold price
- **Definition:** total value of sales divided by number of sales.
- **Formula:** sum(price) / count(sales)
- **Grain / unit / basis:** as P1 / £ / sold
- **Comparability:** not comparable.
- **Caveats:** pulled up by a few very expensive homes, so the median is the headline. **Not the same as the UK HPI average**, which is a mix-adjusted geometric mean.

### P3. Sales volume
- **Definition:** number of registered category A home sales.
- **Formula:** count(transaction_id)
- **Grain / unit / basis:** as P1 / count / sold
- **Comparability:** not comparable. NPC publishes listing counts, not sales.
- **Region totals do not add up to England and Wales:** 2,042 sales with no known authority (key -1) count only nationally.
- **Caveats:** excludes category B (repossessions, many buy-to-lets, company purchases), so it is **not total market activity**. 2025 may still rise slightly.
- **Recent months (counts and medians):** labelled "Provisional" or "Incomplete", and October 2026 is left out. See the [review decisions](phase4_result.md#8-review-decisions). UK HPI volumes are not used, except on the validation page.

### P4. New-build premium
- **Definition:** how much more the median new build sells for than the median existing home.
- **Formula:** median(price, new build = Y) / median(price, new build = N) - 1
- **Grain:** region (also England and Wales) x property type x year. **Headline 2015-2024;** 2025 shown as provisional.
- **Unit / basis:** % / sold
- **Comparability:** not comparable.
- **Caveats:**
  - It is a raw gap, not the value of being new: size and location differ. Compare within one property type.
  - Needs 30 or more sales on each side.
  - **New builds register late.** They are 13.5% of 2019 sales, 7.3% of 2025 and 0.4% of 2026 so far. The 2025 share is low, so 2025 is shown as provisional, outside the headline, and 2026 is not shown.

### P5. Annual change in median sold price
- **Definition:** change in P1 from the year before.
- **Formula:** P1(year) / P1(year - 1) - 1
- **Grain / unit / basis:** as P1, from 2016 / % / sold
- **Comparability:** not comparable. **No Lagos growth rate is ever shown.**
- **Caveats:** same mix effect as P1. Nominal, not adjusted for inflation. The 2025 change is provisional.

### P6. Real median sold price (optional chart or note)
- **Definition:** P1 with general inflation taken out, in 2025 prices.
- **Formula:** P1(year) x CPIH(2025) / CPIH(year), using the annual average published by ONS (`pbi.cpih_month.year_average`)
- **Source:** P1; ONS CPIH index, all items, 2015 = 100 ([series L522](https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/l522/mm23)), OGL v3.0
- **Grain / unit / basis:** as P1, 2015-2025 / £ in 2025 prices / sold, inflation-adjusted
- **Comparability:** not comparable. Never shown beside Lagos figures.
- **Caveats:** for England and Wales prices only; **never used to adjust naira amounts.** Always labelled **"real, 2025 prices"**. CPIH is a UK-wide measure, so it does not reflect regional inflation. It rose from 100.0 in 2015 to 138.0 in 2025, so a home whose price rose 38% did not rise in real terms.

## Rents

### R1. PIPR average rent
- **Definition:** average private rent across all current tenancies, new and existing.
- **Formula:** taken as published. Snapshot value = simple average of the monthly values for the snapshot months.
- **Source:** ONS Price Index of Private Rents
- **Grain:** region x property type x month. Also available by local authority, and by bedrooms (bedrooms are not used on the E&W side).
- **Unit / basis:** £ a month / official rent
- **Comparability:** **caution** beside L2. Rents being paid against rents being asked.
- **Caveats:**
  - **All current tenancies, not new-let rents.** It may sit below what a new landlord could charge.
  - **Monthly, while Lagos rents are yearly.** Multiply by 12 before comparing.
  - No combined E&W figure. No figures for City of London or Isles of Scilly.
  - Labelled "official statistics in development" and can be revised.

## Tooltip only: affordability

### A1. Price-to-earnings ratio (own)
- **Definition:** how many years of local full-time pay the median home costs.
- **Formula:** median category A price, year ending September / median gross annual residence-based earnings
- **Source:** Price Paid for price; ONS Table 5b (local authority) and Table 1b (region) for earnings, from the Annual Survey of Hours and Earnings
- **Grain:** local authority and region x year ending September, **2016-2025**. Each regional ratio uses the regional median price and regional earnings, not an average of local ratios.
- **Unit / basis:** ratio / sold price over earnings
- **Comparability:** not comparable. There is no matching Lagos earnings source in scope.
- **Caveats:**
  - Uses years ending September to match ONS, so it will not match calendar-year P1.
  - **2015 is left out:** it needs October-December 2014 sales, which were not downloaded.
  - Earnings are for one full-time person living in the area, before tax. One or two authorities a year have no earnings figure, and some use annualised weekly pay.
  - 2025 is provisional for both prices and earnings.
  - "Most and least affordable" describes local earners. It says nothing about returns to an investor.

### A2. Ratio check against ONS
- **Definition:** gap between our ratio and the published ONS ratio.
- **Formula:** A1 / published ONS ratio - 1 (Table 5c for local authorities, Table 1c for regions)
- **Grain / unit / basis:** as A1 / % / quality check, not a dashboard headline
- **Comparability:** not comparable (internal check).
- **Tested result (local authorities; regions not tested yet):**

| Year ending September | Typical gap in ratio | 95% of authorities within | Largest gap |
|---|---:|---:|---:|
| 2016-2023 | 0.03-0.04% | 0.5% | 1.2% |
| 2024 | 0.04% | 1.0% | 3.8% |
| 2025 | 1.11% | 3.7% | 6.9% |

- **What this shows:** category A medians reproduce ONS house prices almost exactly (typical price gap 0.0% for 2016-2024). Adding category B would create a gap of 1.6-2.8%. This supports the category A rule.
- **Caveats:** the 2025 gap is expected, since sales have been registered since ONS published in March 2026. *Proposed pass mark:* 95% of authorities within 1.5% for 2016-2024; 2025 reported but not failed.

## Validation page only: UK HPI

### H1. UK HPI average price
- **Definition:** official average sold price, adjusted for the mix of homes.
- **Formula:** taken as published. Snapshot value = simple average of the monthly values for the snapshot months.
- **Source:** UK House Price Index full file (HM Land Registry and ONS)
- **Grain:** region (9 English regions and Wales), England, and E&W total x property type (detached, semi-detached, terraced, flat, all) x month
- **Unit / basis:** £ / sold, index
- **Comparability:** **caution** beside L1. Sold against asking; modelled average against a median.
- **Caveats:**
  - It is a **geometric mean**, usually closer to a median than to a simple average.
  - **Provisional and usually revised down.** The first estimate uses about 40% of eventual sales.
  - Not seasonally adjusted, to match the other sources.
  - Local authority figures are context only and are never used in the snapshot yield.
  - Join regions by code: names differ slightly between sources ("West Midlands Region" and "West Midlands").

### H2. UK HPI revision since freeze
- **Definition:** how far a price has moved since it was frozen.
- **Formula:** H1(re-pull) / H1(frozen) - 1
- **Grain / unit / basis:** as H1 / % / quality check
- **Comparability:** not comparable (internal check).
- **Caveats:** past revisions, all property types, publications from February 2020 to October 2026:

| Estimate against the first | England, typical | England, range | Wales, typical | Wales, range |
|---|---:|---:|---:|---:|
| 3rd | -0.2% | -5.9% to +0.9% | -0.1% | -6.1% to +3.8% |
| 6th | -0.9% | -6.7% to +0.7% | -0.3% | -6.5% to +3.7% |
| 13th | -1.6% | -7.8% to +0.3% | -1.2% | -7.7% to +3.3% |

Regions and single property types are likely to move more than these national figures. A lower price raises the gross yield, so snapshot yields may be slightly understated.

## Not in the dashboard: Lagos detail

These figures stay in the warehouse and in [lagos_yield_coverage.md](lagos_yield_coverage.md).

Common rules for L1 and L2: method version 2 only (September 2026 onwards); flats and houses with 1-5 bedrooms; figures are grouped medians. Listings priced in US dollars are converted by NPC at **its own rate, not the CBN rate**.

- **These are NPC's published averages (medians), not raw listings,** so this project does no listing-level de-duplication. NPC counts a repeat once when advertiser, locality, bedrooms and price match. The same home listed by two agents may still count twice.
- **Minimum:** 20 or more listings in every snapshot month, with NPC's count recorded (C2). 20-99 is marked "small sample".
- **Credit:** Nigeria Property Centre, CC BY 4.0. Listings are never collected or republished.

### L1. Lagos asking price
- **Definition:** the typical price asked for homes for sale.
- **Formula:** taken as published. Snapshot value = simple average of the monthly medians.
- **Source:** NPC House Price Index
- **Grain:** Lagos state or NPC area x flat, house or both x bedrooms (1-5 or all) x month
- **Unit / basis:** ₦ / asking
- **Comparability:** **caution** beside H1.
- **Caveats:**
  - Asking prices are not sale prices, and the usual gap in Lagos is not known from these sources.
  - The average of three medians is not the median of the whole period.
  - NPC rebuilt September and October from archived listings. Every row carries `rebuilt_from_archive`, which must appear in tooltips.
  - **Leave out "3-month figures"**, because they pool other months and break the same-months rule.

### L2. Lagos asking rent
- **Definition:** the typical yearly rent asked for homes to let.
- **Formula, source, grain:** as L1, from the NPC Rent Index
- **Unit / basis:** ₦ **a year** / asking
- **Comparability:** **caution** beside R1.
- **Caveats:** as L1. Includes furnished and serviced lets. Short-lets are excluded. **Already yearly: do not multiply by 12.**

### Y2. Indicative gross yield, Lagos
- **Definition:** a year's asking rent as a share of the asking price for the same kind of home.
- **Formula:** average(L2 over snapshot months) / average(L1 over the same months)
- **Source:** NPC Rent Index and House Price Index
- **Grain:** Lagos state or NPC area x flat **or** house (never both together) x bedrooms x snapshot
- **Unit / basis:** % / asking over asking
- **Comparability:** **caution** beside Y1.
- **Caveats:**
  - Gross, as Y1. Both sides are asking figures, so any discount agreed on price or rent is missed.
  - Needs 100 or more listings on both sides in every snapshot month. This is stricter than the 20 for prices and rents, because NPC itself withholds yields below 100.
  - **12 areas qualify.** The list, the 29 excluded areas and the reasons are in [lagos_yield_coverage.md](lagos_yield_coverage.md). Nothing is imputed.
  - **Sensitivity:** using November alone, without the two rebuilt months, moves the typical yield by 0.10 percentage points (largest 0.85).
  - The exchange rate cancels out, so the yield is the same in any currency.
  - NPC publishes its own monthly yields. Use them as a check; ours will differ slightly because of averaging.

**Showing Y1 and Y2 together:** match E&W flats with Lagos flats, and E&W houses with Lagos houses, and label the match "approximate". Do not convert E&W property types into bedroom counts.

## Currency conversion of Lagos figures

### F1. Naira to pounds
- **Definition:** a naira amount expressed in pounds.
- **Formula:** ₦ amount for the month / median of the CBN daily central rate for GBP in that month
- **Source:** Central Bank of Nigeria daily rates
- **Grain / unit / basis:** month / £ / official exchange rate
- **Comparability:** **caution.** Useful for scale, not for what a buyer would really pay.
- **Caveats:**
  - Convert each month first, then average.
  - **Sensitive to the rate used.** If the naira were 10% weaker, pound values would be about 9% lower; if 10% stronger, about 11% higher.
  - Official CBN rate for the same months as the snapshot. **Parallel-market rates are not used** (no licensed source), so a buyer's real cost may differ.
  - Clean duplicate dates before taking the median.
  - Credit CBN. Show monthly medians only; do not republish the daily series.
  - A move in the pound value may be the exchange rate, not the property market. Show naira beside it.

### F2. Naira to US dollars
- **Formula:** ₦ amount for the month / median of the CBN daily central rate for USD in that month
- **Definition, source, grain, comparability and caveats:** as F1, in US$.
- **Extra caveat:** NPC has already converted dollar listings to naira at its own rate, so converting back will not return the original dollar price.

## Data completeness

### C1. Registration shortfall
- **Definition:** how many sales are registered so far, against the same month a year earlier.
- **Formula:** count(month, 2026) - count(same month, 2025); share = count(2026) / count(2025)
- **Source:** Price Paid category A, excluding type O. Cutoff 30 October 2026.
- **Grain / unit / basis:** E&W x month / count and % / quality check
- **Comparability:** not comparable (internal check).
- **Current values:** September 2026: 40,059 against 69,569 (58%). October: 19,260 against 80,771 (24%). November: 0 against 70,312.
- **Caveats:** a guide to missing registrations, not proof of a fall in sales. October 2026 is left out of the dashboard, so there it is shown to September.

### C2. NPC listing count
- **Definition:** number of listings behind a Lagos figure.
- **Formula:** taken as published by NPC for each cell and month
- **Source:** NPC monthly index
- **Grain / unit / basis:** as L1 / count / quality check
- **Comparability:** not comparable. Listings are homes advertised, not homes sold.
- **Caveats:** used to apply the minimums of 20 (price and rent) and 100 (yield), and shown beside every Lagos figure.
