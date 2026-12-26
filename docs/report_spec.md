# Report specification

The Power BI report in [powerbi/](../powerbi). Metric rules are in [power_bi_notes.md](power_bi_notes.md), and the figures to expect are in [expected_values.md](expected_values.md).

## 1. Open it

1. Start SQL Server Express. The database `uk_lagos` must exist (`python src/build_warehouse.py`).
2. Open `powerbi/uk_naira.pbip` in Power BI Desktop (built and checked with version 2.153, April 2026).
3. Press **Refresh now** in the yellow bar. The project files hold no data, so every page is empty until then.
4. If asked for a sign-in, choose **Windows** and **Use my current credentials**. If asked about an encrypted connection, accept: the server is this computer.

**Close other large programs before refreshing.** On this PC a refresh took from half a minute to a minute and a half, with under 1 GB of memory free.

To use another server, change the parameters `Server` and `Database` under **Transform data**.

**Buttons in Desktop need Ctrl + click.** In a published report a normal click works.

## 2. Pages

All pages are 1280 x 720. The header, page buttons, title, left panel, footer and provisional badge are in the same place on each. The "at most 8 visuals" limit counts charts, tables, cards and the map, not those shared parts, sliders or buttons.

| Page | Title | Visuals | Left panel |
|---|---|---|---|
| **1. Answer** | The headline sentence | Big 0, near misses, what has to give, map, defaults used (5) | Defaults used. **No sliders** |
| **2. Screener** | Areas passing at the chosen settings, and the closest | 4 cards, shortlist of 14 (5) | Home type, 7 sliders, reset |
| **3. Trade-offs** | How many markets have both yield and growth | Scatter, 4 corner labels with counts (5) | Home type, 4 sliders, reset |
| **4. Naira lens** | 8.7×, of which 5.96× is the exchange rate | 4 cards, exchange-rate line, areas, one Lagos card (7) | Home type, region, authority |
| **5. Area deep dive** | Real price change for the area | 4 cards, index lines, sales columns, table with flags (7) | Back, home type, settings in use |
| **6. Trust & method** | How many checks pass and fail | 15 checks, data as of, limits, credits (4) | Defaults note, how to read a status |

- **Page 1 never moves.** It reads the default results straight from SQL (`headline_default`, `near_miss_default`, `break_even_default`). The map uses the measures, but no slider reaches this page.
- **Near misses:** the page shows the closest 8 of 16.
- **Page 5 is a drillthrough page** and is not in the page buttons. Right-click an area on the map, the shortlist or the scatter, then **Drill through > Area deep dive**. It keeps the settings of the page you came from.
- **Winners, Yield traps, Growth plays and Avoid** are labels for the four corners of the chart. They sort areas by two screens and are not advice; the page says so.
- **Trade-offs ignores budget and mortgage cover.** An area can be a Winner there and still fail the Screener.
- **Provisional figures** are marked with * on the deep dive and named in the badge on every page.

## 3. Model

- **Source:** 16 of the 27 `pbi` views, imported with Windows authentication. No other schema is read.
- **Rows:** `la_yield` is the largest, with 19,080. No single sales are imported.
- **Relationships:** 7, all one-to-many and single direction. Auto date/time is off.
- **78 measures**, all in `_Measures`, in one folder per page.
- **Sliders** are 7 `GENERATESERIES` tables linked to nothing. A measure reads each with `SELECTEDVALUE(..., default)`. Defaults, limits and steps come from [dashboard_settings.json](dashboard_settings.json).
- **From SQL, fixed:** median price, rent, stamp duty, real growth, sample flags. **In DAX, moves with the sliders:** net yield, interest cover, cash needed, result, gap to pass.

| Slider | Default | Range | Step |
|---|---:|---|---:|
| Voids and management | 20% | 0-40% | 0.05 |
| Rent uplift | 0% | 0-10% | 0.01 |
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

**Colour** is the gap between 6% and the best net yield of any single home type in the area. It does not show whether prices grew. That is why the four areas that reach 6% (Middlesbrough, Newcastle upon Tyne, Sunderland and County Durham) are dark on the map but fail: real prices fell in all four. City of London and Isles of Scilly are grey, because ONS publishes no rent for them.

**Shape map** is still listed as a preview feature in this version of Desktop. The map draws without switching it on. The switch is only needed to add a new map by hand (File > Options > Preview features > Shape map visual).

## 5. Tests

| Check | Command |
|---|---|
| Measures against expected values and SQL (about 20 seconds) | `python tools/check_expected.py` |
| Project files: views, layout, credits, map | `python -m pytest tests/test_report.py` |

`check_expected.py` loads the model into a temporary copy of the engine that comes with Power BI Desktop and runs the real measures. It does not need Desktop to be open. It writes [expected_values.md](expected_values.md), including the figures for screenshots at the defaults and in two stressed states.

## 6. Change it

The files in `powerbi/` are written by a script. **Changes made in Desktop are lost the next time the script runs.**

1. Close Power BI Desktop. The script stops if it is open.
2. Edit `tools/pbip_model.py` (tables, measures) or `tools/pbip_report.py` (pages).
3. Run `python tools/gen_pbip.py`, then both checks above.

After changing `dashboard_settings.json`, run `python src/load_settings.py` first.

## 7. Known limits

- **Fixed text:** some chart titles hold figures that would need editing after new data: "0.12 to 0.71 points", "₦306 to ₦1,822", "£180,000 in naira", the 318, and the map title.
- **Scatter labels:** Power BI leaves out names that would overlap. Point at a dot to see its name.
- **Shortlist:** it shows the closest 14 within budget and with real growth, passing or not.
