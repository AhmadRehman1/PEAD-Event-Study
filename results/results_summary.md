_Generated 2026-12-17. Source: yfinance prices, yfinance earnings._

**Sample: 614 usable events (546 beats, 68 misses) across 40 companies** (of 40 in the universe), reactions from 2021-09-24 to 2026-08-20. A further 163 in-line reports (|surprise| <= 2%) were excluded by design.

**Table 1 - Post-announcement DRIFT (starts at the close of day 0; the headline result)**  
Average cumulative abnormal return from the day after the reaction. `***` p<0.01, `**` p<0.05, `*` p<0.10.

| Window | Beats: avg | t-stat | p | Misses: avg | t-stat | p | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|---|---|---|---|
| CAR[1,1] | +0.00% | 0.05 | 0.957 | -0.05% | -0.18 | 0.854 | +0.06% | 0.19 | 0.848 |
| CAR[1,5] | -0.05% | -0.30 | 0.763 | -0.06% | -0.10 | 0.921 | +0.01% | 0.02 | 0.985 |
| CAR[1,10] | +0.06% | 0.28 | 0.779 | -0.22% | -0.31 | 0.755 | +0.28% | 0.38 | 0.704 |
| CAR[1,20] | -0.13% | -0.44 | 0.660 | +0.35% | 0.37 | 0.712 | -0.48% | -0.49 | 0.626 |

**Table 2 - Full reaction window (includes the day-0 jump)**  
Shown for context: this mostly measures the immediate price reaction, which is NOT the anomaly.

| Window | Beats: avg | t-stat | p | Misses: avg | t-stat | p | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|---|---|---|---|
| CAR[0,1] | +0.79% | 2.81 | 0.005*** | -3.15% | -3.35 | 0.001*** | +3.94% | 4.01 | <0.001*** |
| CAR[0,5] | +0.74% | 2.32 | 0.021** | -3.16% | -2.73 | 0.008*** | +3.90% | 3.24 | 0.002*** |
| CAR[0,10] | +0.84% | 2.41 | 0.016** | -3.32% | -2.87 | 0.006*** | +4.17% | 3.44 | <0.001*** |
| CAR[0,20] | +0.65% | 1.54 | 0.123 | -2.75% | -2.02 | 0.048** | +3.40% | 2.38 | 0.020** |

**Table 3 - Continuous surprise regression (every classified event, not just beat/miss)**  
CAR[1,k] regressed on the surprise itself, clipped to +/-50% so a few near-zero-EPS quarters with huge percentage surprises don't dominate the line. A positive slope means bigger surprises are followed by more drift in the same direction.

| Window | n | n clipped | CAR per +10pp surprise | R-squared | p |
|---|---|---|---|---|---|
| CAR[1,5] | 777 | 12 | -0.11% | 0.001 | 0.335 |
| CAR[1,20] | 777 | 12 | -0.33% | 0.003 | 0.111 |

**Plain-English verdict (generated automatically from the numbers above)**

- Over the 20 trading days after the reaction, beats moved -0.13% versus the market-adjusted norm (t = -0.44, p = 0.660) - NOT statistically distinguishable from zero at the 5% level.
- Misses moved +0.35% (t = 0.37, p = 0.712) - NOT statistically distinguishable from zero at the 5% level.
- The beat-minus-miss gap was -0.48% (t = -0.49, p = 0.626), i.e. we cannot conclude the two groups drift differently at the 5% level.
- Robustness - clustering by earnings season (20 quarters): the 20-day gap is +0.17% (t = 0.15, p = 0.881) - not significant at 5%.
- Using the surprise size directly instead of the beat/miss split (Table 3, 777 events): a +10 percentage point larger surprise is followed by -0.33% of extra 20-day CAR (R-squared 0.003, p = 0.111) - not distinguishable from no relationship at the 5% level.

**Robustness checks** (20-day and 5-day drift, beat minus miss)

| Check | Variant | Window | n beats | n misses | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|---|---|
| abnormal-return definition | market model (beta-adjusted S&P 500) | car1_5 | 546 | 68 | +0.01% | 0.02 | 0.985 |
| abnormal-return definition | market model (beta-adjusted S&P 500) | car1_20 | 546 | 68 | -0.48% | -0.49 | 0.626 |
| abnormal-return definition | market-adjusted (stock minus S&P 500) | car1_5 | 546 | 68 | +0.09% | 0.13 | 0.894 |
| abnormal-return definition | market-adjusted (stock minus S&P 500) | car1_20 | 546 | 68 | -0.51% | -0.48 | 0.631 |
| abnormal-return definition | sector-adjusted (stock minus sector ETF) | car1_5 | 546 | 68 | +0.03% | 0.07 | 0.944 |
| abnormal-return definition | sector-adjusted (stock minus sector ETF) | car1_20 | 546 | 68 | -0.90% | -1.12 | 0.266 |
| beat/miss threshold | +/-2% | car1_20 | 546 | 68 | -0.48% | -0.49 | 0.626 |
| beat/miss threshold | +/-5% | car1_20 | 363 | 36 | -0.79% | -0.53 | 0.601 |
| beat/miss threshold | +/-10% | car1_20 | 196 | 26 | -1.02% | -0.76 | 0.455 |
| sub-period | first half (to/from 2024-04-16) | car1_20 | 272 | 44 | -1.09% | -1.02 | 0.313 |
| sub-period | second half (to/from 2024-04-16) | car1_20 | 274 | 24 | +0.56% | 0.28 | 0.782 |
| timing | only events with a known announcement time | car1_20 | 546 | 68 | -0.48% | -0.49 | 0.626 |

**Data audit** (how many events were removed, and why)

- raw earnings rows: 800
- dropped: missing estimate or actual (incl. future reports): 1
- dropped: |consensus EPS| < $0.20: 18
- dropped: fewer than 20 trading days of data after day 0: 4
- events kept for analysis (all labels): 777
