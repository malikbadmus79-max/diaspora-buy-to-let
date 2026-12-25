# Phase 5a result: screener views and calculations

**Your Pounds, Measured in Naira: Which UK Local Authorities Still Work for a Diaspora Buy-to-Let Investor? (2015–Jun 2026)**

25 December 2026. **Status: for review.** The views, calculations and tests are ready. No report pages have been built. Figures cover England & Wales. **Not investment, tax or mortgage advice.**

## 1. Headlines at the default settings

Budget £180,000, gross yield 6% or more, mortgage rate 5.5%, 75% loan, 1.25 interest cover, no rent uplift, nothing taken off for voids and management. Period: 12 months to June 2026.

| Question | Answer |
|---|---|
| **Q1** How many local authorities pass every screen? | **119 of 318**, counting an authority if at least one home type passes |
| The same, with all home types mixed together | **0 of 318** |
| **Q2** Does the rent cover the mortgage? | In 36 of 316 for all types; 219 of 237 for flats; 152 of 316 for terraced homes |
| **Q3** Which pass and also grew faster than inflation since 2015? | **46 of 318**: mostly terraced homes in the North West and Midlands |
| **Q4** What did a 2015 purchase become in naira? | About **8.7 times** its naira cost in a typical area. The exchange rate alone gives 5.96 times |
| £180,000 in naira, June 2026 | **₦327,959,100** (₦1,821.995 to £1) |

**Home type decides the answer:**

| Home type | Areas with price and rent | Within budget | Yield 6%+ | Cover met | **Pass all** | Of which small sample | Pass and real growth above 0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Flat or maisonette | 237 | 121 | 134 | 219 | **94** | 32 | 16 |
| Terraced | 316 | 90 | 52 | 152 | **43** | 1 | 31 |
| Semi-detached | 308 | 21 | 3 | 31 | **1** | 0 | 0 |
| Detached | 291 | 0 | 0 | 2 | **0** | 0 | 0 |
| All types | 316 | 24 | 5 | 36 | **0** | 0 | 0 |

- **Why "all types" gives 0:** cheap areas have yields just under 6% (Blackpool is highest, 5.89%), and the five areas above 6% cost more than £180,000 (Nottingham, Bristol, Portsmouth, Manchester, Newcastle upon Tyne). The mix also differs: homes sold include many family houses, while homes for rent include more flats.
- **Flats pass on yield but have lost value.** Among the 94 passing flat markets, the typical real price change since 2015 is **-10.3%**. Among the 43 passing terraced markets it is **+9.0%**.
- **The flat yields are flattering.** They are before service charge and ground rent, which most flats have and most houses do not.

### Areas that pass and grew most in real terms

| Local authority | Home type | Sales | Median price | Gross yield | Cover | Real growth since 2015 | Cash needed, non-resident |
|---|---|---:|---:|---:|---:|---:|---:|
| Nottingham | Terraced | 954 | £179,000 | 6.57% | 1.59 | +37.4% | £58,360 |
| Bolton | Terraced | 1,126 | £162,000 | 6.09% | 1.48 | +36.0% | £52,580 |
| Rossendale | Terraced | 526 | £155,000 | 6.01% | 1.46 | +31.7% | £50,200 |
| Burnley | Terraced | 681 | £100,000 | 7.32% | 1.78 | +29.8% | £32,000 |
| Knowsley | Terraced | 465 | £150,000 | 6.45% | 1.56 | +29.8% | £48,500 |
| Rhondda Cynon Taf (Wales) | Terraced | 1,641 | £135,000 | 6.42% | 1.56 | +28.5% | £40,500 |
| Rochdale | Flat | 144, small sample | £125,000 | 6.40% | 1.55 | +28.4% | £40,000 |
| Liverpool | Terraced | 1,847 | £165,000 | 6.43% | 1.56 | +28.0% | £53,600 |

This is a list of what passed the screens, not a list of places to buy. Several sit very close to the 6% line. Growth is not adjusted for a change in the mix of homes sold.

## 2. How much the settings matter

Local authorities that pass, one change at a time:

| Change | At least one home type | All types |
|---|---:|---:|
| **Defaults** | **119** | **0** |
| Mortgage rate 4.5% | 119 | 0 |
| Mortgage rate 6.5% | 110 | 0 |
| Mortgage rate 7% | 79 | 0 |
| Voids and management 10% | 119 | 0 |
| Voids and management 20% | 88 | 0 |
| Voids and management 25% | 57 | 0 |
| Rent uplift 10% | 156 | 5 |
| Rent uplift 10%, voids and management 20% | 132 | 2 |
| Budget £150,000 | 88 | 0 |
| Budget £200,000 | 133 | 1 |
| Budget £250,000 | 151 | 2 |
| Budget £180,000 including non-resident stamp duty | 102 | 0 |
| Yield threshold 5% | 165 | 10 |
| Yield threshold 7% | 51 | 0 |

**At the defaults, the interest cover screen never decides anything.** With a 75% loan and 1.25 cover, a rate of 5.5% needs a gross yield of only 5.16%, so every area that reaches 6% already passes. Cover starts to matter above a rate of **6.4%**, or once voids and management pass about 14%.

## 3. How each figure is calculated

| Calculation | Rule |
|---|---|
| **Gross yield** | 12 months of ONS average rent / median sold price, same area, months and home type. Labelled "conservative" because the rent is for all current tenancies, not new lets |
| **Minimum sample** | Under 100 sales in the period: hidden. 100-199: shown with a warning. Both limits are settings |
| **Interest cover** | Passes if rent >= 1.25 x LTV x price x rate, interest-only. **The default uses gross rent.** When voids and management are set above 0, it uses **net** rent, after them |
| **Real growth** | Price growth divided by CPIH growth, from 2015 to the 12 months to June 2026. Average CPIH rose 40.1% |
| **Naira multiple** | £ price multiple x exchange-rate multiple. **Price only: rent is not included,** nor are tax, fees or a mortgage |

Definitions and warnings are in the [metric dictionary](metric_dictionary.md).

### Naira example: Lincoln, the middle area

| | 2015 purchase | June 2026 | Multiple | Log |
|---|---:|---:|---:|---:|
| Median price | £130,000 | £190,000 | 1.462 | 0.379 |
| Naira per £ | 305.6475 | 1,821.995 | 5.961 | 1.785 |
| **Value in naira** | ₦39.7 million | ₦346.2 million | **8.712** | **2.165** |

- **Property explains 17.5% of the gain and the exchange rate 82.5%.** The logs add up exactly (0.379 + 1.785 = 2.165, rounded), so nothing is counted twice.
- **Range across 317 areas:** 5.7 times (Kensington and Chelsea) to 11.0 times (Manchester). In four areas the price fell in pounds, so the whole naira gain came from the exchange rate. Their share is left blank.
- **This is not a real gain.** Prices in Nigeria rose too, and that is not taken off.
- **The purchase month matters.** The default is June 2015, the middle of the year. The exchange-rate multiple is 7.18 for January 2015 and 5.94 for August 2015.
- The June 2026 value uses the median for the 12 months to June 2026, because single months have too few sales in most areas.

## 4. Stamp duty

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

**The Welsh Revenue Authority's own page could not be read.** gov.wales refuses automated requests, and we did not try to get round that. The Welsh rates come from the law itself. Please open the [Welsh rates page](https://www.gov.wales/land-transaction-tax-rates-and-bands) once to confirm.

## 5. The cut-off

- **One date, 30 June 2026, controls every dashboard view.** A test reads every date column in every view, and another moves the date and checks that the views follow.
- **Yearly rows stop at 2025.** The last row is "12 months to Jun 2026".
- **January to June 2026 and all of 2025 are labelled "Provisional".**
- **Later dates remain in four views only:** `trust_month`, two UK HPI validation views, and `lagos_card`.

## 6. What changed in the warehouse

| Change | Detail |
|---|---|
| New for the screener | `la_yield` (19,080 rows: 318 areas x 12 periods x 5 home types), `screener_default`, `dim_period`, `parameter`, `stamp_duty_band` |
| New for the Naira page | `naira_lens`, `naira_headline`, `lagos_card` |
| New for the trust page | `trust_month`, with the labels that move with each release |
| Validation page only | `pbi.hpi` is now `pbi.validation_hpi_price` |
| Removed from Power BI | `npc_lagos` and `lagos_yield`. Both are kept in the warehouse, outside the `pbi` views |

- **Settings, cut-off and tax bands** are in one file, [dashboard_settings.json](dashboard_settings.json).
- **Lagos card:** ₦94.3 million (lowest area), ₦321.4 million (middle) and ₦1,658.2 million (highest). Average asking prices, all homes and sizes.

## 7. How far to trust these figures

- **Rent is the weakest input.** ONS estimates local rents with a model and labels them "in development". The average covers all tenancies, not what a new tenant would pay.
- **Price and rent are for different homes:** those sold and those rented. An average rent is set against a median price.
- **The latest 12 months are provisional.** Few new builds from 2026 are registered, which can lower the median price and so raise the yield.
- **32 of the 94 passing flat markets have under 200 sales.**
- **Averages hide streets.** An authority that passes has homes that would fail, and the reverse.

## 8. Tests

`python -m pytest tests/test_calculations.py`

- **Hand-worked examples:** interest cover (including exactly enough rent, and one penny short), stamp duty in England and Wales (one is HMRC's own example), and the naira split.
- **Worked out again from the source files:** every yearly rent, and every 12-month median, count and mean.
- **Rules:** sample limits, screens at two groups of settings, the cut-off, and Lagos shown in one card only.
- **Found and fixed:** the "highest rate" column was 100 times too small. No screen used it.

## 9. Decisions for you

1. **What should the headline count?** I suggest "at least one home type passes" (119), with home type as the first choice on the page. The "all types" figure (0) mixes different markets.
2. **Does the £180,000 budget include stamp duty?** It is a purchase price for now. If it must also cover the non-resident tax, 102 areas pass instead of 119.
3. **Should voids and management start at 0%?** At 0% the interest cover screen has no effect. At 20%, 88 authorities pass instead of 119.
