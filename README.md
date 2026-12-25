# England & Wales vs Lagos Property: Prices, Rents and Gross Yields for Diaspora Investors

Portfolio project by Malik Badmus. Status: Phase 4 (validation against official figures) review decisions applied.

- [Requirements](docs/requirements.md)
- [Metric dictionary](docs/metric_dictionary.md)
- [Data and feasibility check](docs/phase0_result.md)
- [Ingestion result](docs/phase2_result.md)
- [Lagos yields: areas covered and sensitivity](docs/lagos_yield_coverage.md)
- [Warehouse result](docs/phase3_result.md)
- [Validation against official figures](docs/phase4_result.md)
- [Columnstore test](docs/tuning_result.md)
- [Notes for Power BI](docs/power_bi_notes.md)
- [Data log](docs/data_log.md)

A Power BI dashboard comparing completed sales and official rents in England and Wales with Lagos asking prices and rents, for UK-based Nigerian investors. Yields are gross, and Lagos is a snapshot from September 2026 onwards, not a trend. It compares markets; it does not give investment advice.

Stack: DuckDB (data prep), SQL Server (star schema, columnstore) and Power BI (planned).

Data sources (confirmed in Phase 0):
- HM Land Registry Price Paid Data. Contains HM Land Registry data © Crown copyright and database right 2021. This data is licensed under the Open Government Licence v3.0.
  - HM Land Registry's address notice: Price Paid Data contains address data processed against Ordnance Survey's AddressBase Premium product, which incorporates Royal Mail's PAF® database (Address Data). Royal Mail and Ordnance Survey permit use of Address Data in the Price Paid Data for personal and/or non-commercial use, and to display for the purpose of providing residential property price information services. Any other use needs Royal Mail's permission. **This project publishes no address data:** it is used only on a local machine to find each sale's local authority.
- UK House Price Index (HM Land Registry and ONS). Contains HM Land Registry data © Crown copyright and database right 2020. This data is licensed under the Open Government Licence v3.0.
- ONS Price Index of Private Rents, ONS house price to earnings ratios, ONS House Price Statistics for Small Areas (validation only), and the National Statistics Postcode Lookup. Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data © Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026.
- [Nigeria Property Centre](https://nigeriapropertycentre.com/market-trends/average-prices) monthly index (published summary figures only, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
- Central Bank of Nigeria exchange rates (monthly medians calculated by this project).
