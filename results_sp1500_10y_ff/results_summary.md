_Generated 2026-12-17. Data: sp1500, 10 years, yfinance; window ends 2026-12-15._

**Sample: 36007 usable events (27902 beats, 8105 misses) across 1378 companies** (of 1620 in the universe), reactions from 2016-12-15 to 2026-11-16. A further 6061 in-line reports (|surprise| <= 2%) were excluded by design.

**Table 1 - Post-announcement DRIFT (starts at the close of day 0; the headline result)**  
Average cumulative abnormal return from the day after the reaction. `***` p<0.01, `**` p<0.05, `*` p<0.10.

| Window | Beats: avg | t-stat | p | Misses: avg | t-stat | p | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|---|---|---|---|
| CAR[1,1] | -0.01% | -0.32 | 0.746 | +0.05% | 1.54 | 0.124 | -0.06% | -1.53 | 0.126 |
| CAR[1,5] | -0.08% | -2.70 | 0.007*** | +0.08% | 1.20 | 0.229 | -0.16% | -2.22 | 0.027** |
| CAR[1,10] | -0.18% | -4.50 | <0.001*** | +0.06% | 0.75 | 0.455 | -0.24% | -2.55 | 0.011** |
| CAR[1,20] | -0.21% | -3.97 | <0.001*** | +0.21% | 1.81 | 0.071* | -0.42% | -3.33 | <0.001*** |

**Table 2 - Full reaction window (includes the day-0 jump)**  
Shown for context: this mostly measures the immediate price reaction, which is NOT the anomaly.

| Window | Beats: avg | t-stat | p | Misses: avg | t-stat | p | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|---|---|---|---|
| CAR[0,1] | +1.41% | 31.29 | <0.001*** | -3.17% | -36.41 | <0.001*** | +4.58% | 46.73 | <0.001*** |
| CAR[0,5] | +1.34% | 26.27 | <0.001*** | -3.15% | -31.05 | <0.001*** | +4.48% | 39.54 | <0.001*** |
| CAR[0,10] | +1.24% | 21.80 | <0.001*** | -3.16% | -27.46 | <0.001*** | +4.40% | 34.29 | <0.001*** |
| CAR[0,20] | +1.20% | 17.62 | <0.001*** | -3.02% | -21.79 | <0.001*** | +4.22% | 27.34 | <0.001*** |

**Table 3 - Continuous surprise regression (every classified event, not just beat/miss)**  
CAR[1,k] regressed on the surprise itself, clipped to +/-50% so a few near-zero-EPS quarters with huge percentage surprises don't dominate the line. A positive slope means bigger surprises are followed by more drift in the same direction.

| Window | n | n clipped | CAR per +10pp surprise | R-squared | p |
|---|---|---|---|---|---|
| CAR[1,5] | 42068 | 3208 | -0.01% | 0.000 | 0.516 |
| CAR[1,20] | 42068 | 3208 | -0.05% | 0.000 | 0.038** |

**Plain-English verdict (generated automatically from the numbers above)**

- Over the 20 trading days after the reaction, beats moved -0.21% versus the market-adjusted norm (t = -3.97, p < 0.001) - statistically distinguishable from zero at the 5% level.
- Misses moved +0.21% (t = 1.81, p = 0.071) - NOT statistically distinguishable from zero at the 5% level.
- The beat-minus-miss gap was -0.42% (t = -3.33, p < 0.001), i.e. the gap is significant at the 5% level but in the opposite direction to PEAD (see Table 6b before reading anything into this).
- Robustness - clustering by earnings season (41 quarters): the 20-day gap is -0.33% (t = -1.29, p = 0.205) - not significant at 5%.
- Using the surprise size directly instead of the beat/miss split (Table 3, 42068 events): a +10 percentage point larger surprise is followed by -0.05% of extra 20-day CAR (R-squared 0.000, p = 0.038) - a real relationship at the 5% level.

**Robustness checks** (20-day and 5-day drift, beat minus miss)

| Check | Variant | Window | n beats | n misses | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|---|---|
| abnormal-return definition | market model (beta-adjusted S&P 500) | car1_5 | 27902 | 8105 | -0.16% | -2.22 | 0.027** |
| abnormal-return definition | market model (beta-adjusted S&P 500) | car1_20 | 27902 | 8105 | -0.42% | -3.33 | <0.001*** |
| abnormal-return definition | market-adjusted (stock minus S&P 500) | car1_5 | 27902 | 8105 | -0.02% | -0.21 | 0.831 |
| abnormal-return definition | market-adjusted (stock minus S&P 500) | car1_20 | 27902 | 8105 | +0.07% | 0.60 | 0.545 |
| abnormal-return definition | sector-adjusted (stock minus sector ETF) | car1_5 | 27841 | 8081 | -0.06% | -0.89 | 0.372 |
| abnormal-return definition | sector-adjusted (stock minus sector ETF) | car1_20 | 27841 | 8081 | -0.03% | -0.22 | 0.826 |
| abnormal-return definition | market model with alpha set to zero (stock minus beta x S&P 500) | car1_5 | 27902 | 8105 | -0.03% | -0.37 | 0.713 |
| abnormal-return definition | market model with alpha set to zero (stock minus beta x S&P 500) | car1_20 | 27902 | 8105 | +0.11% | 0.89 | 0.372 |
| abnormal-return definition | Fama-French 3 factors + momentum | car1_5 | 27144 | 7911 | -0.15% | -2.26 | 0.024** |
| abnormal-return definition | Fama-French 3 factors + momentum | car1_20 | 27144 | 7911 | -0.63% | -5.26 | <0.001*** |
| abnormal-return definition | Fama-French 4 factors with alpha set to zero | car1_5 | 27144 | 7911 | -0.05% | -0.80 | 0.421 |
| abnormal-return definition | Fama-French 4 factors with alpha set to zero | car1_20 | 27144 | 7911 | -0.24% | -2.09 | 0.037** |
| beat/miss threshold | +/-2% | car1_20 | 27902 | 8105 | -0.42% | -3.33 | <0.001*** |
| beat/miss threshold | +/-5% | car1_20 | 22068 | 6158 | -0.46% | -3.02 | 0.003*** |
| beat/miss threshold | +/-10% | car1_20 | 15338 | 4256 | -0.37% | -1.93 | 0.053* |
| sub-period | first half (to/from 2022-05-11) | car1_20 | 13945 | 4048 | -0.40% | -2.15 | 0.031** |
| sub-period | second half (to/from 2022-05-11) | car1_20 | 13957 | 4057 | -0.44% | -2.59 | 0.010*** |
| outliers | CARs winsorized at the 1st/99th percentile | car1_20 | 27902 | 8105 | -0.35% | -3.15 | 0.002*** |
| outliers | alpha set to zero, winsorized at 1st/99th percentile | car1_20 | 27902 | 8105 | +0.13% | 1.24 | 0.216 |
| timing | only events with a known announcement time | car1_20 | 27896 | 8103 | -0.42% | -3.34 | <0.001*** |

**Data audit** (how many events were removed, and why)

- dropped: stock not in the index on the announcement date: 2937
- raw earnings rows: 53236
- dropped: missing estimate or actual (incl. future reports): 331
- dropped: |consensus EPS| < $0.20: 7329
- dropped: fewer than 20 trading days of data after day 0: 109
- dropped: no price data for the stock: 2964
- dropped: too few valid days to estimate beta: 394
- dropped: suspect price data (daily move above +100% or below -90%, or price under $1): 41
- events kept for analysis (all labels): 42068

**Table 4 - Surprise measures that don't depend on analyst consensus**  
Day-0 reaction = abnormal return on days -1 and 0 (the market's own verdict on the news). Seasonal SUE = change in EPS versus the same quarter a year earlier, divided by how much that change usually varies for the stock. Drift is still measured from day +1, so neither overlaps the drift window. Effects are the extra drift for a +5pp day-0 reaction and for +1 SUE. The clustered p-value allows for events in the same quarter sharing shocks and is the one to trust.

| Measure | Window | n | Effect | R-squared | p (simple) | p (clustered by quarter) | Smallest effect detectable (clustered) |
|---|---|---|---|---|---|---|---|
| Day-0 reaction (per +5pp) | CAR[1,5] | 42068 | -0.07% | 0.000 | <0.001*** | 0.091* | 0.11% |
| Day-0 reaction (per +5pp) | CAR[1,20] | 42068 | +0.01% | 0.000 | 0.726 | 0.871 | 0.19% |
| Seasonal SUE (per +1) | CAR[1,5] | 40962 | -0.07% | 0.001 | <0.001*** | 0.046** | 0.09% |
| Seasonal SUE (per +1) | CAR[1,20] | 40962 | -0.34% | 0.004 | <0.001*** | 0.005*** | 0.32% |

| Bucket test, CAR[1,20] | n good news | n bad news | Good minus bad | t-stat | p |
|---|---|---|---|---|---|
| Day-0 reaction above +2% vs below -2% | 15354 | 14248 | +0.14% | 1.24 | 0.216 |
| SUE above +1 vs below -1 | 15063 | 4903 | -2.02% | -12.01 | <0.001*** |

Day-0 reaction effect on CAR[1,20] (per +5pp) by year, and leaving out one company at a time (range +0.01% to +0.02%):

| Year | n | Effect | p |
|---|---|---|---|
| 2016 | 19 | +0.76% | 0.518 |
| 2017 | 3467 | -0.02% | 0.843 |
| 2018 | 3716 | -0.14% | 0.117 |
| 2019 | 3857 | -0.05% | 0.562 |
| 2020 | 3804 | +0.09% | 0.601 |
| 2021 | 4147 | -0.01% | 0.905 |
| 2022 | 4398 | +0.36% | <0.001*** |
| 2023 | 4449 | -0.04% | 0.671 |
| 2024 | 4604 | +0.09% | 0.247 |
| 2025 | 4791 | -0.06% | 0.418 |
| 2026 | 4816 | -0.05% | 0.592 |

**Table 5 - Calendar-time long-short portfolio (could you trade it?)**  
Buy good-news stocks and short bad-news stocks at the close of day 0, hold to day +20, each position hedged with beta x SPY. One return per trading day, so overlapping events and shared market shocks are handled properly; t-stat uses Newey-West standard errors. Costs are per side on the stock trades. On days with fewer than 5 open positions the portfolio holds cash.

| Signal | Positions | Days invested | Ann. return (gross) | Sharpe (gross) | t-stat | Breakeven cost | Sharpe at 5bp | Sharpe at 10bp |
|---|---|---|---|---|---|---|---|---|
| EPS beat / miss | 36007 | 100% | -1.76% | -0.28 | -0.92 | n/a (loses before costs) | -0.73 | -1.18 |
| Day-0 reaction (+/-2%) | 29602 | 100% | -3.82% | -0.84 | -2.87 | n/a (loses before costs) | -1.45 | -2.06 |
| Seasonal SUE (+/-1) | 19966 | 100% | +0.13% | 0.02 | 0.05 | 0.2bp | -0.35 | -0.72 |

How much do the portfolio results depend on the cash rule? Sharpe (t-stat) for different minimum numbers of open positions, with the share of days invested. If these swing around, the portfolio is too thin to draw conclusions from.

| Minimum positions | EPS beat / miss | Day-0 reaction (+/-2%) | Seasonal SUE (+/-1) |
|---|---|---|---|
| 1 | -0.26 (-0.83), 100% invested | -0.79 (-2.68), 100% invested | 0.03 (0.08), 100% invested |
| 3 | -0.27 (-0.88), 100% invested | -0.83 (-2.82), 100% invested | 0.03 (0.10), 100% invested |
| 5 | -0.28 (-0.92), 100% invested | -0.84 (-2.87), 100% invested | 0.02 (0.05), 100% invested |
| 10 | -0.30 (-1.00), 100% invested | -0.83 (-2.83), 100% invested | 0.01 (0.05), 100% invested |
| 20 | -0.33 (-1.10), 100% invested | -0.87 (-2.95), 100% invested | -0.01 (-0.04), 91% invested |

**Statistical power.** With these sample sizes, the smallest 20-day beat-minus-miss gap the test would detect 80% of the time (at the 5% level) is 0.35%. Smaller effects could exist and go unnoticed.

**Table 6 - Multiple-testing check.** 44 tests in total; 22 have p < 0.05 before correction (about 2.2 would be expected by chance alone). After Holm correction 8 remain; after Benjamini-Hochberg 15 remain. Smallest five p-values:

| Test | p | Holm-adjusted p | BH q-value |
|---|---|---|---|
| Seasonal SUE buckets CAR[1,20] | <0.001 | <0.001 | <0.001 |
| Robustness: Fama-French 3 factors + momentum car1_20 | <0.001 | <0.001 | <0.001 |
| CAR[1,10] beats vs 0 | <0.001 | <0.001 | <0.001 |
| CAR[1,20] beats vs 0 | <0.001 | 0.003 | <0.001 |
| Robustness: only events with a known announcement time car1_20 | <0.001 | 0.033 | 0.005 |

**Table 6b - Does the market model's alpha term change the answer?** The market model subtracts each stock's average extra return over the year before the event (alpha). Over a 20-day window that adds up, and good-news stocks have usually been doing well already, so it can manufacture a negative drift. Each row is a different definition of abnormal return; 20-day drift throughout.

| Abnormal return | Uses alpha | Beat minus miss | p | p (by quarter) | SUE > +1 minus SUE < -1 | p | Day-0 reaction effect (per +5pp) | p (clustered) |
|---|---|---|---|---|---|---|---|---|
| market model (beta-adjusted S&P 500) | yes | -0.42% | <0.001*** | 0.205 | -2.02% | <0.001*** | +0.01% | 0.871 |
| market-adjusted (stock minus S&P 500) | no | +0.07% | 0.545 | 0.839 | -0.12% | 0.485 | -0.09% | 0.197 |
| sector-adjusted (stock minus sector ETF) | no | -0.03% | 0.826 | 0.926 | -0.10% | 0.502 | -0.05% | 0.467 |
| market model with alpha set to zero (stock minus beta x S&P 500) | no | +0.11% | 0.372 | 0.681 | +0.19% | 0.234 | -0.09% | 0.197 |
| Fama-French 3 factors + momentum | yes | -0.63% | <0.001*** | 0.037 | -1.68% | <0.001*** | -0.01% | 0.935 |
| Fama-French 4 factors with alpha set to zero | no | -0.24% | 0.037** | 0.659 | -0.11% | 0.461 | -0.06% | 0.414 |

**Table 7 - Is day 0 in the right place?** Average size of the abnormal return (ignoring sign) on each day. If the timing rule works, day 0 should stand out.

| Timing | n | day -2 | day -1 | day +0 | day +1 | day +2 | Peak |
|---|---|---|---|---|---|---|---|
| all events | 42068 | 1.31% | 1.40% | 4.98% | 2.02% | 1.60% | day +0 |
| after close | 21542 | 1.38% | 1.50% | 5.25% | 2.03% | 1.64% | day +0 |
| before open | 20194 | 1.23% | 1.29% | 4.73% | 2.00% | 1.56% | day +0 |
| during hours | 322 | 1.33% | 1.35% | 2.16% | 2.98% | 1.55% | day +1 |
| unknown (assumed after close) | 10 | 0.89% | 4.98% | 2.20% | 2.73% | 2.18% | day -1 |

**Table 8 - Year by year** (20-day drift, beat minus miss)

| Year | n beats | n misses | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|
| 2016 | 9 | 5 | +6.81% | 1.94 | 0.111 |
| 2017 | 2109 | 712 | +0.13% | 0.41 | 0.680 |
| 2018 | 2367 | 701 | -0.51% | -1.50 | 0.134 |
| 2019 | 2281 | 823 | -0.48% | -1.51 | 0.130 |
| 2020 | 2626 | 786 | -1.49% | -2.35 | 0.019** |
| 2021 | 3174 | 620 | +0.03% | 0.07 | 0.941 |
| 2022 | 2917 | 925 | -0.18% | -0.46 | 0.643 |
| 2023 | 2884 | 929 | -0.14% | -0.42 | 0.673 |
| 2024 | 2978 | 939 | -0.27% | -0.88 | 0.378 |
| 2025 | 3244 | 848 | -0.50% | -1.46 | 0.144 |
| 2026 | 3313 | 817 | -1.10% | -2.51 | 0.012** |

**Table 9 - By company size** (index membership at the time; 20-day drift, beat minus miss, market model)

| Group | n beats | n misses | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|
| large | 9973 | 2110 | -0.25% | -1.18 | 0.237 |
| mid | 7891 | 2285 | -0.67% | -2.92 | 0.004*** |
| small | 10038 | 3710 | -0.46% | -2.18 | 0.029** |

**Table 9b - By company size, alpha set to zero** (see Table 6b for why this matters)

| Group | n beats | n misses | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|
| large | 9973 | 2110 | +0.39% | 1.93 | 0.053* |
| mid | 7891 | 2285 | -0.11% | -0.50 | 0.615 |
| small | 10038 | 3710 | -0.01% | -0.07 | 0.947 |
