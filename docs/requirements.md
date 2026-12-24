# Requirements

**England & Wales vs Lagos Property: Prices, Rents and Gross Yields for Diaspora Investors**

Phase 1, 24 December 2026. Status: **draft for review**. Metric definitions are in [metric_dictionary.md](metric_dictionary.md); source checks are in [phase0_result.md](phase0_result.md).

## 1. Business user

**Primary user:** a Nigerian investor living in the UK who is weighing up a home to let in England or Wales against one in Lagos. They know one market better than the other, think in pounds and naira, and are not a data specialist.

**What they need:** a fair picture of what homes cost, what they rent for and the gross yield in each market, with a clear warning wherever the two sides are not measured the same way.

**What the dashboard does not do:** tell them what to buy.

## 2. The five questions

> These were drafted for this document because no earlier list was found in the project. Please check them against yours (open question 1).

| # | Question | Main sources | Coverage |
|---|---|---|---|
| 1 | How have sold prices and sales volumes changed across England and Wales since 2015, and where? | Price Paid category A | Local authority, 2015-2025 |
| 2 | How affordable are homes for local earners, and how much more do new builds sell for? | Price Paid category A; ONS earnings | Local authority, 2015-2025 (affordability from 2016) |
| 3 | What does a home sell and rent for in each region of England and Wales, and what gross yield does that give? | UK HPI; ONS PIPR | Region, snapshot months |
| 4 | What are the asking prices, asking rents and gross yields across Lagos areas and home sizes? | NPC monthly index | Lagos area, snapshot months |
| 5 | Put side by side in pounds, naira and US dollars, how do the two markets compare, and how far can that comparison be trusted? | All of the above; CBN rates | Region beside Lagos area, snapshot months |

## 3. Scope

### Years and months

| Part | Period |
|---|---|
| England and Wales history | January 2015 to December 2025, full years only |
| Snapshot, both markets | September, October and November 2026. December 2026 to be added when available (open question 2) |
| Lagos history | None. NPC changed its method in September 2026 |

### Geography levels

| Level | Use |
|---|---|
| England and Wales total | Snapshot price only. PIPR publishes no combined rent, so there is no combined yield (open question 3) |
| Region (9 English regions and Wales) | **Snapshot prices, rents and gross yields** |
| Local authority (318) | 2015-2025 history from Price Paid. UK HPI at this level is **context only** |
| Lagos state and NPC area | Snapshot. 20 areas have 100 or more listings for both rent and sale |

NPC areas are market areas. They are **not equivalents of local authorities or regions** and never appear in the same ranked list.

## 4. Source rules

1. **Snapshot prices for England and Wales come from the UK House Price Index**, by region and property type. They are **not** built from Price Paid medians, because Price Paid is too incomplete for recent months.
2. **Price Paid category A is the core for 2015-2025** at local authority level: trends, volumes, new-build premium and affordability. Property type O is left out.
3. **Same months on both sides.** Lagos (NPC), UK HPI and PIPR always use identical months. If one source lacks a month, that month is left out for all. No trailing windows.
4. **Freeze, then check.** Values are frozen after the UK HPI November release (due 20 January 2027). They are pulled again around March 2027, and changes are reported against the frozen values. Frozen values are not overwritten.
5. **UK HPI and Price Paid prices are never mixed in one series.** One is a mix-adjusted geometric mean and the other is a median of actual sales.
6. **Exchange rates:** monthly medians of the CBN central rate. Each month is converted at its own rate.

## 5. Snapshot record

One row per source per month is kept with the data. Position on 24 December 2026:

| Month | UK HPI release | UK HPI status | PIPR rent | NPC Lagos index | CBN daily rates (USD, GBP) |
|---|---|---|---|---|---|
| Sep 2026 | October 2026 edition, 16 Dec 2026 | Provisional, second estimate | Published 16 Dec 2026 edition | Published; reconstructed | 22, 22 |
| Oct 2026 | October 2026 edition, 16 Dec 2026 | Provisional, first estimate | Published 16 Dec 2026 edition | Published; labelled reconstructed | 21, 21 |
| Nov 2026 | **Due 20 Jan 2027** | Not published | Published 16 Dec 2026 edition | Published 11 Dec 2026 | 21, 21 |
| Dec 2026 | Not published | Not published | Due 20 Jan 2027 | Due 6 Jan 2027 | Month not finished |

- **Price Paid cutoff:** 30 October 2026 (release of 27 November 2026).
- **Planned re-pull:** around March 2027.

**Registration shortfall** (Price Paid category A homes, excluding type O):

| Month | Registered so far, 2026 | Same month, 2025 | 2026 as share of 2025 |
|---|---:|---:|---:|
| September | 40,059 | 69,569 | 58% |
| October | 19,260 | 80,771 | 24% |
| November | 0 | 70,312 | 0% |

The gap is a guide to missing registrations, not a measure of a fall in sales. Some of it may be real change in the market.

**Each saved snapshot row holds:** source, area, month, value, edition name, release date, date downloaded, file checksum, estimate number, provisional flag, Price Paid cutoff and planned re-pull date.

## 6. Labelling rules

| Rule | Wording or treatment |
|---|---|
| Place names | "England and Wales" or "E&W". "UK" is used only in source names such as UK House Price Index |
| E&W prices | **"Sold price"**. UK HPI figures add "average, UK HPI" |
| Lagos prices and rents | **"Asking price"** and **"asking rent"** |
| E&W rents | "Average private rent, all current tenancies (new and existing)". Never "market rent" or "new-let rent" |
| Yields | Always **"gross yield"**, with the note: before service charge, maintenance, agency fees, empty months and tax |
| Lagos yields | "Gross yield on asking prices" |
| Home type and size | Any link between E&W property types and Lagos bedroom sizes is labelled **"approximate"**. Bedroom counts appear on the Lagos side only |
| Recent months | "Provisional" on the latest 2-3 months. On 24 December 2026 this covers the whole snapshot |
| Reconstructed months | NPC's "Reconstructed" label is carried over |
| Comparability | Each side-by-side visual shows the flag from the metric dictionary |
| Growth | No growth rate for Lagos |

## 7. Licences and attribution

| Source | Licence | Credit to show |
|---|---|---|
| HM Land Registry Price Paid Data | OGL v3.0, with limits on address fields | Contains HM Land Registry data © Crown copyright and database right 2021. This data is licensed under the Open Government Licence v3.0. |
| UK House Price Index | OGL v3.0 | Contains HM Land Registry data © Crown copyright and database right 2020. This data is licensed under the Open Government Licence v3.0. |
| ONS (PIPR, earnings ratios, postcode lookup) | OGL v3.0 | Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data © Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026. |
| Nigeria Property Centre | CC BY 4.0 | Series name, month, "Nigeria Property Centre", link to the page used, link to the [licence](https://creativecommons.org/licenses/by/4.0/), and a note that figures were converted or averaged |
| Central Bank of Nigeria | No reuse terms found | "Exchange rates: Central Bank of Nigeria; monthly medians calculated by this project". The daily series is not republished |

The years 2020 and 2021 are those in HM Land Registry's own wording.

## 8. Out of scope

- Investment, tax, legal or mortgage advice, and any "buy" or "avoid" ranking
- Scotland and Northern Ireland
- Addresses, postcodes or single sales in any output
- Net yields, total returns and price forecasts
- Lagos trends or growth rates, and NPC data from before September 2026
- NPC listings, NPC quarterly reports and short-lets
- Commercial property and land
- Parallel-market exchange rates

## 9. Quality rules

| Rule | Threshold |
|---|---|
| Local authority median, volume-based figures | Hidden below 30 sales |
| New-build premium | Needs 30 or more new and 30 or more existing sales |
| Lagos gross yield | Needs 100 or more listings on both the rent and sale side (NPC's own rule) |
| Lagos price or rent | NPC does not publish below 20 listings; 20-99 is marked "small sample" |
| Own medians against ONS | See the price-to-earnings check in the metric dictionary |

The 30-sale limits are proposals (open question 6).

## 10. Open questions for you

1. **Are these the right five questions?** I could not find your original list.
2. **How should December fit with the freeze?** You asked to add December when available, and also to freeze after the November release. *Suggested:* freeze September-November in January as version 1. Add December later as version 2 without changing version 1.
3. **Is it acceptable to show no England and Wales yield total?** PIPR has England and Wales separately, but no combined figure. *Suggested:* show the 10 regions, England and Wales side by side, and do not create a weighted total.
4. **Should the dashboard include gross yields for local authorities, 2015-2025?** Your list for Price Paid does not mention yields. The data supports it (PIPR rents and category A medians both exist). *Suggested:* yes, as a separate page marked "caution", never mixed with the UK HPI snapshot yields.
5. **Is one re-pull in March 2027 enough?** UK HPI revises each month for a year, and most of the change comes later than March: in past data for England, the third estimate was typically 0.2% below the first, but the 13th was 1.6% below. *Suggested:* keep March, and add a final check in early 2028.
6. **Are you happy with the 30-sale minimum,** and with treating the 2025 new-build premium as provisional? New builds register slowly.
7. **Is this for a non-commercial portfolio only?** The address-data terms and CBN's missing reuse terms matter more if it will be used commercially.
