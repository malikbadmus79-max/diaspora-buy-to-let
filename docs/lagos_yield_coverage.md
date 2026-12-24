# Lagos yields: areas covered and sensitivity

Made by `src/lagos_yields.py`. Source: [Nigeria Property Centre](https://nigeriapropertycentre.com/market-trends/average-prices) monthly index, September-November 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Yields are calculated by this project from NPC's published asking prices and rents.

## Rule

A Lagos indicative gross yield is shown only when **both** the asking price and the asking rent have **100 or more listings in every snapshot month**, for flats or houses separately. NPC's "3-month figures" do not count.

**Nothing is imputed.** An area that misses the rule has no yield: no estimate, no borrowed figure from a neighbour, and no zero.

## Included: 12 areas

| Area | Flats | Houses |
|---|---|---|
| Ajah | 1, 2, 3 bed; all sizes | 2, 3, 4, 5 bed; all sizes |
| Gbagada | 3 bed; all sizes | all sizes only |
| Ibeju Lekki | all sizes only | all sizes only |
| Ikeja | 2, 3 bed; all sizes | 3, 4, 5 bed; all sizes |
| Ikoyi | 2, 3, 4 bed; all sizes | 3, 4, 5 bed; all sizes |
| Lekki | 1, 2, 3, 4 bed; all sizes | 2, 3, 4, 5 bed; all sizes |
| Magodo | all sizes only | 4 bed; all sizes |
| Maryland | all sizes only | all sizes only |
| Ogudu | - | all sizes only |
| Surulere | 2 bed; all sizes | - |
| Victoria Island (VI) | 1, 2, 3, 4 bed; all sizes | 4, 5 bed; all sizes |
| Yaba | all sizes only | - |

Lagos state is also shown, as the overall figure.

## Excluded: 29 areas

| Area | Why |
|---|---|
| Agbara-Igbesa | No flat or house rent published |
| Agege | Too few listings. Closest: flats, all sizes, with 34 in the weakest month and side |
| Alimosho | Too few listings. Closest: flats, all sizes, with 27 in the weakest month and side |
| Amuwo Odofin | Too few listings. Closest: flats, all sizes, with 29 in the weakest month and side |
| Apapa | No flat or house rent published |
| Ayobo | No flat or house rent published |
| Badagry | No flat or house rent published |
| Ejigbo | No flat or house figures published |
| Eko Atlantic City | Too few listings. Closest: flats, all sizes, with 92 in the weakest month and side |
| Epe | No flat or house rent published |
| Ibeju | No flat or house rent published |
| Idimu | No flat or house rent published |
| Ifako-Ijaiye | No flat or house size has both price and rent in all three months |
| Ikorodu | Too few listings. Closest: flats, all sizes, with 42 in the weakest month and side |
| Ikotun | No flat or house size has both price and rent in all three months |
| Ilupeju | Too few listings. Closest: flats, all sizes, with 27 in the weakest month and side |
| Ipaja | Too few listings. Closest: flats, all sizes, with 44 in the weakest month and side |
| Isheri | No flat or house rent published |
| Isheri North | Too few listings. Closest: houses, all sizes, with 54 in the weakest month and side |
| Isolo | Too few listings. Closest: flats, all sizes, with 35 in the weakest month and side |
| Ketu | Too few listings. Closest: flats, all sizes, with 28 in the weakest month and side |
| Kosofe | No flat or house size has both price and rent in all three months |
| Lagos Island | No flat or house figures published |
| Mushin | No flat or house price published |
| Ojo | No flat or house rent published |
| Ojodu | Too few listings. Closest: houses, all sizes, with 37 in the weakest month and side |
| Ojota | No flat or house figures published |
| Oshodi | No flat or house figures published |
| Shomolu | Too few listings. Closest: flats, all sizes, with 39 in the weakest month and side |

These areas can still have an asking price or rent, where that figure has 20 or more listings in every month.

## Sensitivity: November only against the three-month average

NPC rebuilt September and October from archived listings, so this tests whether those two months drive the yields. All 66 cells are in [lagos_yield_sensitivity.csv](lagos_yield_sensitivity.csv).

| Measure | Result |
|---|---:|
| Cells compared | 66 |
| Typical gap (median, ignoring direction) | 0.10 percentage points |
| Average gap, with direction | -0.04 |
| Cells within 0.25 points | 58 |
| Largest gap | 0.85 |
| Top-10 cells that are the same on both measures | 9 |

**Largest gaps**

| Cell | November only | Sep-Nov average | Gap |
|---|---:|---:|---:|
| Victoria Island (VI), houses, 5 bed | 5.24% | 6.10% | -0.85 |
| Magodo, houses, 4 bed | 4.39% | 3.94% | +0.45 |
| Victoria Island (VI), flats, 2 bed | 4.12% | 4.48% | -0.36 |
| Magodo, houses, all sizes | 3.81% | 3.49% | +0.32 |
| Lekki, flats, 4 bed | 4.89% | 5.20% | -0.32 |

**Lagos state**

| Cell | November only | Sep-Nov average | Gap |
|---|---:|---:|---:|
| Flats, 1 bed | 3.30% | 3.39% | -0.09 |
| Flats, 2 bed | 4.16% | 4.41% | -0.25 |
| Flats, 3 bed | 4.94% | 5.04% | -0.10 |
| Flats, 4 bed | 3.79% | 4.04% | -0.25 |
| Flats, all sizes | 3.65% | 3.81% | -0.16 |
| Houses, 2 bed | 5.65% | 5.74% | -0.10 |
| Houses, 3 bed | 6.46% | 6.50% | -0.04 |
| Houses, 4 bed | 6.21% | 6.13% | +0.09 |
| Houses, 5 bed | 6.15% | 6.16% | -0.01 |
| Houses, all sizes | 5.16% | 5.11% | +0.04 |
