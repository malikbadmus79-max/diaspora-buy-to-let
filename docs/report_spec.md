# Report specification

The Power BI report in [powerbi/](../powerbi). Metric rules are in [power_bi_notes.md](power_bi_notes.md), and the figures to expect are in [expected_values.md](expected_values.md).

## 1. Open it

1. Start SQL Server Express. The database `uk_lagos` must exist (`python src/build_warehouse.py`).
2. Open `powerbi/uk_naira.pbip` in Power BI Desktop (built and checked with version 2.153, April 2026).
3. Press **Refresh now** in the yellow bar. The project files hold no data, so every page is empty until then.
4. If asked for a sign-in, choose **Windows** and **Use my current credentials**. If asked about an encrypted connection, accept: the server is this computer.

**Close other large programs before refreshing.** On this PC a refresh took from half a minute to more than two minutes, with under 1 GB of memory free. If a refresh stops with "insufficient system memory in resource pool", press **Refresh now** again.

To use another server, change the parameters `Server` and `Database` under **Transform data**.

**Buttons in Desktop need Ctrl + click.** In a published report a normal click works.

## 2. Pages

All pages are 1280 x 720. The header, page buttons, title, left panel, footer and provisional badge are in the same place on each. The "at most 8 visuals" limit counts charts, tables, cards and the map, not those shared parts, sliders or buttons.

| Page | Title | Visuals | Left panel |
|---|---|---|---|
| **1. Answer** | The headline sentence | Big 0, near misses as bars, what has to give, map, defaults used (5) | Big 0 and defaults used. **No sliders** |
| **2. Screener** | Areas passing at the chosen settings, and the closest | 4 cards, shortlist of 14 with gross and net yield side by side (5) | Home type, 7 sliders, reset |
| **3. Trade-offs** | How many markets have both yield and growth | Scatter, its name layer, 4 corner labels with counts, nearest the winners box (7) | Home type, 4 sliders, reset |
| **4. Naira lens** | 8.7×, of which 5.96× is the exchange rate | 4 cards, three of them as an equation, exchange-rate line, areas (6), and a grey Lagos note | Home type, region, authority |
| **5. Area deep dive** | Real price change for the area | Four figures in one visual, index lines, sales columns, table with flags, and the panel text (5) | Back, and one text: home type, region, yield needed, margin, cover, duty, settings in use, notes |
| **6. Trust & method** | How many checks pass and fail | 4 status tiles, 15 checks, data as of (6), credits | Defaults note, limits |
| **7. Area tooltip** | Pop-up, 320 x 230 | Area, home type, price, gross yield, net yield, real growth, status | None. Hidden page |

- **Page 1 never moves.** It reads the default results straight from SQL (`headline_default`, `near_miss_default`, `break_even_default`). The map uses the measures, but no slider reaches this page.
- **Near misses:** the page shows the closest 8 of 16.
- **Page 5 is a drillthrough page** and is not in the page buttons. Right-click an area on the map, the shortlist or the scatter, then **Drill through > Area deep dive**. It keeps the settings of the page you came from.
- **Winners, Yield traps, Growth plays and Avoid** are labels for the four corners of the chart. They sort areas by two screens and are not advice; the page says so.
- **The Trade-offs chart ignores budget and mortgage cover.** An area can be a Winner there and still fail the Screener.
- **Opened without an area,** the title of page 5 says "Open from the Screener: right-click an area, then Drill through", and only the settings and notes are shown. The page tab is hidden in the reading view and in a published report. Desktop still shows it, with a crossed-out eye, while you edit.
- **Drilling from the map** passes the area but no home type, so the yield and cash cards show "-" and say "needs one home type". From the shortlist and the scatter both are passed.
- **Provisional periods** are marked (p), and the badge on every page says what that covers.
- **Screener, when an area passes:** the second card changes from "Closest gap" to "Best margin", and the table says "Clears by". Both are measured against the net yield needed. That equals the threshold unless interest cover asks for more.
- **Clicking a row, a dot or a bar** does not change the titles, counts or other charts on the Screener, Trade-offs and Trust pages.
- **Titles are in two lines.** The first sentence is large and the rest is small below it, because the full sentence does not fit at 16pt.
- **Nearest the winners box** adds the points short on net yield to the points short on real growth. A shorter bar is nearer. It counts only areas within the £180,000 budget and with enough sales, so at the defaults it lists the same eight areas as the Answer page.
- **Pop-ups:** the scatter and the two bar charts show the pop-up page when you point at an area. The map shows a normal tooltip instead, because a pop-up page did not appear there. It gives the area, the home type with the best net yield and its result, that yield, the gross yield, the gap to 6% and real growth.
- **Gross yield** is ONS rent over the median price, before any costs. No slider moves it, and it is not a screen.
- **Sample settings** (hide below 100 sales, flag below 200) are on the Trust page, not in "Defaults used" on the Answer page.
- **Naira lens filters** move the title, the total, the price in pounds and the table. The exchange-rate part and the £180,000 card are the same for every area.
- **Names on the Trade-offs chart:** yield traps (the 10 highest), and the extremes of real growth for terraced homes, Manchester and Westminster. The list on the right names the nearest areas. All other dots are named when you point at them. Power BI cannot take scatter labels from a measure, so a second, label-only scatter sits behind the first.
- **Line names on the deep dive** are at the last point, with the value. Three helper measures (`Price, latest`, `Rent, latest`, `CPIH, latest`) hold them apart when lines end close together, so all three always show. Their heights and texts are six hidden calculated columns in `Area history`, worked out at refresh.

## 3. Model

- **Source:** 16 of the 27 `pbi` views, imported with Windows authentication. No other schema is read.
- **Rows:** `la_yield` is the largest, with 19,080. No single sales are imported.
- **Relationships:** 7, all one-to-many and single direction. Auto date/time is off.
- **154 measures**, all in `_Measures`, in one folder per page.
- **Sliders** are 7 `GENERATESERIES` tables linked to nothing. A measure reads each with `SELECTEDVALUE(..., default)`. Defaults, limits and steps come from [dashboard_settings.json](dashboard_settings.json).
- **From SQL, fixed:** median price, rent, gross yield, stamp duty, real growth, sample flags. **In DAX, moves with the sliders:** net yield, interest cover, cash needed, result, gap to pass.

| Slider | Default | Range | Step |
|---|---:|---|---:|
| Voids and management | 20% | 0-40% | 0.05 |
| New-let rent uplift | 0% | 0-10% | 0.01 |
| Net yield threshold | 6% | 2-12% | 0.01 |
| Flat service charge | £1,500 | £0-£6,000 | 100 |
| Budget | £180,000 | £50,000-£1,000,000 | 5,000 |
| Mortgage rate | 5.5% | 2-12% | 0.25 |
| Loan to value | 75% | 40-80% | 5 |

**Break-even values on the sliders:** a Power BI slider works properly with about 1,000 values, so voids moves in steps of 0.05. Type **18.4** for the first pass and **12** for five. The exact 18.41 and 12.01 are tested by the script.

**Gap to pass** is the extra net yield needed to meet both the yield and the cover screen. The net yield needed is the higher of the threshold and 1.25 x LTV x mortgage rate.

## 4. Map

| | |
|---|---|
| Boundaries | ONS, Local Authority Districts (May 2023) UK BUC (ultra-generalised) |
| Why this vintage | It has exactly our 318 codes for England and Wales: none missing, none extra |
| Source | ONS Open Geography Portal, service `Local_Authority_Districts_May_2023_UK_BUC_V2` |
| Steps | mapshaper 0.8.31: keep codes starting E or W, keep code and name, `-simplify 45% keep-shapes -clean`, TopoJSON with `quantization=20000` |
| Size | 0.1 MB |
| Licence | Open Government Licence v3.0. Source: Office for National Statistics. Contains OS data © Crown copyright and database right 2026 |

**Colour** is the gap between 6% and the best net yield of any single home type in the area, at the defaults:

| Colour | Meaning |
|---|---|
| Dark blue `#1D4F91` | Within 0.5pp, or above 6% with real growth. None is above 6% now |
| Mid blue `#6E9FD3` | 0.5 to 1pp short |
| Light blue `#D6E4F3` | More than 1pp short |
| Orange `#C2410C` | Yield trap: 6% or above, but real prices fell. Now County Durham, Middlesbrough, Newcastle upon Tyne and Sunderland |
| Grey `#E5E7EB` | No ONS rent: City of London, Isles of Scilly |

**Shape map** is still listed as a preview feature in this version of Desktop. The map draws without switching it on. The switch is only needed to add a new map by hand (File > Options > Preview features > Shape map visual).

## 5. Look

Colours, type sizes and spacing are in the report theme (`theme_uk_naira.json`) and at the top of `tools/pbip_report.py`. The script writes both, and the £₦ monogram.

- **One accent**, `#1D4F91`. Orange is only for yield traps. Status colours always come with an icon and the word.
- **Few shapes.** The header band, the left panel and the cards are the background and border of the visuals in them. The left panel of the deep dive is one text measure, `Area panel`, in the newer card visual, which keeps line breaks.
- **Bars behind table numbers** (deep dive only) use `#A9C1E0`, a light tint of the accent, so that the numbers stay readable. Provisional sales bars use the same tint.
- **Nothing is smaller than 9pt.** The tables on Answer and Trust use 9pt, not 10pt, to fit without scrolling.

## 6. Tests

| Check | Command |
|---|---|
| Measures against expected values and SQL (about 20 seconds) | `python tools/check_expected.py` |
| Project files: views, layout, credits, map | `python -m pytest tests/test_report.py` |

`check_expected.py` loads the model into a temporary copy of the engine that comes with Power BI Desktop and runs the real measures. It does not need Desktop to be open. It writes [expected_values.md](expected_values.md), including the figures for screenshots at the defaults and in two stressed states.

## 7. Change it

The files in `powerbi/` are written by a script. **Changes made in Desktop are lost the next time the script runs.**

1. Close Power BI Desktop. The script stops if it is open.
2. Edit `tools/pbip_model.py` (tables, measures) or `tools/pbip_report.py` (pages).
3. Run `python tools/gen_pbip.py`, then both checks above. The script stops if any visible text holds an asterisk, a semicolon or an em dash.

After changing `dashboard_settings.json`, run `python src/load_settings.py` first.

## 8. Known limits

- **Fixed text:** some titles hold figures that would need editing after new data: "0.12 to 0.71pp", "terraced homes", "₦306 to ₦1,822", "£180,000 in naira", the 318 and the map title.
- **Scatter names:** they are placed to stay clear of each other at the defaults for terraced homes. At other settings, names of areas that lie close together can touch.
- **Shortlist:** it shows the closest 14 within budget and with real growth, passing or not.
- **Speed:** measured on 26 December 2026 with the laptop on battery and its processor slowed to 1.9 of 2.6 GHz. Both versions were timed the same way: three "Refresh visuals" runs a page, median of the slowest visual. **Accepted in review:** DAX plus display is under 1 second on every page, even on this slowed laptop. The total also counts the time visuals wait for each other, and it is above 1 second on some pages.

  | Page | Visuals before | Visuals now | Slowest before | Slowest now |
  |---|---:|---:|---:|---:|
  | Answer | 19 | 15 | 1.11 s | 0.95 s |
  | Screener | 24 | 21 | 1.09 s | 0.97 to 0.98 s |
  | Trade-offs | 24 | 20 | 1.46 s | 1.10 to 1.27 s |
  | Naira lens | 23 | 19 | 0.88 s | 0.83 to 1.31 s |
  | Area deep dive | 28 | 12 | 1.79 s | 1.02 to 1.19 s |
  | Trust & method | 32 | 22 | 1.05 s | 0.85 s |

  Most of the time is visuals waiting for each other, not DAX. A range means that the page was timed twice.
- **Rows picked first:** the shortlist and the ranked bars use a "top N" filter (`Shortlist order`, `Nearest order`). Without it, Power BI works out every column for all 1,272 pairs of area and home type before it keeps the 14.
- **Rents:** ONS rents average all current tenancies and lag new-let rents. The new-let rent uplift slider lets you test that gap. The sources are in the [README](../README.md#limits).
- **No lender stress test.** A lender stress test (interest cover of 125% or 145% at a higher stressed rate) would only make the test stricter.
- **"2 to 34 areas"** and **"Four North East areas"** in the headline are fixed text. `check_expected.py` works out both and fails if they change.
- **Long names** in "Nearest the winners box" are cut after 21 letters. The pop-up shows them in full.
