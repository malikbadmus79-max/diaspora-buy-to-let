# Your Pounds, Measured in Naira: Where in England & Wales Does Diaspora Buy-to-Let Still Work? (2015–Jun 2026)

Portfolio project by Malik Badmus. Status: Phase 5b (Power BI report), under review.

- [Requirements](docs/requirements.md)
- [Metric dictionary](docs/metric_dictionary.md)
- [Data and feasibility check](docs/phase0_result.md)
- [Ingestion result](docs/phase2_result.md)
- [Warehouse result](docs/phase3_result.md)
- [Validation against official figures](docs/phase4_result.md)
- [Screener: views, calculations and headline figures](docs/phase5a_result.md)
- [Columnstore test](docs/tuning_result.md)
- [Report: pages, model and how to open it](docs/report_spec.md)
- [Report: expected values](docs/expected_values.md)
- [Notes for Power BI](docs/power_bi_notes.md)
- [Lagos yields: not in the dashboard](docs/lagos_yield_coverage.md)
- [Data log](docs/data_log.md)

A Power BI dashboard for a Lagos-based investor, or a Nigerian bank's diaspora desk, with a fixed budget in pounds. It screens the 318 local authorities in England & Wales for one buy-to-let purchase: price, rent, net yield, interest cover, real price growth, and what the same purchase looks like in naira.

- **Main result:** **On realistic costs, no area clears a 6% net yield on a median-priced home.** 318 local authorities, 2015 to Jun 2026. The closest is Mansfield terraced at 5.88%. Buying below the median brings back 2 to 34 areas. Use the Screener sliders to see which assumption changes the answer. The count also needs real price growth. Terraced homes in County Durham, Middlesbrough and Newcastle upon Tyne, and flats in Sunderland, reach 6%, but real prices there fell since 2015, so they do not pass. "Closest" is among areas with real price growth. The [result page](docs/phase5a_result.md) shows what would have to change.
- **Window:** 2015 to June 2026, with one fixed cut-off date.
- **Not investment, tax or mortgage advice.** It screens areas on averages and cannot judge a single home.
- The project first compared England & Wales with Lagos. Reports for Phases 0 to 4 use that earlier title.

## Methods

**How the defaults were set.** The defaults were not set in advance. A first run (commit 3628cac: 0% voids, no service charge, real-growth check left out) gave 119 areas. On review, we replaced the gross yield with a net yield and made real growth a required check. Those changes, with realistic costs (3aee0ec), gave 0. The defaults have not changed since. Both runs are in the repo, and the sensitivity table shows what would change the result.

**Keep the PC awake during long test runs.** `tests/test_warehouse.py` takes about 7 to 13 minutes. In one run the PC went into standby, SQL Server ran out of memory and one test failed. It passed when run again, and no data was lost.

## Limits

- **Rents:** ONS rents average all current tenancies and lag new-let rents. The new-let rent uplift slider lets you test that gap. Sources: [Private rental growth measures, a UK comparison: January to December 2022](https://www.ons.gov.uk/economy/inflationandpriceindices/articles/comparingmeasuresofprivaterentalgrowthintheuk/januarytodecember2022) (ONS, 25 January 2023) and [How we measure rental price inflation](https://blog.ons.gov.uk/2025/04/01/how-we-measure-rental-price-inflation/) (ONS blog, 1 April 2025).
- **Lending:** A lender stress test (interest cover of 125% or 145% at a higher stressed rate) would only make the test stricter.

## Stack and sources

Stack: DuckDB (data prep), SQL Server (star schema, columnstore) and Power BI (project files in `powerbi/`).

Data sources (confirmed in Phase 0):
- HM Land Registry Price Paid Data. Contains HM Land Registry data © Crown copyright and database right 2021. This data is licensed under the Open Government Licence v3.0.
  - HM Land Registry's address notice: Price Paid Data contains address data processed against Ordnance Survey's AddressBase Premium product, which incorporates Royal Mail's PAF® database (Address Data). Royal Mail and Ordnance Survey permit use of Address Data in the Price Paid Data for personal and/or non-commercial use, and to display for the purpose of providing residential property price information services. Any other use needs Royal Mail's permission. **This project publishes no address data:** it is used only on a local machine to find each sale's local authority.
- UK House Price Index (HM Land Registry and ONS). Contains HM Land Registry data © Crown copyright and database right 2020. This data is licensed under the Open Government Licence v3.0.
- ONS Price Index of Private Rents, ONS house price to earnings ratios, ONS House Price Statistics for Small Areas (validation only), the National Statistics Postcode Lookup, and Local Authority District boundaries (May 2023, for the map). Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data © Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026.
- [Nigeria Property Centre](https://nigeriapropertycentre.com/market-trends/average-prices) monthly index (published summary figures only, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
- English Housing Survey 2023 to 2024 (flat service charges), Ministry of Housing, Communities and Local Government. Contains public sector information licensed under the Open Government Licence v3.0.
- Purchase tax rates: HM Revenue & Customs on GOV.UK (England) and legislation.gov.uk (Wales), Open Government Licence v3.0.
- Central Bank of Nigeria exchange rates (monthly medians calculated by this project).
