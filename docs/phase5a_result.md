# Phase 5a result: screener views and calculations

**Your Pounds, Measured in Naira: Where in England & Wales Does Diaspora Buy-to-Let Still Work? (2015–Jun 2026)**

25 December 2026, final wording for Phase 5a. **Status: Phase 5a complete.** The views, calculations and tests are ready. No report pages have been built. Figures cover England & Wales. **Not investment, tax or mortgage advice.**

## 1. Headline

> **On realistic costs, no area clears a 6% net yield on a median-priced home.** 318 local authorities, 2015 to Jun 2026. The closest is Mansfield terraced at 5.88%. Buying below the median brings back 2 to 34 areas. Use the Screener sliders to see which assumption changes the answer.

The count also needs real price growth. Terraced homes in County Durham, Middlesbrough and Newcastle upon Tyne, and flats in Sunderland, reach 6%, but real prices there fell since 2015, so they do not pass. "Closest" is among areas with real price growth. The range of 2 to 34 is explained under [lower-quartile price](#buying-below-the-median-lower-quartile-price).

# 0

**Local authorities that pass every screen: 0 of 318 England & Wales local authorities.** Nearest misses, by gap to the 6% net yield:

| Rank | Local authority (terraced homes) | Net yield | **Gap to pass** |
|---:|---|---:|---:|
| 1 | Mansfield | 5.88% | **0.12pp** |
| 2 | Burnley | 5.86% | **0.14pp** |
| 3 | Stoke-on-Trent | 5.69% | **0.31pp** |
| 4 | Preston | 5.49% | **0.51pp** |
| 5 | North East Lincolnshire | 5.46% | **0.54pp** |

All five pass every other screen. The full list of 16 is below.

**Read this as a stress test, not a verdict on buy-to-let.** It uses cautious rents, area medians and averages, and a full set of screens at once. Two authorities have no ONS rent (City of London and Isles of Scilly), and home types with under 100 sales cannot be tested.

### What has to give

Each setting is changed on its own, with the rest at the defaults:

| Setting | Default | First authority passes at | Which | Five authorities pass at |
|---|---:|---:|---|---:|
| Voids and management | 20% | **18.41%** or less | Mansfield, terraced | 12.01% |
| Net yield threshold | 6% | **5.88%** or less | Mansfield, terraced | 5.45% |
| New-let rent uplift | 0% | **1.98%** or more | Mansfield, terraced | 9.98% |
| Mortgage rate | 5.5% | **No rate is enough** | | |
| Budget | £180,000 | **No budget is enough** | | |

**Two settings together:** voids and management at 19% **and** a new-let rent uplift of 1% gives **1** (Mansfield). Neither change is enough alone.

- **Mortgage rate and budget are not what stops an area passing.** The net yield is worked out before mortgage interest, so a lower rate cannot raise it. At any price, the only four areas with a 6% net yield have falling real prices.
- **The service charge matters little here.** It would have to fall from £1,500 to £182 before a flat market passed (Sandwell).

### How the defaults were set

The defaults were not set in advance. A first run (commit 3628cac: 0% voids, no service charge, real-growth check left out) gave 119 areas. On review, we replaced the gross yield with a net yield and made real growth a required check. Those changes, with realistic costs (3aee0ec), gave 0. The defaults have not changed since. Both runs are in the repo, and the sensitivity table shows what would change the result.

### The screens

An authority counts only if **one single home type** passes **all** of these:

| Screen | Default |
|---|---|
| Price and rent available | 100 or more sales in the 12 months to June 2026, and an ONS rent |
| Price | Median £180,000 or less, before stamp duty |
| Net yield | 6% or more, after 20% for voids and management, and £1,500 a year service charge for flats |
| Interest cover | Net rent at least 1.25 times the interest, on a 75% loan at 5.5%, with no new-let rent uplift |
| Real growth | Median price rose faster than CPIH from 2015 to the 12 months to June 2026 |

### Why the answer is 0

| Home type | Price and rent | Within budget | Net yield 6%+ | Cover met | Real growth above 0 | **Pass all** |
|---|---:|---:|---:|---:|---:|---:|
| Terraced | 316 | 90 | 3 | 29 | 186 | **0** |
| Flat or maisonette | 237 | 121 | 1 | 5 | 32 | **0** |
| Semi-detached | 308 | 21 | 0 | 2 | 218 | **0** |
| Detached | 291 | 0 | 0 | 0 | 202 | **0** |

- **Net yield is the hard screen.** After 20% off, a house needs a gross yield of 7.5% to reach 6% net. A flat needs more, because of the service charge.
- **The few that reach 6% net have lost value in real terms.** Only four do, at any price:

| Local authority | Home type | Median price | Net yield | Real growth since 2015 | Fails on |
|---|---|---:|---:|---:|---|
| Middlesbrough | Terraced | £95,000 | 7.07% | -1.7% | Growth |
| Newcastle upon Tyne | Terraced | £188,000 | 6.37% | -7.7% | Price and growth |
| Sunderland | Flat | £66,500 | 6.35% | -32.2% | Growth |
| County Durham | Terraced | £100,000 | 6.28% | -3.6% | Growth |

### All 16 areas that pass everything except the yield

**16 authorities, all through terraced homes.**

| Local authority | Sales | Median price | Net yield | Cover | Real growth | Non-resident stamp duty | Total cash needed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mansfield | 263 | £125,500 | 5.88% | 1.43 | +16.3% | £8,795 | £40,170 |
| Burnley | 681 | £100,000 | 5.86% | 1.42 | +29.8% | £7,000 | £32,000 |
| Stoke-on-Trent | 897 | £118,500 | 5.69% | 1.38 | +17.5% | £8,295 | £37,920 |
| Preston | 556 | £135,000 | 5.49% | 1.33 | +5.9% | £9,650 | £43,400 |
| North East Lincolnshire | 733 | £107,000 | 5.46% | 1.32 | +1.8% | £7,490 | £34,240 |
| Lincoln | 461 | £165,000 | 5.40% | 1.31 | +2.4% | £12,350 | £53,600 |
| Newcastle-under-Lyme | 364 | £145,000 | 5.33% | 1.29 | +8.9% | £10,550 | £46,800 |
| Blackburn with Darwen | 789 | £128,000 | 5.29% | 1.28 | +21.8% | £9,020 | £41,020 |
| Darlington | 436 | £120,000 | 5.28% | 1.28 | +8.4% | £8,400 | £38,400 |
| Bolsover | 299 | £122,000 | 5.28% | 1.28 | +22.6% | £8,540 | £39,040 |
| Hyndburn | 615 | £115,000 | 5.27% | 1.28 | +18.9% | £8,050 | £36,800 |
| Nottingham | 954 | £179,000 | 5.26% | 1.27 | +37.4% | £13,610 | £58,360 |
| St. Helens | 737 | £140,000 | 5.21% | 1.26 | +21.3% | £10,100 | £45,100 |
| Doncaster | 817 | £125,000 | 5.20% | 1.26 | +7.5% | £8,750 | £40,000 |
| Knowsley | 465 | £150,000 | 5.16% | 1.25 | +29.8% | £11,000 | £48,500 |
| Merthyr Tydfil (Wales) | 337 | £128,000 | 5.16% | 1.25 | +26.9% | £6,400 | £38,400 |

**Total cash needed** is the 25% deposit plus non-resident stamp duty. Legal fees, survey and repairs are extra. `screener_default` holds these figures for every authority and home type with enough sales.

**This is not a list of places to buy.** Growth is not adjusted for a change in the mix of homes sold.

### Flats: two warnings

- **Prices fell in real terms in most affordable flat markets.** Of the 121 within budget, 98 fell and 2 have too few sales in 2015 to tell. The typical change is -10.4%.
- **The service charge is one national assumption, £1,500 a year.** It is not local, and real charges vary widely. Check the actual charge, ground rent and lease length for any flat.

## 2. How much the settings matter

Local authorities where at least one home type passes, one change at a time:

| Change | **Pass all** | If the budget must also cover non-resident stamp duty | Without the real growth screen |
|---|---:|---:|---:|
| **Defaults** | **0** | 0 | 3 |
| Voids and management 15% | 3 | 3 | 8 |
| Voids and management 10% | 6 | 6 | 16 |
| Voids and management 0% | 36 | 34 | 73 |
| Voids and management 0%, no service charge | 46 | 43 | 119 |
| Service charge £0 | 1 | 1 | 17 |
| Service charge £1,857 (the mean) | 0 | 0 | 2 |
| Net yield 5.5% | 3 | 3 | 11 |
| Net yield 5% | 16 | 15 | 28 |
| Net yield 4.5% | 16 | 15 | 28 |
| New-let rent uplift 10% | 5 | 5 | 13 |
| Voids and management 19%, new-let rent uplift 1% | 1 | 1 | 5 |
| Budget £250,000 | 0 | 0 | 4 |
| Mortgage rate 4.5% | 0 | 0 | 3 |
| Mortgage rate 6.5% | 0 | 0 | 3 |
| Mortgage rate 7% | 0 | 0 | 1 |
| Net yield 5%, mortgage rate 5% | 20 | 18 | 34 |

- **Budget including stamp duty: 0 at the defaults,** so it does not change the headline.
- **The result turns on net yield, voids and rent, not on budget or mortgage rate.** At 15% voids or a 5.5% net yield, the same three areas pass: Mansfield, Burnley and Stoke-on-Trent.
- **Interest cover does not change the result at 5.5%.** It needs a net yield of 5.16%, below the 6% already asked for. It starts to matter above a rate of about **6.4%**, or when the yield threshold is set below 5.16%.
- **The rent used is cautious.** It is the ONS average for all current tenancies, usually below rent on a new let. This pushes the count down.

### New-let rent uplift: what if a new let earns more than the ONS average?

| New-let rent uplift | 0% | 1% | 2% | 3% | 4% | 5% | 6% | 7% | 8% | 9% | 10% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Authorities passing** | 0 | 0 | 1 | 2 | 2 | 2 | 3 | 3 | 3 | 3 | 5 |

- **0 becomes 1 at an uplift of 1.98%, and 5 at 9.98%.**
- **Why an uplift may be fair:** ONS says its index covers [new, renewal and existing tenancies](https://www.ons.gov.uk/peoplepopulationandcommunity/housing/methodologies/priceindexofprivaterentsqmi) (revised 20 May 2026), and treats a rent as unchanged for up to 14 months if there is no update. In England & Wales the data are [mostly existing rents](https://blog.ons.gov.uk/2025/04/01/how-we-measure-rental-price-inflation/) (1 April 2025). So it follows rents on new lets with a delay.
- **An earlier ONS comparison says the same** of the previous rent index: "it takes time for changes in the new lets rental market to influence the overall stock". See [Private rental growth measures, a UK comparison: January to December 2022](https://www.ons.gov.uk/economy/inflationandpriceindices/articles/comparingmeasuresofprivaterentalgrowthintheuk/januarytodecember2022) (25 January 2023).
- **Why the default stays at 0:** ONS cannot separate new lets in its data, so it publishes no uplift to use. **0-10% is our test range, not an ONS estimate.** If new-let rents fall, the gap could go the other way.

### Buying below the median: lower-quartile price

A quarter of homes sold for less than the lower-quartile price. It replaces the median at both ends of the growth window.

| Case | Authorities passing | Without the growth screen |
|---|---:|---:|
| Median price (default) | **0** | 3 |
| Lower-quartile price, rent cut by the same share | **2** | 3 |
| Lower-quartile price, average rent kept | **34** | 58 |

- **Use 2 to 34 as a range, not 34 alone.** A cheaper home usually earns less than the average rent. No lower-quartile rent is published for each area and home type, so the true rent is unknown.
- **The two in the cautious case** are terraced homes in Newcastle upon Tyne (£140,000, 6.37% net) and County Durham (£75,000, 6.28% net). Both pass because their cheaper homes grew faster than inflation, by 1.9% and 5.3%, while their medians did not.
- **Not included:** cheaper homes may need more repairs.

`python src/lower_quartile.py` prints every area.

## 3. How each figure is calculated

### Checks asked for in review

| Check | Finding |
|---|---|
| Price measure | **Confirmed: median of Price Paid category A sales.** No UK HPI average is used in any screen |
| Service charge | **Confirmed: flats only.** It is £0 for detached, semi-detached and terraced homes |
| England stamp duty | **Confirmed:** standard rates, plus 5% for an additional home, plus 2% for a non-resident |
| Wales LTT | **Confirmed:** higher residential rates, no non-resident surcharge |
| Interest cover rate | **Tested at the chosen mortgage rate, 5.5%. It is not a stressed rate.** A reader who wants a stress test can raise the rate. Mansfield keeps 1.25 cover up to 6.27% |

### Rules


| Calculation | Rule |
|---|---|
| **Net rent** | 12 months of ONS average rent x (1 + uplift) x (1 - voids and management) - service charge (flats only) |
| **Net yield** | Net rent / median sold price, same area, months and home type. **Not after all costs:** ground rent, repairs, insurance, mortgage interest and tax are not taken off |
| **Minimum sample** | Under 100 sales in the period: hidden. 100-199: shown with a warning. Both limits are settings |
| **Interest cover** | Passes if **net rent** >= 1.25 x LTV x price x rate, interest-only. The rate is the one the reader chooses, not a stressed rate |
| **Real growth** | Price growth divided by CPIH growth, from 2015 to the 12 months to June 2026. Average CPIH rose 40.1%. No result, so no pass, if 2015 had under 100 sales |
| **Naira multiple** | £ price multiple x exchange-rate multiple. **Price only: rent is not included,** nor are tax, fees or a mortgage |

Definitions and warnings are in the [metric dictionary](metric_dictionary.md).

**Methods note on "all types".** A row with all home types mixed is kept for context and never counted in the headline. It compares one mix of homes sold with a different mix of homes rented, and has no service charge taken off. At the defaults, no authority passes on it.

### Service charge assumption

| Item | Detail |
|---|---|
| **Default** | **£1,500 a year, flats only, same in every area.** A reader can change it from £0 to £6,000 |
| Source | [English Housing Survey 2023 to 2024: leasehold experience fact sheet](https://www.gov.uk/government/statistics/english-housing-survey-2023-to-2024-leasehold-experience-fact-sheet/english-housing-survey-2023-to-2024-leasehold-experience-fact-sheet), published 17 July 2025, updated 7 July 2026, read 25 December 2026 |
| Figure used | Median for flats, among leaseholders who pay a charge. The mean is £1,857 |
| London and the rest of England | Medians £1,865 and £1,300 |
| **Limits** | England only, so it is an assumption for Wales. Reported by people living in the homes they own, not by landlords. No local figures |

No reliable figure for landlords, for Wales or for each authority was found. The headline is also 0 at the mean.

## 4. Naira view (not used in the headline)

**Page label: "Exchange-rate effect, not a real return".**

**A 2015 purchase in a typical area is worth 8.7×, of which 5.96× is the exchange rate alone.** The rest is a 1.46 times rise in the price in pounds.

- **Price only:** no rent, tax, fees or mortgage.
- **Not adjusted for inflation in Nigeria.** Prices there rose too, so this is not a real gain. Nigeria's statistics office rebased its CPI to 2024 and says the new series is [not directly comparable](https://microdata.nigerianstat.gov.ng/index.php/catalog/154/download/1156/Highlights%20of%20CPI%20Rebasing%20Result.pdf) with the old one. We found no official linked series for 2015 to 2026, so no adjustment is offered.
- **Exchange-rate date:** CBN official rate, monthly median for **June 2026**, ₦1,821.995 to £1. The budget of £180,000 is **₦327,959,100**.

### Naira example: Lincoln, the middle area

| | 2015 purchase | June 2026 | Multiple | Log |
|---|---:|---:|---:|---:|
| Median price | £130,000 | £190,000 | 1.462 | 0.379 |
| Naira per £ | 305.6475 | 1,821.995 | 5.961 | 1.785 |
| **Value in naira** | ₦39.7 million | ₦346.2 million | **8.712** | **2.165** |

- **Property explains 17.5% of the gain and the exchange rate 82.5%.** The logs add up exactly (0.379 + 1.785 = 2.165, rounded), so nothing is counted twice.
- **Range across 317 areas:** 5.7 times (Kensington and Chelsea) to 11.0 times (Manchester). In four areas the price fell in pounds, so the whole naira gain came from the exchange rate. Their share is left blank.
- **The purchase month matters.** The default is June 2015, the middle of the year. The exchange-rate multiple is 7.18 for January 2015 and 5.94 for August 2015.
- The June 2026 value uses the median for the 12 months to June 2026, because single months have too few sales in most areas.

## 5. Stamp duty

**Assumption:** the buyer already owns another home, in the UK or abroad. Checked on 25 December 2026.

| Part of the price | England (SDLT), UK resident | England, non-resident |
|---|---:|---:|
| Up to £125,000 | 5% | 7% |
| £125,000 to £250,000 | 7% | 9% |
| £250,000 to £925,000 | 10% | 12% |
| £925,000 to £1.5 million | 15% | 17% |
| Above £1.5 million | 17% | 19% |

| Part of the price | Wales (LTT), any buyer |
|---|---:|
| Up to £180,000 | 5% |
| £180,000 to £250,000 | 8.5% |
| £250,000 to £400,000 | 10% |
| £400,000 to £750,000 | 12.5% |
| £750,000 to £1.5 million | 15% |
| Above £1.5 million | 17% |

**For a £180,000 home:** England **£13,700** for a non-resident and £10,100 for a UK resident; Wales **£9,000** for either.

| Rule | Source | Date on the source |
|---|---|---|
| England, higher rates | [GOV.UK, higher rates of SDLT](https://www.gov.uk/guidance/stamp-duty-land-tax-buying-an-additional-residential-property) | In force from 1 April 2025; page updated 1 April 2025 |
| England, 2% non-resident surcharge; none in Wales | [GOV.UK, SDLT for non-UK residents](https://www.gov.uk/guidance/rates-of-stamp-duty-land-tax-for-non-uk-residents) | In force from 1 April 2021; page updated 1 April 2025 |
| Wales, higher rates | [legislation.gov.uk, WSI 2018/128, Schedule, Table 2](https://www.legislation.gov.uk/wsi/2018/128/schedule) | In force from 11 December 2024; no outstanding changes listed |
| No higher rates below £40,000, Wales | [legislation.gov.uk, 2017 Act, Schedule 5](https://www.legislation.gov.uk/anaw/2017/1/schedule/5) | Current version |
| Wales, higher rates up to £750,000 | [gov.wales, LTT rates and bands](https://www.gov.wales/land-transaction-tax-rates-and-bands), **confirmed by the project owner's manual check, 25 December 2026** | Effective on or after 11 December 2024 |

gov.wales refuses automated requests, so that page was checked by hand. It matches the law on legislation.gov.uk.

## 6. The cut-off

- **One date, 30 June 2026, controls every dashboard view.** A test reads every date column in every view, and another moves the date and checks that the views follow.
- **Yearly rows stop at 2025.** The last row is "12 months to Jun 2026".
- **January to June 2026 and all of 2025 are labelled "Provisional",** and 2025 stays so until a later release settles it.
- **Later dates remain in four views only:** `trust_month`, two UK HPI validation views, and `lagos_card`.

## 7. What changed in the warehouse

| Change | Detail |
|---|---|
| New for the screener | `la_yield` (19,080 rows: 318 areas x 12 periods x 5 home types), `screener_default`, `headline_default`, `near_miss_default`, `break_even_default`, `dim_period`, `parameter`, `stamp_duty_band` |
| New for the Naira page | `naira_lens`, `naira_headline`, `lagos_card` |
| New for the trust page | `trust_month`, with the labels that move with each release |
| Validation page only | `pbi.hpi` is now `pbi.validation_hpi_price` |
| Removed from Power BI | `npc_lagos` and `lagos_yield`. Both are kept in the warehouse, outside the `pbi` views |

- **Settings, cut-off and tax bands** are in one file, [dashboard_settings.json](dashboard_settings.json).
- **Lagos card:** ₦94.3 million (lowest area), ₦321.4 million (middle) and ₦1,658.2 million (highest). Average asking prices, all homes and sizes.

## 8. How far to trust these figures

- **Rent is the weakest input.** ONS estimates local rents with a model and labels them "in development". The average covers all tenancies, not what a new tenant would pay.
- **20% for voids and management is an assumption,** not a measured figure.
- **Price and rent are for different homes:** those sold and those rented. An average rent is set against a median price.
- **The latest 12 months are provisional.** Few new builds from 2026 are registered, which can lower the median price and so raise the yield.
- **Averages hide streets.** An authority that fails has homes that would pass, and the reverse.

## 9. Tests

`python -m pytest tests/test_calculations.py`

**Keep the PC awake during long test runs.** `tests/test_warehouse.py` takes about 7 to 13 minutes. In one run the PC went into standby, SQL Server ran out of memory and one test failed. It passed when run again, and no data was lost.

- **Hand-worked examples:** net yield for a house and a flat, interest cover (including exactly enough rent, and one penny short), stamp duty in England and Wales, and the naira split.
- **Worked out again from the source files:** every yearly rent, and every 12-month median, count and mean.
- **Screens and headline:** worked out again in Python at three groups of settings. One home type must pass everything, and "all types" is never counted.
- **Break-even values:** each one passes, and a step of 0.01 beyond it does not. Mortgage rates down to 0.01% and a budget of £100 million still give 0.
- **Lower quartile:** the same code run with the median gives the screener's own prices and result.
- **This report:** the headline, near misses, break-even table, uplift table and settings table are compared with the database.

## 10. Next

Phase 5b, the report pages, starts only when the project owner approves it.
