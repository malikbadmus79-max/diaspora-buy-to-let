# Expected values

Written by `python tools/check_expected.py`. Do not edit by hand. The script runs the real measures of the Power BI model, outside Power BI Desktop, and compares them with the values below and with SQL.

**Last run: 105 of 105 checks pass.**


## Defaults

| Check | Expected | Got | |
|---|---|---|---|
| Measures without an error | 0 | 0 | OK |
| Local authorities in the model | 318 | 318 | OK |
| Areas passing: Answer page (from SQL) | 0 | 0 | OK |
| Areas passing: Screener measure | 0 | 0 | OK |
| Areas passing with every slider placed on its default | 0 | 0 | OK |
| Closest miss | Mansfield, Terraced, 5.88% | Mansfield, Terraced, 5.88% | OK |
| Headline sentence is exactly as approved | True | True | OK |
| Screener title | No local authority passes at these settings. Closest: Mansfield terraced, 0.12pp short of the net yield needed | No local authority passes at these settings. Closest: Mansfield terraced, 0.12pp short of the net yield needed | OK |
| Areas with a colour on the map (two have no ONS rent) | 316 | 316 | OK |

## One setting at a time: areas passing

| Check | Expected | Got | |
|---|---|---|---|
| voids 18.41% | 1 | 1 | OK |
| voids 18.42% | 0 | 0 | OK |
| voids 12.01% | 5 | 5 | OK |
| voids 12.02% | 4 | 4 | OK |
| yield 5.88% | 1 | 1 | OK |
| yield 5.89% | 0 | 0 | OK |
| yield 5.45% | 5 | 5 | OK |
| yield 5.46% | 4 | 4 | OK |
| uplift 1.98% | 1 | 1 | OK |
| uplift 1.97% | 0 | 0 | OK |
| uplift 9.98% | 5 | 5 | OK |
| uplift 9.97% | 4 | 4 | OK |
| charge 182.40 | 1 | 1 | OK |
| charge 183 | 0 | 0 | OK |

## Rate and budget never help alone: areas passing

| Check | Expected | Got | |
|---|---|---|---|
| Mortgage rate slider at its lowest, 2% | 0 | 0 | OK |
| Budget slider at its highest, £1,000,000 | 0 | 0 | OK |
| Mortgage rate 0.01% | 0 | 0 | OK |
| Budget £100 million | 0 | 0 | OK |
| Both at once | 0 | 0 | OK |

## Two settings, and cheaper homes: areas passing

| Check | Expected | Got | |
|---|---|---|---|
| Voids 19% and new-let rent uplift 1% (sliders) | 1 | 1 | OK |
| Lower-quartile prices, rent cut by the same share | 2 | 2 | OK |
| Lower-quartile prices, average rent kept | 34 | 34 | OK |

## DAX equals SQL

| Check | Expected | Got | |
|---|---|---|---|
| Different rows out of 1,272: defaults | 0 | 0 | OK |
| Areas passing: defaults | 0 | 0 | OK |
| Faster shortlist result that differs from the full one, 93 rows: defaults | 0 | 0 | OK |
| The filter of the shortlist picks the rows ranked 1 to 14: defaults | [['E06000005', 3], ['E06000008', 3], ['E06000012', 3], ['E06000018', 3], ['E06000021', 3], ['E07000033', 3], ['E07000117', 3], ['E07000120', 3], ['E07000123', 3], ['E07000138', 3], ['E07000174', 3], ['E07000195', 3], ['E08000013', 3], ['E08000017', 3]] | [['E06000005', 3], ['E06000008', 3], ['E06000012', 3], ['E06000018', 3], ['E06000021', 3], ['E07000033', 3], ['E07000117', 3], ['E07000120', 3], ['E07000123', 3], ['E07000138', 3], ['E07000174', 3], ['E07000195', 3], ['E08000013', 3], ['E08000017', 3]] | OK |
| Different rows out of 1,272: voids and management 10, new-let rent uplift 5, net yield threshold 5, mortgage rate 4.25, budget 250,000 | 0 | 0 | OK |
| Areas passing: voids and management 10, new-let rent uplift 5, net yield threshold 5, mortgage rate 4.25, budget 250,000 | 96 | 96 | OK |
| Faster shortlist result that differs from the full one, 251 rows: voids and management 10, new-let rent uplift 5, net yield threshold 5, mortgage rate 4.25, budget 250,000 | 0 | 0 | OK |
| The filter of the shortlist picks the rows ranked 1 to 14: voids and management 10, new-let rent uplift 5, net yield threshold 5, mortgage rate 4.25, budget 250,000 | [['E06000005', 3], ['E06000008', 3], ['E06000012', 3], ['E06000018', 3], ['E06000021', 3], ['E07000033', 3], ['E07000117', 3], ['E07000120', 3], ['E07000123', 3], ['E07000138', 3], ['E07000174', 3], ['E07000195', 3], ['E08000013', 3], ['E08000035', 3]] | [['E06000005', 3], ['E06000008', 3], ['E06000012', 3], ['E06000018', 3], ['E06000021', 3], ['E07000033', 3], ['E07000117', 3], ['E07000120', 3], ['E07000123', 3], ['E07000138', 3], ['E07000174', 3], ['E07000195', 3], ['E08000013', 3], ['E08000035', 3]] | OK |
| Different rows out of 1,272: voids and management 25, flat service charge 800, loan to value 60, mortgage rate 7 | 0 | 0 | OK |
| Areas passing: voids and management 25, flat service charge 800, loan to value 60, mortgage rate 7 | 0 | 0 | OK |
| Faster shortlist result that differs from the full one, 93 rows: voids and management 25, flat service charge 800, loan to value 60, mortgage rate 7 | 0 | 0 | OK |
| The filter of the shortlist picks the rows ranked 1 to 14: voids and management 25, flat service charge 800, loan to value 60, mortgage rate 7 | [['E06000005', 3], ['E06000008', 3], ['E06000012', 3], ['E06000018', 3], ['E06000021', 3], ['E07000033', 3], ['E07000117', 3], ['E07000120', 3], ['E07000123', 3], ['E07000138', 3], ['E07000174', 3], ['E07000195', 3], ['E08000013', 3], ['E08000028', 4]] | [['E06000005', 3], ['E06000008', 3], ['E06000012', 3], ['E06000018', 3], ['E06000021', 3], ['E07000033', 3], ['E07000117', 3], ['E07000120', 3], ['E07000123', 3], ['E07000138', 3], ['E07000174', 3], ['E07000195', 3], ['E08000013', 3], ['E08000028', 4]] | OK |
| Different rows out of 1,272: voids and management 0, new-let rent uplift 10, net yield threshold 4, loan to value 80, mortgage rate 3, flat service charge 0, budget 1,000,000 | 0 | 0 | OK |
| Areas passing: voids and management 0, new-let rent uplift 10, net yield threshold 4, loan to value 80, mortgage rate 3, flat service charge 0, budget 1,000,000 | 240 | 240 | OK |
| Faster shortlist result that differs from the full one, 635 rows: voids and management 0, new-let rent uplift 10, net yield threshold 4, loan to value 80, mortgage rate 3, flat service charge 0, budget 1,000,000 | 0 | 0 | OK |
| The filter of the shortlist picks the rows ranked 1 to 14: voids and management 0, new-let rent uplift 10, net yield threshold 4, loan to value 80, mortgage rate 3, flat service charge 0, budget 1,000,000 | [['E06000012', 3], ['E06000020', 4], ['E06000021', 3], ['E06000032', 4], ['E06000061', 4], ['E07000117', 3], ['E07000123', 3], ['E07000174', 3], ['E08000002', 4], ['E08000008', 4], ['E08000009', 4], ['E08000028', 4], ['E08000031', 4], ['W06000022', 4]] | [['E06000012', 3], ['E06000020', 4], ['E06000021', 3], ['E06000032', 4], ['E06000061', 4], ['E07000117', 3], ['E07000123', 3], ['E07000174', 3], ['E08000002', 4], ['E08000008', 4], ['E08000009', 4], ['E08000028', 4], ['E08000031', 4], ['W06000022', 4]] | OK |
| Near misses where the measure differs from the SQL view | 0 | 0 | OK |
| Break-even shown: Voids and management | 18.41%, 12.01% | 18.41%, 12.01% | OK |
| Break-even shown: Net yield threshold | 5.88%, 5.45% | 5.88%, 5.45% | OK |
| Break-even shown: New-let rent uplift | 1.98%, 9.98% | 1.98%, 9.98% | OK |
| Break-even shown: rate and budget | No value | No value | OK |

## Round 1 changes

| Check | Expected | Got | |
|---|---|---|---|
| Settings text after drilling into Burnley terraced with voids 12% | Settings: voids and management 12%, net yield 6%, new-let rent uplift 0%, flat service charge £1,500 | Settings: voids and management 12%, net yield 6%, new-let rent uplift 0%, flat service charge £1,500 | OK |
| Deep dive without an area: message only | ['Open from the Screener: right-click an area, then Drill through', None, '', ' '] | ['Open from the Screener: right-click an area, then Drill through', None, '', ' '] | OK |
| Trade-offs title changes with the home type (3 types, 3 titles) | 3 | 3 | OK |
| Trade-offs title for flats names flats | True | True | OK |
| Names on the Trade-offs chart, Terraced | Blackpool, Boston, Burnley, County Durham, Mansfield, Middlesbrough, Newcastle upon Tyne, Salford, Stoke-on-Trent, Westminster | Blackpool, Boston, Burnley, County Durham, Mansfield, Middlesbrough, Newcastle upon Tyne, Salford, Stoke-on-Trent, Westminster | OK |
| Orange areas on the map | County Durham, Middlesbrough, Newcastle upon Tyne, Sunderland | County Durham, Middlesbrough, Newcastle upon Tyne, Sunderland | OK |
| All of them in the North East | {'North East'} | {'North East'} | OK |
| Screener card with 1 passing | +0.02pp | +0.02pp | OK |
| Naira multipliers with no filter equal SQL | [8.712375, 1.461538] | [8.712375, 1.461538] | OK |
| Naira title follows the filters | In naira, a typical terraced home in Burnley bought in June 2015 is worth 10.8× | In naira, a typical terraced home in Burnley bought in June 2015 is worth 10.8× | OK |
| Lagos note | Lagos asking prices range ₦94m to ₦1,658m. Not comparable with sold prices. | Lagos asking prices range ₦94m to ₦1,658m. Not comparable with sold prices. | OK |
| Data and measure texts with an asterisk, semicolon or em dash | 0 | 0 | OK |

## Round 2 changes

| Check | Expected | Got | |
|---|---|---|---|
| Areas in each map colour, against SQL | {'falling': 4, 'clear': 9, 'near': 29, 'low': 274, 'none': 2} | {'low': 274, 'near': 29, 'clear': 9, 'falling': 4, 'none': 2} | OK |
| Areas at 6% or above that are not orange, from SQL | 0 | 0 | OK |
| Names on the map | Yield traps: County Durham, Middlesbrough, Newcastle upon Tyne, Sunderland | Yield traps: County Durham, Middlesbrough, Newcastle upon Tyne, Sunderland | OK |
| Headline, then its second line, exactly as approved | On realistic costs, no median-priced home pairs a 6% net yield with real price growth / 318 local authorities, 2015 to Jun 2026. Four North East areas clear 6% but lost value in real terms. The closest with real growth is Mansfield terraced at 5.88%. Buying below the median brings back 2 to 34 areas. Use the Screener sliders to test each assumption. | On realistic costs, no median-priced home pairs a 6% net yield with real price growth / 318 local authorities, 2015 to Jun 2026. Four North East areas clear 6% but lost value in real terms. The closest with real growth is Mansfield terraced at 5.88%. Buying below the median brings back 2 to 34 areas. Use the Screener sliders to test each assumption. | OK |
| The four areas of the subtitle, from SQL: 6% or more, all with falling real prices, all in the North East | [4, True, True] | [4, True, True] | OK |
| The range in the headline equals the two lower-quartile runs | 2 to 34 areas | 2 to 34 areas | OK |
| Naira title: two lines equal the full sentence | In naira, a typical home bought in June 2015 is worth 8.7× as much, of which 5.96× is the exchange rate alone. Exchange-rate effect, not a real return | In naira, a typical home bought in June 2015 is worth 8.7× as much, of which 5.96× is the exchange rate alone. Exchange-rate effect, not a real return | OK |
| Screener title: two lines equal the full sentence | No local authority passes at these settings. Closest: Mansfield terraced, 0.12pp short of the net yield needed | No local authority passes at these settings. Closest: Mansfield terraced, 0.12pp short of the net yield needed | OK |
| Long Naira title breaks before the exchange rate, and keeps St. Helens whole | True | True | OK |
| The filter of the nearest eight gives the same areas as the full order | ['Mansfield', 'Burnley', 'Stoke-on-Trent', 'Preston', 'North East Lincolnshire', 'Lincoln', 'Newcastle-under-Lyme', 'Blackburn with Darwen'] | ['Mansfield', 'Burnley', 'Stoke-on-Trent', 'Preston', 'North East Lincolnshire', 'Lincoln', 'Newcastle-under-Lyme', 'Blackburn with Darwen'] | OK |
| Nearest the winners box, Terraced, against SQL | Mansfield 0.12, Burnley 0.14, Stoke-on-Trent 0.31, Preston 0.51, North East Lincolnshire 0.54, Lincoln 0.60, Newcastle-under-Lyme 0.67, Blackburn with Darwen 0.71 | Mansfield 0.12, Burnley 0.14, Stoke-on-Trent 0.31, Preston 0.51, North East Lincolnshire 0.54, Lincoln 0.60, Newcastle-under-Lyme 0.67, Blackburn with Darwen 0.71 | OK |
| Nearest the winners box, Terraced, is the same list as on the Answer page | ['Mansfield', 'Burnley', 'Stoke-on-Trent', 'Preston', 'North East Lincolnshire', 'Lincoln', 'Newcastle-under-Lyme', 'Blackburn with Darwen'] | ['Mansfield', 'Burnley', 'Stoke-on-Trent', 'Preston', 'North East Lincolnshire', 'Lincoln', 'Newcastle-under-Lyme', 'Blackburn with Darwen'] | OK |
| Status tiles | [7, 6, 1, 1] | [7, 6, 1, 1] | OK |
| Sales limits on the Trust page | ['Hide below (sales): 100', 'Flag below (sales): 200'] | ['Hide below (sales): 100', 'Flag below (sales): 200'] | OK |
| Tooltip, Burnley terraced | ['Burnley', 'Terraced', '£100,000', '7.32%', '5.86%', '+29.8%', '✕ Fails: yield'] | ['Burnley', 'Terraced', '£100,000', '7.32%', '5.86%', '+29.8%', '✕ Fails: yield'] | OK |
| Tooltip on the map uses the best home type, Middlesbrough | ['Middlesbrough', 'Terraced', '7.07%', '✕ Fails: growth'] | ['Middlesbrough', 'Terraced', '7.07%', '✕ Fails: growth'] | OK |
| Tooltip without a rent, City of London | ['City of London', 'No figure'] | ['City of London', 'No figure'] | OK |
| Line labels in Burnley: 2015, 2020 and the last point | [[None, None, None], [None, None, None], ['Price 182', 'Rent 142', 'CPIH 140']] | [[None, None, None], [None, None, None], ['Price 182', 'Rent 142', 'CPIH 140']] | OK |
| Names at the line ends keep their order and stay apart, in 1,272 area and home type pairs | 1272 | 1272 | OK |

## Round 4 changes

| Check | Expected | Got | |
|---|---|---|---|
| Gross yield, Mansfield terraced: SQL view, then DAX | 7.35% | 7.35% | OK |
| Gross yield, Mansfield terraced: rent over price from SQL, then DAX | 7.3546% | 7.3546% | OK |
| Gross yield, Burnley terraced: SQL view, then DAX | 7.32% | 7.32% | OK |
| Gross yield, Burnley terraced: rent over price from SQL, then DAX | 7.3220% | 7.3220% | OK |
| Gross yield, Leeds flats: SQL view, then DAX | 7.07% | 7.07% | OK |
| Gross yield, Leeds flats: rent over price from SQL, then DAX | 7.0747% | 7.0747% | OK |
| Gross yield, different rows out of 1,272 | 0 | 0 | OK |
| Gross yield does not move with voids, uplift or service charge | True | True | OK |
| Left panel of the deep dive, Burnley terraced with voids 12% | ['Home type: Terraced', 'Region: North West', '', 'Net yield needed: 6.00%', 'Clears by 0.44pp', 'Interest cover: 1.56 pass', 'Stamp duty, non-resident: £7,000'] | ['Home type: Terraced', 'Region: North West', '', 'Net yield needed: 6.00%', 'Clears by 0.44pp', 'Interest cover: 1.56 pass', 'Stamp duty, non-resident: £7,000'] | OK |
| The same figures in the measures of the Screener | ['Clears by 0.44pp', '1.56 pass', '£7,000'] | ['Clears by 0.44pp', '1.56 pass', '£7,000'] | OK |
| Deep dive without an area: the title is the message, and the panel starts with the settings | [True, 'Open from the Screener: right-click an area, then Drill through'] | [True, 'Open from the Screener: right-click an area, then Drill through'] | OK |
| Deep dive panel that differs from the Screener, out of 1,152 pairs: defaults | 0 | 0 | OK |
| Interest cover shown that differs from SQL: defaults | 0 | 0 | OK |
| Net yield needed: defaults | 6.000000% | 6.000000% | OK |
| Deep dive panel that differs from the Screener, out of 1,152 pairs: mortgage rate 6.75%, where cover asks for more than 6% | 0 | 0 | OK |
| Interest cover shown that differs from SQL: mortgage rate 6.75%, where cover asks for more than 6% | 0 | 0 | OK |
| Net yield needed: mortgage rate 6.75%, where cover asks for more than 6% | 6.328125% | 6.328125% | OK |
| Areas passing at mortgage rate 6.75%, against SQL | 0 | 0 | OK |

## Small samples

| Check | Expected | Got | |
|---|---|---|---|
| Home types under 100 sales (119) that still show a yield | 0 | 0 | OK |
| Home types with 100 to 199 sales that carry the flag | 101 | 101 | OK |

## Other pages

| Check | Expected | Got | |
|---|---|---|---|
| Naira title | In naira, a typical home bought in June 2015 is worth 8.7× as much, of which 5.96× is the exchange rate alone. Exchange-rate effect, not a real return | In naira, a typical home bought in June 2015 is worth 8.7× as much, of which 5.96× is the exchange rate alone. Exchange-rate effect, not a real return | OK |
| Trust title | All 15 checks run. 7 pass, 7 fail for a known or partly known reason, 1 still open | All 15 checks run. 7 pass, 7 fail for a known or partly known reason, 1 still open | OK |

## For the screenshots

Compare each screenshot with these figures. Press **Reset to defaults** between states.

### Defaults

- **Screener title:** No local authority passes at these settings. Closest: Mansfield terraced, 0.12pp short of the net yield needed
- **Top of the shortlist:** Mansfield terraced 5.88%; Burnley terraced 5.86%; Stoke-on-Trent terraced 5.69%; Preston terraced 5.49%; North East Lincolnshire terraced 5.46%; Lincoln terraced 5.40%
- **Trade-offs title, Terraced:** No terraced market combines a 6% net yield with real price growth. 186 grow without the yield, and 3 have the yield but falling real prices
- **Trade-offs corners, Terraced:** Winners: 0, Yield traps: 3, Growth plays: 186, Avoid: 127

### Stress A: Voids and management 19%, new-let rent uplift 1%

- **Screener title:** 1 of 318 local authorities passes at these settings, led by Mansfield terraced
- **Screener cards:** 1 passing, best margin +0.02pp, 77 failing only on yield or cover, net yield needed 6.00%
- **Top of the shortlist:** Mansfield terraced 6.02% (Pass, Clears by 0.02pp); Burnley terraced 5.99% (Fails: yield, 0.01pp); Stoke-on-Trent terraced 5.82% (Fails: yield, 0.18pp); Preston terraced 5.61% (Fails: yield, 0.39pp); North East Lincolnshire terraced 5.58% (Fails: yield, 0.42pp); Lincoln terraced 5.52% (Fails: yield, 0.48pp)
- **Trade-offs title, Terraced:** 1 terraced market combines a 6% net yield with real price growth. 185 grow without the yield, and 4 have the yield but falling real prices
- **Trade-offs corners, Terraced:** Winners: 1, Yield traps: 4, Growth plays: 185, Avoid: 126

### Stress B: Voids and management 12%

- **Screener title:** 5 of 318 local authorities pass at these settings, led by Mansfield terraced
- **Screener cards:** 5 passing, best margin +0.47pp, 73 failing only on yield or cover, net yield needed 6.00%
- **Top of the shortlist:** Mansfield terraced 6.47% (Pass, Clears by 0.47pp); Burnley terraced 6.44% (Pass, Clears by 0.44pp); Stoke-on-Trent terraced 6.26% (Pass, Clears by 0.26pp); Preston terraced 6.04% (Pass, Clears by 0.04pp); North East Lincolnshire terraced 6.00% (Pass, Clears by <0.01pp); Lincoln terraced 5.94% (Fails: yield, 0.06pp)
- **Trade-offs title, Terraced:** 5 terraced markets combine a 6% net yield with real price growth. 181 grow without the yield, and 8 have the yield but falling real prices
- **Trade-offs corners, Terraced:** Winners: 5, Yield traps: 8, Growth plays: 181, Avoid: 122

The Answer page must look the same in every state: it always shows the defaults.
