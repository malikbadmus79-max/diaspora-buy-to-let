# Expected values

Written by `python tools/check_expected.py`. Do not edit by hand. The script runs the real measures of the Power BI model, outside Power BI Desktop, and compares them with the values below and with SQL.

**Last run: 48 of 48 checks pass.**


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
| Voids 19% and rent uplift 1% (sliders) | 1 | 1 | OK |
| Lower-quartile prices, rent cut by the same share | 2 | 2 | OK |
| Lower-quartile prices, average rent kept | 34 | 34 | OK |

## DAX equals SQL

| Check | Expected | Got | |
|---|---|---|---|
| Different rows out of 1,272: defaults | 0 | 0 | OK |
| Areas passing: defaults | 0 | 0 | OK |
| Different rows out of 1,272: voids and management 10, rent uplift 5, net yield threshold 5, mortgage rate 4.25, budget 250,000 | 0 | 0 | OK |
| Areas passing: voids and management 10, rent uplift 5, net yield threshold 5, mortgage rate 4.25, budget 250,000 | 96 | 96 | OK |
| Different rows out of 1,272: voids and management 25, flat service charge 800, loan to value 60, mortgage rate 7 | 0 | 0 | OK |
| Areas passing: voids and management 25, flat service charge 800, loan to value 60, mortgage rate 7 | 0 | 0 | OK |
| Different rows out of 1,272: voids and management 0, rent uplift 10, net yield threshold 4, loan to value 80, mortgage rate 3, flat service charge 0, budget 1,000,000 | 0 | 0 | OK |
| Areas passing: voids and management 0, rent uplift 10, net yield threshold 4, loan to value 80, mortgage rate 3, flat service charge 0, budget 1,000,000 | 240 | 240 | OK |
| Near misses where the measure differs from the SQL view | 0 | 0 | OK |
| Break-even shown: Voids and management | 18.41%, 12.01% | 18.41%, 12.01% | OK |
| Break-even shown: Net yield threshold | 5.88%, 5.45% | 5.88%, 5.45% | OK |
| Break-even shown: Rent uplift | 1.98%, 9.98% | 1.98%, 9.98% | OK |
| Break-even shown: rate and budget | No value is enough | No value is enough | OK |

## Small samples

| Check | Expected | Got | |
|---|---|---|---|
| Home types under 100 sales (119) that still show a yield | 0 | 0 | OK |
| Home types with 100 to 199 sales that carry the flag | 101 | 101 | OK |

## Other pages

| Check | Expected | Got | |
|---|---|---|---|
| Naira title | In naira, a typical home bought in June 2015 is worth 8.7× as much, of which 5.96× is the exchange rate alone. Exchange-rate effect, not a real return | In naira, a typical home bought in June 2015 is worth 8.7× as much, of which 5.96× is the exchange rate alone. Exchange-rate effect, not a real return | OK |
| Trust title | 7 of 15 checks against official figures pass, 6 fail for a known reason, 1 is partly explained and 1 is not explained | 7 of 15 checks against official figures pass, 6 fail for a known reason, 1 is partly explained and 1 is not explained | OK |

## For the screenshots

Compare each screenshot with these figures. Press **Reset to defaults** between states.

### Defaults

- **Screener title:** No local authority passes at these settings. Closest: Mansfield terraced, 0.12pp short of the net yield needed
- **Top of the shortlist:** Mansfield terraced 5.88%; Burnley terraced 5.86%; Stoke-on-Trent terraced 5.69%; Preston terraced 5.49%; North East Lincolnshire terraced 5.46%; Lincoln terraced 5.40%
- **Trade-offs title, Terraced:** No terraced market combines a 6% net yield with real price growth. 186 grow without the yield, and 3 have the yield but falling real prices
- **Trade-offs corners, Terraced:** Winners: 0, Yield traps: 3, Growth plays: 186, Avoid: 127

### Stress A: Voids and management 19%, rent uplift 1%

- **Screener title:** 1 of 318 local authorities passes at these settings, led by Mansfield terraced
- **Screener cards:** 1 passing, closest gap 0.00pp, 77 failing only on yield or cover, net yield needed 6.00%
- **Top of the shortlist:** Mansfield terraced 6.02% (Pass); Burnley terraced 5.99% (Fails: yield); Stoke-on-Trent terraced 5.82% (Fails: yield); Preston terraced 5.61% (Fails: yield); North East Lincolnshire terraced 5.58% (Fails: yield); Lincoln terraced 5.52% (Fails: yield)
- **Trade-offs title, Terraced:** 1 terraced market combines a 6% net yield with real price growth. 185 grow without the yield, and 4 have the yield but falling real prices
- **Trade-offs corners, Terraced:** Winners: 1, Yield traps: 4, Growth plays: 185, Avoid: 126

### Stress B: Voids and management 12%

- **Screener title:** 5 of 318 local authorities pass at these settings, led by Mansfield terraced
- **Screener cards:** 5 passing, closest gap 0.00pp, 73 failing only on yield or cover, net yield needed 6.00%
- **Top of the shortlist:** Mansfield terraced 6.47% (Pass); Burnley terraced 6.44% (Pass); Stoke-on-Trent terraced 6.26% (Pass); Preston terraced 6.04% (Pass); North East Lincolnshire terraced 6.00% (Pass); Lincoln terraced 5.94% (Fails: yield)
- **Trade-offs title, Terraced:** 5 terraced markets combine a 6% net yield with real price growth. 181 grow without the yield, and 8 have the yield but falling real prices
- **Trade-offs corners, Terraced:** Winners: 5, Yield traps: 8, Growth plays: 181, Avoid: 122

The Answer page must look the same in every state: it always shows the defaults.
