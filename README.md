# Your Pounds, Measured in Naira: Where in England & Wales Does Diaspora Buy-to-Let Still Work? (2015 to Jun 2026)

On realistic costs, no median-priced home pairs a 6% net yield with real price growth.

Skills shown: SQL Server star schema, DAX, Power BI saved as text files in git, Python and DuckDB, testing against official figures.

Read the 3-page brief: [docs/insights_brief.pdf](docs/insights_brief.pdf)

![Answer page: 0 of 318 local authorities pass, with the closest misses and a map](docs/screenshots/1_answer.png)

## The question

A good rental home must pay you well and keep its value. For a Nigerian investor with £180,000 to spend, which of the 318 local authorities in England & Wales still offer both? This project tests price, rent after costs, mortgage cover and growth after inflation.

## What I found

- Nothing passes. The closest area with real price growth is Mansfield, where terraced homes have a 5.88% net yield.
- Four areas are yield traps. County Durham, Middlesbrough, Newcastle upon Tyne and Sunderland clear 6%, but their prices have fallen after inflation since 2015.
- Something has to give. One area passes if voids and management cost 18.41% of rent (default 20%), if you accept a 5.88% yield, or if new-let rents run 1.98% above the average. Five pass at a 5.45% yield. No mortgage rate or budget is enough alone.
- The naira gain is mostly currency. A typical home bought in June 2015 is worth 8.7x as much in naira. That is 1.46x from its price multiplied by 5.96x from the exchange rate. Exchange-rate effect, not a real return.

## Dashboard

[All main pages in one PDF](docs/dashboard.pdf)

| Page | What it shows |
|---|---|
| [Answer](docs/screenshots/1_answer.png) | Result, near misses, what has to give |
| [Screener](docs/screenshots/2_screener.png) | Test your own costs and budget ([example](docs/screenshots/7_screener_voids_19_uplift_1.png)) |
| [Trade-offs](docs/screenshots/3_tradeoffs.png) | Yield against real price growth |
| [Naira lens](docs/screenshots/4_naira_lens.png) | Price growth and exchange rate, split |
| [Area deep dive](docs/screenshots/5_area_deep_dive_mansfield_terraced.png) | One area over time (not in the PDF) |
| [Trust & method](docs/screenshots/6_trust_and_method.png) | 15 data checks: 7 pass, 7 fail for a known or partly known reason, 1 is still open |

## Data

The dashboard stops at 30 June 2026. Files downloaded 24 December 2026, survey read 25 December ([full log](docs/data_vintage.csv)).

| Source | Used for | Release | Licence |
|---|---|---|---|
| HM Land Registry Price Paid | Sold prices | 27 Nov 2026 | OGL v3.0, limits on address data |
| ONS private rents (PIPR) | Rents | 16 Dec 2026 | OGL v3.0 |
| ONS CPIH | Inflation | 16 Dec 2026 | OGL v3.0 |
| ONS postcode and area lookups | Matching sales to areas | Nov 2026 | OGL v3.0 |
| UK House Price Index | Checks only | 16 Dec 2026 | OGL v3.0 |
| ONS house price to earnings ratio | Checks only | 26 Mar 2026 | OGL v3.0 |
| English Housing Survey 2023 to 2024 | Cost assumption (flat service charge) | 17 Jul 2025, updated 7 Jul 2026 | OGL v3.0 |
| Central Bank of Nigeria | Exchange rates | 24 Dec 2026 | No reuse terms found, monthly medians only |
| Nigeria Property Centre | One Lagos note | 11 Dec 2026 | CC BY 4.0 |

## How it was built

- Python and DuckDB clean 11.8 million Price Paid records (11,766,943) into 10.0 million standard sales (9,977,127).
- SQL Server holds a star schema, with read-only views for the report.
- Power BI is saved as text files (TMDL and PBIR).
- 105 expected-value checks compare the dashboard with SQL, and 174 automated tests cover the rest.

## How the defaults were set

The defaults were not set in advance. A first run on gross yield (commit 3628cac: 0% voids, no service charge, real-growth check left out) gave 119 areas. On review, I replaced the gross yield with a net yield and made real growth a required check. Those changes, with realistic costs (3aee0ec), gave 0. The defaults have not changed since. Both runs are in the repo, and the sensitivity table shows what would change the result.

## Limits

- ONS rents average all current tenancies and lag new-let rents ([ONS comparison](https://www.ons.gov.uk/economy/inflationandpriceindices/articles/comparingmeasuresofprivaterentalgrowthintheuk/januarytodecember2022), [ONS blog](https://blog.ons.gov.uk/2025/04/01/how-we-measure-rental-price-inflation/)). The new-let rent uplift slider lets you test that gap.
- Voids of 20% and the £1,500 flat charge are assumptions, the same in every area.
- Net yield is before ground rent, repairs, insurance, mortgage interest and tax.
- Interest cover uses the chosen rate, not a stressed one. A lender stress test (interest cover of 125% or 145% at a higher stressed rate) would only make the test stricter.
- Growth is not adjusted for the mix of homes sold.
- In most affordable flat markets, prices fell in real terms.
- City of London and Isles of Scilly have no ONS rent.
- This is not investment, tax or mortgage advice.

## How to reproduce

You need Windows, Python 3.12, SQL Server Express (instance `SQLEXPRESS`, max server memory set to 1024 MB), ODBC Driver 18 and Power BI Desktop. Everything signs in with Windows authentication, so there are no passwords to set. Raw data is not in git. The scripts download it from the publishers.

1. Get the code and install the packages:

   ```
   git clone https://github.com/malikbadmus79-max/diaspora-buy-to-let.git
   cd diaspora-buy-to-let
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Download and clean the data:

   ```
   python src/ingest_price_paid.py
   python src/ingest_geography.py
   python src/ingest_pipr.py
   python src/ingest_earnings.py
   python src/ingest_ukhpi.py
   python src/ingest_cpih.py
   python src/ingest_fx.py
   python src/ingest_npc.py
   ```

3. Build the `uk_lagos` database (the name comes from an earlier version of the project). The script says that it skips one monthly update file, which is not in git. The yearly files already include its sales.

   ```
   python src/build_warehouse.py
   ```

4. Open `powerbi/uk_naira.pbip` in Power BI Desktop and press Refresh now. Choose Windows sign-in if asked.
5. Close Power BI Desktop and run the checks:

   ```
   python tools/check_expected.py
   python -m pytest
   ```

Publishers revise their data, so a new download can give slightly different figures. The Nigeria Property Centre script expects the September to November 2026 pages and may need its months updated. `docs/data_vintage.csv` holds the hash of every file used here. The warehouse tests take 7 to 13 minutes, so keep the PC awake.

More detail: [requirements](docs/requirements.md), [metric definitions](docs/metric_dictionary.md), [report guide](docs/report_spec.md), [results and sensitivities](docs/phase5a_result.md), [validation](docs/phase4_result.md), [warehouse](docs/phase3_result.md), [data log](docs/data_log.md).

## Credits and licences

This is a non-commercial portfolio project.

- Price Paid: Contains HM Land Registry data © Crown copyright and database right 2021. This data is licensed under the Open Government Licence v3.0. Address data is used only on a local machine, with the permission of Royal Mail and Ordnance Survey for non-commercial use. None is shown. The [full address notice](docs/requirements.md#7-licences-and-attribution) is in the requirements.
- UK House Price Index: Contains HM Land Registry data © Crown copyright and database right 2020. This data is licensed under the Open Government Licence v3.0.
- English Housing Survey and tax rates: Contains public sector information licensed under the Open Government Licence v3.0.
- Rents, CPIH and boundaries: Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data © Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026.
- Lagos figures: [Nigeria Property Centre](https://nigeriapropertycentre.com/market-trends/average-prices) monthly index, September to November 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), averaged by this project.
- Exchange rates: Central Bank of Nigeria, monthly medians calculated by this project.

## AI use

Built with AI coding help (Claude Code) under my direction. I set the questions and rules, checked the key results, and can explain how each figure is calculated.

## Author

Malik Badmus, [LinkedIn](https://www.linkedin.com/in/malik-badmus)
