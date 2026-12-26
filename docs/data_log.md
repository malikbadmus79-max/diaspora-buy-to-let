# Data log

Decisions and events about how data is handled. Files, hashes and pull dates are in [data_vintage.csv](data_vintage.csv).

| Date | Event | Outcome |
|---|---|---|
| 24 Dec 2026 | 15 NPC pages were left in a temporary folder by early checks. Some showed live listing teasers | Deleted. A repeat search found none |
| 25 Dec 2026 | One short NPC listing teaser appears in the coding assistant's local chat log (outside the project, not published, not used in any data). Left as is. | No action, by decision of the project owner |
| 24 Dec 2026 | The Phase 0 test tables in SQL Server held Price Paid address columns | Dropped. No address data goes to SQL Server or Power BI |
| 24 Dec 2026 | 1,916 category A sales from 2015-2025 (2,042 including 2026) have no local authority | Labelled "Unknown" (geography key -1), not guessed |
| 25 Dec 2026 | Monthly Price Paid updates are archived locally and listed in [monthly_updates.csv](monthly_updates.csv) | A rebuild applies them again. The archived files hold address data, so they stay on this computer and out of git |
| 24 Dec 2026 | NPC rebuilt September and October 2026 from archived listings | Kept, and flagged on every row with `rebuilt_from_archive` |
| 25 Dec 2026 | Recent sales: counts and medians for March-July 2026 are labelled "Provisional", August-September "Incomplete"; October 2026 and all 2026 new builds are left out | By decision of the project owner. Replaces the rule that left all 2026 prices blank |
| 25 Dec 2026 | Files used only to check our figures (ONS small-area house prices, HM Land Registry repossession volumes) | Listed in [validation_sources.csv](validation_sources.csv), not in the data vintage log, so they do not enter the warehouse |
| 25 Dec 2026 | Dashboard window fixed at 30 June 2026 | By decision of the project owner. Later months are held, and shown on the trust and validation pages only |
| 25 Dec 2026 | Purchase tax rates checked. gov.wales refuses automated requests (error 403) | Not retried. The Welsh rates come from the regulations on legislation.gov.uk |
| 25 Dec 2026 | Welsh higher rates up to £750,000 checked by hand on gov.wales by the project owner | They match legislation.gov.uk. Effective on or after 11 December 2024 |
| 25 Dec 2026 | Service charge for flats: £1,500 a year, the median in the English Housing Survey 2023-24 | One national assumption, which a reader can change. No reliable figure for landlords, Wales or single authorities was found |
| 25 Dec 2026 | Naira figures are not adjusted for inflation in Nigeria | The CPI was rebased to 2024, and no official linked series for 2015 to 2026 was found |
| 25 Dec 2026 | Default settings changed on review: 119 areas in `3628cac`, 0 in `3aee0ec` | How the defaults were set is explained in [phase5a_result.md](phase5a_result.md). Unchanged since |
| 26 Dec 2026 | Local authority boundaries for the map: ONS, May 2023, ultra-generalised (BUC) | Open Government Licence v3.0. The 318 codes match ours exactly. Steps in [report_spec.md](report_spec.md#4-map) |
| 26 Dec 2026 | A Power BI refresh stopped and waited while the PC was short of memory: some views asked SQL Server for more than it could give | The inputs of the screener are now stored in `agg.la_period_input`, rebuilt by `etl.refresh_window`. Every view returns the same rows as before |
| 26 Dec 2026 | Finer slider steps: voids 0.05, net yield threshold and new-let rent uplift 0.01 | So that a reader can reach the break-even values. Defaults and ranges are unchanged |
| 26 Dec 2026 | Headline reworded, gross yield shown beside net yield, and "Rent uplift" renamed "New-let rent uplift" | Approved in review. No data, default or result changed |
| 26 Dec 2026 | Final headline: "On realistic costs, no median-priced home pairs a 6% net yield with real price growth". Dashboard frozen | Approved in review. It now says that real growth is part of the test. No data or result changed |
| 26 Dec 2026 | Fixed: interest cover on the deep dive could be 0.01 out (Mansfield 1.42, correct 1.43), and the net yield needed was rounded to two decimals when cover asks for more than the threshold | The sliders hold currency values, which Power BI rounds to four decimals inside a product. The slider measures now return decimal numbers. No result at the defaults changed. `check_expected.py` now compares every area |
| 26 Dec 2026 | Trade-offs chart: only yield traps, Manchester (highest real growth, terraced) and Westminster (lowest) are named, each beside its own dot. README rewritten | Some names sat closer to a neighbouring dot than to their own. No data or result changed |
