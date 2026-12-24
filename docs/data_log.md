# Data log

Decisions and events about how data is handled. Files, hashes and pull dates are in [data_vintage.csv](data_vintage.csv).

| Date | Event | Outcome |
|---|---|---|
| 24 Dec 2026 | 15 NPC pages were left in a temporary folder by early checks. Some showed live listing teasers | Deleted. A repeat search found none |
| 24 Dec 2026 | One NPC listing teaser remains in the local Claude Code chat log (one record, stored twice). It is outside the project and is not committed | **Not removed.** The record was found and an edit to blank only that text was prepared, but the tool's safety check blocked changes to its own log. The project owner can remove it by deleting that session's log |
| 24 Dec 2026 | The Phase 0 test tables in SQL Server held Price Paid address columns | Dropped. No address data goes to SQL Server or Power BI |
| 24 Dec 2026 | 1,916 category A sales from 2015-2025 (2,042 including 2026) have no local authority | Labelled "Unknown" (geography key -1), not guessed |
| 24 Dec 2026 | NPC rebuilt September and October 2026 from archived listings | Kept, and flagged on every row with `rebuilt_from_archive` |
