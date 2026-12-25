# Requirements

**England & Wales vs Lagos Property: Prices, Rents and Gross Yields for Diaspora Investors**

Phase 1, 24 December 2026. Status: **approved**. Metric definitions are in [metric_dictionary.md](metric_dictionary.md); source checks are in [phase0_result.md](phase0_result.md).

## 1. Business user

**Primary user:** a Nigerian investor living in the UK who is weighing up a home to let in England or Wales against one in Lagos. They know one market better than the other, think in pounds and naira, and are not a data specialist.

**What they need:** a fair picture of what homes cost, what they rent for and the gross yield in each market, with a clear warning wherever the two sides are not measured the same way.

**What the dashboard does not do:** tell them what to buy.

## 2. The five questions

| # | Question | Main sources | Level and period |
|---|---|---|---|
| Q1 | How have England and Wales prices and sales volumes changed 2015-2025, by region and property type? | Price Paid category A; CPIH for one optional "real" view | Region x type, 2015-2025 (**2025 provisional**) |
| Q2 | Which local authorities and regions are most and least affordable (price / earnings)? | Price Paid category A; ONS earnings | Local authority and region, 2016-2025 |
| Q3 | How big is the new-build premium by region? | Price Paid category A | Region, **headline 2015-2024**; 2025 shown as provisional because of its low new-build share |
| Q4 | What are Lagos asking prices and rents by area and bedrooms, in ₦, £ and US$? | NPC monthly index; CBN rates | NPC area x bedrooms, Sep-Nov 2026 snapshot |
| Q5 | How do **indicative gross yields** compare between England and Wales regions and Lagos areas for the **same months**? | UK HPI and ONS PIPR; NPC monthly index | Region beside Lagos area, Sep-Nov 2026 |

**Rules for Q5**
- The England and Wales side uses UK HPI prices and PIPR rents for September-November 2026. **It never uses 2025 sold prices.**
- It is always labelled "indicative gross yield", "asking vs sold" and "caution".

## 3. Scope

### Years and months

| Part | Period |
|---|---|
| England and Wales history | January 2015 to December 2025, full years only. **2025 is provisional.** Affordability starts in 2016 |
| Snapshot, both markets | September, October and November 2026 (version 1). December 2026 is added in version 2 |
| Lagos history | None. NPC changed its method in September 2026 |

### Geography levels

| Level | Use |
|---|---|
| England and Wales total | Prices and volumes only. **No combined yield**, because PIPR publishes no combined rent |
| England, and Wales | Shown separately, including yields |
| Region (9 English regions; Wales alongside) | Main level for Q1, Q3 and Q5; also in Q2 |
| Local authority (318) | Q2 affordability, and detail behind Q1. UK HPI at this level is **context only**. No yields in version 1 (see backlog) |
| Lagos state and NPC area | Snapshot (Q4, Q5), using cells that meet the listing minimum in section 9 |

NPC areas are market areas. They are **not equivalents of local authorities or regions** and never appear in the same ranked list.

## 4. Source rules

1. **Snapshot prices for England and Wales come from the UK House Price Index**, by region and property type. They are **not** built from Price Paid medians, because Price Paid is too incomplete for recent months.
2. **Price Paid category A is the core for 2015-2025:** trends, volumes and new-build premium by region, and affordability by local authority and region. Property type O is left out.
3. **Same months on both sides.** Lagos (NPC), UK HPI and PIPR always use identical months. If one source lacks a month, that month is left out for all. No trailing windows.
4. **Versions are frozen.** See section 5. A frozen value is never overwritten.
5. **UK HPI and Price Paid prices are never mixed in one series.** One is a mix-adjusted geometric mean and the other is a median of actual sales.
6. **Exchange rates:** CBN official rate, monthly median of the daily central rate, for the same months as the snapshot. Each month is converted at its own rate.
7. **England and Wales rents are ONS PIPR:** the average across all current tenancies, not new-let rents.
8. **Lagos figures are NPC's published averages (medians), not raw listings.** This project does no listing-level de-duplication. NPC's own method counts a repeat once when advertiser, locality, bedrooms and price are the same. The same home advertised by two agents could still count twice.
9. **Prices are nominal** (not adjusted for inflation). One optional chart or note shows 2015-2025 England and Wales prices adjusted with ONS CPIH, clearly labelled "real".

## 5. Versions and data vintages

### Snapshot versions

| Version | Months | Frozen when | Status |
|---|---|---|---|
| **v1** | September-November 2026 | After the UK HPI November release, due 20 January 2027 | Not frozen yet |
| **v2** | v1 months plus December 2026 | After UK HPI, PIPR and NPC have all published December | Planned |

- **Stamp:** each version records the release or listing date of every source, using the vintage table below.
- **v2 keeps the v1 values** for September-November and adds December. A four-month average therefore mixes release dates, and the stamp makes that visible.
- **March 2027 re-pull:** all snapshot months are downloaded again, and changes are reported against the frozen versions.
- **Known limitation:** UK HPI revises each month for a year. In past data for England, the third estimate was typically 0.2% below the first, but the 13th was 1.6% below. The March check will miss most of that. A final check in early 2028 would catch it, but it is **not a commitment**.

### Data-vintage table

Position on 24 December 2026. This table is updated for each version. File hashes, row counts and URLs are in [data_vintage.csv](data_vintage.csv).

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

### Month-by-month record

| Month | UK HPI status | PIPR rent | NPC Lagos index | CBN daily rates (USD, GBP) |
|---|---|---|---|---|
| Sep 2026 | Provisional, second estimate | Published | Published 11 Oct 2026; reconstructed | 22, 22 |
| Oct 2026 | Provisional, first estimate | Published | Published 8 Nov 2026; labelled reconstructed | 21, 21 |
| Nov 2026 | **Due 20 Jan 2027** | Published | Published 11 Dec 2026 | 21, 21 |
| Dec 2026 | Not published | Due 20 Jan 2027 | Due 6 Jan 2027 | Month not finished |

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
| Yields | Always **"indicative gross yield"**, with the note: before service charge, maintenance, agency fees, empty months and tax |
| Yield comparison (Q5) | "Asking vs sold" and "Caution" on every visual |
| Inflation | "Nominal" by default. The CPIH-adjusted view is labelled "real, 2025 prices" |
| Naira conversions | "CBN official rate, monthly median". **CPIH is never applied to naira** |
| Region totals | Note beside any table with a national total: "Regions do not add up to England and Wales, because a few sales have no known local authority" |
| Home type and size | Any link between E&W property types and Lagos bedroom sizes is labelled **"approximate"**. Bedroom counts appear on the Lagos side only |
| Recent months | "Provisional" on the latest 2-3 months. On 24 December 2026 this covers the whole snapshot. All 2025 Price Paid figures are also provisional |
| Rebuilt months | Every Lagos row carries `rebuilt_from_archive`: true for September and October 2026, which NPC rebuilt from archived listings. **It is carried into SQL Server and shown in Power BI tooltips** |
| Comparability | Each side-by-side visual shows the flag from the metric dictionary |
| Growth | No growth rate for Lagos |

## 7. Licences and attribution

**This is strictly a non-commercial portfolio project.** Any commercial use would need the address-data and CBN terms checked again.

| Source | Licence | Credit to show |
|---|---|---|
| HM Land Registry Price Paid Data | OGL v3.0, with limits on address fields | Contains HM Land Registry data © Crown copyright and database right 2021. This data is licensed under the Open Government Licence v3.0. |
| UK House Price Index | OGL v3.0 | Contains HM Land Registry data © Crown copyright and database right 2020. This data is licensed under the Open Government Licence v3.0. |
| ONS (PIPR, earnings ratios, CPIH, postcode lookup) | OGL v3.0 | Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data © Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026. |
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

- Investment, tax, legal or mortgage advice, and any "buy" or "avoid" ranking
- Scotland and Northern Ireland
- Addresses, postcodes or single sales in any output
- Local authority yields in version 1 (see backlog)
- Net yields, total returns and price forecasts
- Lagos trends or growth rates, and NPC data from before September 2026
- NPC listings, NPC quarterly reports and short-lets
- Commercial property and land
- Parallel-market exchange rates: no licensed source is available

## 9. Quality rules

| Rule | Threshold |
|---|---|
| Any England and Wales figure from Price Paid | **Hidden below 30 sales** |
| New-build premium | 30 or more new **and** 30 or more existing sales |
| Lagos asking price or rent | Area x bedroom cell with **20 or more listings in every snapshot month**. 20-99 is marked "small sample" |
| Lagos yield | **100 or more listings on both the rent and sale side**, in every snapshot month (NPC's own rule for yields) |
| Lagos yields: areas | **12 areas qualify:** Ajah, Gbagada, Ibeju Lekki, Ikeja, Ikoyi, Lekki, Magodo, Maryland, Ogudu, Surulere, Victoria Island and Yaba. The 29 excluded areas are listed with reasons in [lagos_yield_coverage.md](lagos_yield_coverage.md). **No imputation:** an area that misses the rule has no yield |
| Sales without a local authority | Counted under **"Unknown"** (geography key -1), never blank and never guessed |
| Listing counts | NPC's count is stored and shown for every Lagos figure used |
| NPC "3-month figures" | Not used: they pool other months |
| Own ratios against ONS | See the check in the metric dictionary |

NPC publishes a listing count for each cell and month, so the 20-listing minimum can be applied directly. The fallback to the 20 largest areas is not needed.

UK HPI and PIPR publish no sample size with each figure, so the 30-sale rule cannot be applied to them.

## 10. Exchange-rate sensitivity

Every £ and US$ figure for Lagos depends on the rate used.

- **Effect:** if the naira were 10% weaker (more naira per pound), every Lagos value in pounds would be about 9% lower. If it were 10% stronger, values would be about 11% higher.
- **Yields are not affected,** because price and rent are converted at the same rate.
- **Parallel-market rates are not used,** because there is no licensed source. If a buyer's real rate differs from the CBN rate, their real cost differs too.
- The dashboard shows ₦ beside every converted figure.

## 11. Backlog (not in version 1)

| Item | Note |
|---|---|
| **Local authority gross yields** | PIPR rents and category A medians both exist by authority. Would need its own page marked "caution", kept apart from the UK HPI yields |
| Final revision check, early 2028 | Known limitation, not a commitment |
| Lagos trend | 12 comparable months arrive with the August 2027 figures |

## 12. Decisions log

| Review question | Decision |
|---|---|
| Five questions | Set by the project owner (section 2) |
| December and the freeze | September-November is v1; December is added as v2 |
| Combined England and Wales yield | None. Regions, England and Wales are shown separately |
| Local authority yields | Out of version 1; in the backlog |
| Revision checks | March 2027 re-pull. Early 2028 is a known limitation only |
| Minimum counts, England and Wales | 30 sales |
| Minimum counts, Lagos | **20 listings for asking prices and rents. 100 on both the rent and sale side for yields**, because NPC withholds yields below that (confirmed at Phase 1 review) |
| Lagos yield areas | 12 included, 29 excluded, no imputation (Phase 2 review) |
| Rebuilt months | September-October kept and flagged; yields tested on November alone (Phase 2 review) |
| Sales without an authority | "Unknown" member, key -1 (Phase 2 review) |
| Power BI sign-in | Windows authentication only; import only the `pbi` views (Phase 3 review) |
| Use | Strictly non-commercial portfolio |
