# Requirements

**Your Pounds, Measured in Naira: Where in England & Wales Does Diaspora Buy-to-Let Still Work? (2015–Jun 2026)**

Version 2, 25 December 2026. Status: **pivot approved**. It replaces the earlier plan to compare England and Wales with Lagos. Metric definitions are in [metric_dictionary.md](metric_dictionary.md); source checks are in [phase0_result.md](phase0_result.md).

## 1. User and decision

**User:** a Lagos-based investor, or a Nigerian bank's diaspora desk, with a fixed budget in pounds.

**Decision:** which local authorities in England & Wales to shortlist for **one** buy-to-let purchase.

**Not investment, tax, legal or mortgage advice.** The dashboard screens areas on averages. It cannot judge a single home, and a shortlist is a place to start looking, not a recommendation to buy.

## 2. The five questions

| # | Question | Main sources |
|---|---|---|
| Q1 | How many of the 318 local authorities pass every screen at my budget? | Price Paid category A; ONS PIPR rents |
| Q2 | Does the rent cover the mortgage at a 125% interest cover ratio (ICR), at a rate I choose? | As Q1, and the reader's own mortgage rate |
| Q3 | Which local authorities combine net yield with real (CPIH) price growth? | As Q1; ONS CPIH |
| Q4 | What did a 2015 purchase return in naira, split into £ property growth and the exchange rate? | Price Paid; CBN rates |
| Q5 | How far can each figure be trusted? | Validation checks, sample sizes, provisional labels |

**"Every screen" (Q1)** means all five, for the **same home type**: enough sales and a rent figure; median price within budget; net yield at or above the threshold; interest cover met; real price growth above 0 since 2015.

**Headline:** the number of England & Wales local authorities where at least one single home type passes every screen. "All types" mixed together is never counted. The naira figures are not part of it.

**Headline text:** "On realistic costs, no area clears a 6% net yield on a median-priced home". Second line: "318 local authorities, 2015 to Jun 2026. The closest is Mansfield terraced at 5.88%. Buying below the median brings back 2 to 34 areas. Use the Screener sliders to see which assumption changes the answer." The count also needs real price growth. Terraced homes in County Durham, Middlesbrough and Newcastle upon Tyne, and flats in Sunderland, reach 6%, but real prices there fell since 2015, so they do not pass. "Closest" is among areas with real price growth.

**When the count is 0,** show the 0 as its own number, with the ranked near misses and their gap to pass directly under it, then the "what has to give" table.

## 3. Scope

- **Area:** 318 local authorities in England & Wales, on April 2023 boundaries. "UK" appears in the title and in source names only.
- **No rent, so no yield:** City of London and Isles of Scilly.
- **Home types:** detached, semi-detached, terraced, flat or maisonette, and all types together. **Home type is the first selector on the page.**
- **Lagos:** one grey note on the Naira page: "Lagos asking prices range ₦94m to ₦1,658m. Not comparable with sold prices." No large figure.

### Fixed window

**One cut-off date, 30 June 2026, applies to every dashboard view.**

| Part | Rule |
|---|---|
| Yearly figures | 2015 to 2025. There is **no 2026 yearly row** |
| Latest figures | One row, labelled **"12 months to Jun 2026"** (July 2025 to June 2026) |
| January to June 2026 | Labelled **Provisional** |
| 2025, including its new builds | Labelled **Provisional** |
| New builds in 2026 | Hidden |
| Later months | Only on the trust and validation pages, and in the Lagos card |

The labels that move with each data release (Provisional, Incomplete, Left out) are used on the trust page only.

### Not in the dashboard

| Item | Where it stays |
|---|---|
| Lagos yields, and any ranking of Lagos against England & Wales | In the warehouse and [lagos_yield_coverage.md](lagos_yield_coverage.md) |
| Affordability ratios | Tooltip only |
| UK House Price Index | Validation page only |
| Engineering detail | README only |

## 4. Source rules

1. **Prices are Price Paid category A medians.** Property type O is left out. They are never mixed with UK HPI figures.
2. **Rents are ONS PIPR:** the average for **all current tenancies**, not new lets, so yields are labelled **"conservative"**. Yearly rent is the sum of 12 monthly figures.
3. **Price and rent always cover the same 12 months and the same home type.**
4. **Exchange rates:** CBN official rate, monthly median of the daily central rate. Parallel-market rates are not used, because no licensed source is available.
5. **CPIH applies to prices in pounds only,** never to naira.
6. **Service charge for flats** is one national assumption, from the English Housing Survey 2023-24. No reliable local or landlord figure was found.
7. **Purchase tax** uses the rates in [dashboard_settings.json](dashboard_settings.json), checked against official pages.
8. **Lagos figures are NPC's published averages,** not raw listings.

## 5. Data vintages

Position on 24 December 2026. File hashes, row counts and URLs are in [data_vintage.csv](data_vintage.csv).

| Dataset | Release or version | Pull date | Provisional? |
|---|---|---|---|
| Price Paid, yearly files 2015-2026 | October 2026 release, files dated 27 Nov 2026; sales to 30 Oct 2026 | 24 Dec 2026 | 2015-2024 no; **2025 yes**; 2026 labelled by month, October 2026 left out ([rules](phase4_result.md#8-review-decisions)) |
| UK House Price Index | October 2026 edition, 16 Dec 2026 | 24 Dec 2026 | **Yes**, latest 12 months are revised |
| ONS PIPR rents | 16 Dec 2026 edition, to November 2026 | 24 Dec 2026 | **Yes**, latest months; "in development" |
| ONS price-to-earnings workbook | 26 Mar 2026 edition, to 2025 | 24 Dec 2026 | 2025 earnings are provisional |
| ONS CPIH index (series L522) | 16 Dec 2026 release, to November 2026 | 24 Dec 2026 | No provisional flag in the file |
| ONS postcode lookup (NSPL) | November 2026 | 24 Dec 2026 | No |
| NPC monthly index | November 2026 release, 11 Dec 2026; method version 2 | 24 Dec 2026 | No flag; September and October are labelled reconstructed |
| CBN exchange rates | Daily rates to 24 Dec 2026 | 24 Dec 2026 | No; December is a part-month |

The snapshot versions (v1 and v2) from the earlier plan are withdrawn. The window is now fixed.

## 6. Labelling rules

| Rule | Wording or treatment |
|---|---|
| Place names | "England & Wales" in text and charts |
| Prices | **"Median sold price"** |
| Rents | "Average rent, all current tenancies". Never "market rent" or "new-let rent" |
| Yields | **"Gross yield"**, always beside net yield, with the note: before costs |
| Net yield | **"Net yield"**, with the note: after voids, management and a flat service charge; before ground rent, repairs, insurance, mortgage interest and tax |
| Interest cover | "On net rent, at the mortgage rate you choose, not a stressed rate" |
| Naira page | "Exchange-rate effect, not a real return" |
| Flats | Two warnings: the service charge is one national assumption; prices fell in real terms in most affordable flat markets |
| Real growth | "Real, after CPIH inflation". Prices are not adjusted for a change in the mix of homes sold |
| Naira figures | "CBN official rate, monthly median, June 2026", **"price only: no rent, tax, fees or mortgage"** and "not adjusted for inflation in Nigeria" |
| Naira headline | "8.7×, of which 5.96× is the exchange rate alone" |
| Naira gains | Never call a naira multiple a real gain. It is not adjusted for inflation in Nigeria |
| Small samples | 100-199 sales: "small sample, use with care" |
| Lagos note | "Lagos asking prices range ₦94m to ₦1,658m. Not comparable with sold prices." |
| Area totals | "Regions do not add up to England & Wales, because a few sales have no known local authority" |

## 7. Licences and attribution

**This is strictly a non-commercial portfolio project.** Any commercial use would need the address-data and CBN terms checked again.

| Source | Licence | Credit to show |
|---|---|---|
| HM Land Registry Price Paid Data | OGL v3.0, with limits on address fields | Contains HM Land Registry data © Crown copyright and database right 2021. This data is licensed under the Open Government Licence v3.0. |
| UK House Price Index | OGL v3.0 | Contains HM Land Registry data © Crown copyright and database right 2020. This data is licensed under the Open Government Licence v3.0. |
| ONS (PIPR, earnings ratios, CPIH, postcode lookup, boundaries) | OGL v3.0 | Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data © Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026. |
| English Housing Survey (Ministry of Housing, Communities and Local Government) | OGL v3.0 | Contains public sector information licensed under the Open Government Licence v3.0. |
| Nigeria Property Centre | CC BY 4.0 | Series name, month, "Nigeria Property Centre", link to the page used, link to the [licence](https://creativecommons.org/licenses/by/4.0/), and a note that figures were converted or averaged |
| Central Bank of Nigeria | No reuse terms found | "Exchange rates: Central Bank of Nigeria; monthly medians calculated by this project". The daily series is not republished |

The years 2020 and 2021 are those in HM Land Registry's own wording.

**Address data notice, shown with the Price Paid credit:** HM Land Registry's address notice: Price Paid Data contains address data processed against Ordnance Survey's AddressBase Premium product, which incorporates Royal Mail's PAF® database (Address Data). Royal Mail and Ordnance Survey permit use of Address Data in the Price Paid Data for personal and/or non-commercial use, and to display for the purpose of providing residential property price information services. Any other use needs Royal Mail's permission.

**Address fields never reach SQL Server or Power BI.** That covers PAON, SAON, street and locality, and also postcode, town, district and county, which HM Land Registry counts as address data too. They stay in one local file, used to find the local authority.

**Nigeria Property Centre terms** (re-checked 24 December 2026; the page was last updated 15 October 2026 and its reuse section is unchanged since the first check):
- The licence covers published market figures only. **Listings, photos, descriptions and advertiser content are not covered and are never collected or republished.**
- NPC's name may be used only for credit, not to suggest endorsement. Its logo is not used.
- Market data pages may be read by software at a reasonable rate, following robots.txt.
- NPC may change its terms. Figures already published under CC BY 4.0 stay under it, so the terms are checked again at each version.

## 8. Out of scope

- Investment, tax, legal or mortgage advice, and any "buy" or "sell" label. "Avoid" on the Trade-offs page is the name of one corner of a chart (low yield, falling real prices), with a note that the labels are not advice
- Scotland and Northern Ireland
- Addresses, postcodes or single sales in any output
- Yields after every cost (repairs, insurance, ground rent), income tax, capital gains tax, and price forecasts
- Lagos yields, trends or growth rates in the dashboard; NPC listings; short-lets
- Parallel-market exchange rates

## 9. Quality rules

| Rule | Threshold |
|---|---|
| Screener, growth and naira figures | **Hidden below 100 sales** in the period for that home type; **flagged at 100-199**. The minimum is a setting |
| Other Price Paid figures | Hidden below 30 sales |
| Rent | 12 published months, or no figure |
| Sales without a local authority | Counted under **"Unknown"** (key -1), never guessed. Not in any local authority figure |
| Lagos card | Areas with 100 or more listings for sale **and** for rent in each of the three months: 12 areas |

## 10. Settings a reader can change

| Setting | Default | Meaning |
|---|---:|---|
| Budget | £180,000 | Highest purchase **price**. Stamp duty and cash needed are shown beside it. The count with stamp duty inside the budget is a sensitivity figure |
| Net yield threshold | 6% | After uplift, voids, management and the flat service charge |
| Mortgage rate | 5.5% | Interest-only. The reader's assumption, not a quote |
| Loan to value (LTV) | 75% | The rest is the deposit |
| Interest cover | 1.25 | Net rent over interest at the chosen mortgage rate. Lenders set their own |
| New-let rent uplift | 0% | 0-10%. Moves the ONS average of all tenancies towards rent on a new let. Our assumption: ONS publishes no new-let figure. ONS rents average all current tenancies and lag new-let rents: [Private rental growth measures, a UK comparison: January to December 2022](https://www.ons.gov.uk/economy/inflationandpriceindices/articles/comparingmeasuresofprivaterentalgrowthintheuk/januarytodecember2022) (ONS, 25 January 2023) and [How we measure rental price inflation](https://blog.ons.gov.uk/2025/04/01/how-we-measure-rental-price-inflation/) (ONS blog, 1 April 2025) |
| Voids and management | 20% | An assumption. Taken off rent for net yield and interest cover |
| Service charge, flats | £1,500 a year | National median, England 2023-24. The same in every area |
| Minimum sample | 100 / 200 | Hide below, flag below |

## 11. Backlog

| Item | Note |
|---|---|
| **EPC ratings (version 2)** | Energy rules affect which homes can be let |
| Lender stress test | Not built. A lender stress test (interest cover of 125% or 145% at a higher stressed rate) would only make the test stricter. |
| Rent, costs and tax in the naira return | The default is price only |
| S5 validation check | Run again on the next Price Paid release ([plan](phase4_result.md#5-known-limitations)) |

## 12. Decisions log

| Question | Decision |
|---|---|
| Subject | Screener for England & Wales local authorities, not a comparison with Lagos (pivot, 25 December 2026) |
| Headline | At least one single home type passes every screen, including real growth (Phase 5a review). Wording changed in Phase 5b round 4 |
| Defaults | 20% for voids and management, net yield of 6%, service charge for flats (Phase 5a review) |
| Window | Fixed cut-off of 30 June 2026 |
| Minimum sample | 100 sales, flagged to 199, as a setting |
| Lagos | One card. Yields and rankings removed from the dashboard |
| Sales without an authority | "Unknown" member, key -1 (Phase 2 review) |
| Sales counts | Our own. UK HPI volumes on the validation page only (Phase 4 review) |
| Power BI sign-in | Windows authentication only; import only the `pbi` views (Phase 3 review) |
| Use | Strictly non-commercial portfolio |
