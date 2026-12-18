_Generated 2026-12-17. Data: sp500, 10 years, yfinance; window ends 2026-12-15._

**Sample: 12083 usable events (9973 beats, 2110 misses) across 500 companies** (of 703 in the universe), reactions from 2016-12-16 to 2026-11-16. A further 2730 in-line reports (|surprise| <= 2%) were excluded by design.

**Table 1 - Post-announcement DRIFT (starts at the close of day 0; the headline result)**  
Average cumulative abnormal return from the day after the reaction. `***` p<0.01, `**` p<0.05, `*` p<0.10.

| Window | Beats: avg | t-stat | p | Misses: avg | t-stat | p | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|---|---|---|---|
| CAR[1,1] | -0.02% | -0.96 | 0.335 | -0.01% | -0.14 | 0.888 | -0.01% | -0.22 | 0.825 |
| CAR[1,5] | -0.05% | -1.28 | 0.201 | +0.07% | 0.67 | 0.505 | -0.12% | -1.09 | 0.274 |
| CAR[1,10] | -0.06% | -1.04 | 0.296 | +0.18% | 1.28 | 0.201 | -0.23% | -1.57 | 0.116 |
| CAR[1,20] | +0.01% | 0.10 | 0.919 | +0.26% | 1.30 | 0.193 | -0.25% | -1.18 | 0.237 |

**Table 2 - Full reaction window (includes the day-0 jump)**  
Shown for context: this mostly measures the immediate price reaction, which is NOT the anomaly.

| Window | Beats: avg | t-stat | p | Misses: avg | t-stat | p | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|---|---|---|---|
| CAR[0,1] | +0.78% | 13.10 | <0.001*** | -2.81% | -19.60 | <0.001*** | +3.59% | 23.12 | <0.001*** |
| CAR[0,5] | +0.75% | 11.00 | <0.001*** | -2.74% | -16.24 | <0.001*** | +3.48% | 19.18 | <0.001*** |
| CAR[0,10] | +0.74% | 9.63 | <0.001*** | -2.63% | -13.75 | <0.001*** | +3.37% | 16.36 | <0.001*** |
| CAR[0,20] | +0.81% | 8.58 | <0.001*** | -2.55% | -10.69 | <0.001*** | +3.35% | 13.10 | <0.001*** |

**Table 3 - Continuous surprise regression (every classified event, not just beat/miss)**  
CAR[1,k] regressed on the surprise itself, clipped to +/-50% so a few near-zero-EPS quarters with huge percentage surprises don't dominate the line. A positive slope means bigger surprises are followed by more drift in the same direction.

| Window | n | n clipped | CAR per +10pp surprise | R-squared | p |
|---|---|---|---|---|---|
| CAR[1,5] | 14813 | 654 | -0.00% | 0.000 | 0.997 |
| CAR[1,20] | 14813 | 654 | +0.04% | 0.000 | 0.323 |

**Plain-English verdict (generated automatically from the numbers above)**

- Over the 20 trading days after the reaction, beats moved +0.01% versus the market-adjusted norm (t = 0.10, p = 0.919) - NOT statistically distinguishable from zero at the 5% level.
- Misses moved +0.26% (t = 1.30, p = 0.193) - NOT statistically distinguishable from zero at the 5% level.
- The beat-minus-miss gap was -0.25% (t = -1.18, p = 0.237), i.e. we cannot conclude the two groups drift differently at the 5% level.
- Robustness - clustering by earnings season (41 quarters): the 20-day gap is -0.06% (t = -0.21, p = 0.831) - not significant at 5%.
- Using the surprise size directly instead of the beat/miss split (Table 3, 14813 events): a +10 percentage point larger surprise is followed by +0.04% of extra 20-day CAR (R-squared 0.000, p = 0.323) - not distinguishable from no relationship at the 5% level.

**Robustness checks** (20-day and 5-day drift, beat minus miss)

| Check | Variant | Window | n beats | n misses | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|---|---|
| abnormal-return definition | market model (beta-adjusted S&P 500) | car1_5 | 9973 | 2110 | -0.12% | -1.09 | 0.274 |
| abnormal-return definition | market model (beta-adjusted S&P 500) | car1_20 | 9973 | 2110 | -0.25% | -1.18 | 0.237 |
| abnormal-return definition | market-adjusted (stock minus S&P 500) | car1_5 | 9973 | 2110 | -0.00% | -0.03 | 0.977 |
| abnormal-return definition | market-adjusted (stock minus S&P 500) | car1_20 | 9973 | 2110 | +0.29% | 1.43 | 0.152 |
| abnormal-return definition | sector-adjusted (stock minus sector ETF) | car1_5 | 9941 | 2104 | -0.00% | -0.02 | 0.986 |
| abnormal-return definition | sector-adjusted (stock minus sector ETF) | car1_20 | 9941 | 2104 | +0.22% | 1.15 | 0.252 |
| abnormal-return definition | market model with alpha set to zero (stock minus beta x S&P 500) | car1_5 | 9973 | 2110 | +0.04% | 0.38 | 0.705 |
| abnormal-return definition | market model with alpha set to zero (stock minus beta x S&P 500) | car1_20 | 9973 | 2110 | +0.39% | 1.93 | 0.053* |
| abnormal-return definition | Fama-French 3 factors + momentum | car1_5 | 9712 | 2072 | -0.00% | -0.01 | 0.992 |
| abnormal-return definition | Fama-French 3 factors + momentum | car1_20 | 9712 | 2072 | -0.16% | -0.78 | 0.433 |
| abnormal-return definition | Fama-French 4 factors with alpha set to zero | car1_5 | 9712 | 2072 | +0.12% | 1.25 | 0.213 |
| abnormal-return definition | Fama-French 4 factors with alpha set to zero | car1_20 | 9712 | 2072 | +0.34% | 1.74 | 0.081* |
| beat/miss threshold | +/-2% | car1_20 | 9973 | 2110 | -0.25% | -1.18 | 0.237 |
| beat/miss threshold | +/-5% | car1_20 | 7291 | 1467 | -0.20% | -0.73 | 0.465 |
| beat/miss threshold | +/-10% | car1_20 | 4433 | 955 | -0.01% | -0.02 | 0.983 |
| sub-period | first half (to/from 2022-04-27) | car1_20 | 4951 | 1082 | -0.43% | -1.34 | 0.181 |
| sub-period | second half (to/from 2022-04-27) | car1_20 | 5022 | 1028 | -0.06% | -0.21 | 0.832 |
| outliers | CARs winsorized at the 1st/99th percentile | car1_20 | 9973 | 2110 | -0.27% | -1.48 | 0.139 |
| outliers | alpha set to zero, winsorized at 1st/99th percentile | car1_20 | 9973 | 2110 | +0.29% | 1.71 | 0.087* |
| timing | only events with a known announcement time | car1_20 | 9970 | 2109 | -0.25% | -1.18 | 0.238 |

**Data audit** (how many events were removed, and why)

- dropped: stock not in the index on the announcement date: 4597
- raw earnings rows: 18892
- dropped: missing estimate or actual (incl. future reports): 48
- dropped: |consensus EPS| < $0.20: 1041
- dropped: fewer than 20 trading days of data after day 0: 43
- dropped: no price data for the stock: 2829
- dropped: too few valid days to estimate beta: 116
- dropped: suspect price data (daily move above +100% or below -90%, or price under $1): 2
- events kept for analysis (all labels): 14813

**Table 4 - Surprise measures that don't depend on analyst consensus**  
Day-0 reaction = abnormal return on days -1 and 0 (the market's own verdict on the news). Seasonal SUE = change in EPS versus the same quarter a year earlier, divided by how much that change usually varies for the stock. Drift is still measured from day +1, so neither overlaps the drift window. Effects are the extra drift for a +5pp day-0 reaction and for +1 SUE. The clustered p-value allows for events in the same quarter sharing shocks and is the one to trust.

| Measure | Window | n | Effect | R-squared | p (simple) | p (clustered by quarter) | Smallest effect detectable (clustered) |
|---|---|---|---|---|---|---|---|
| Day-0 reaction (per +5pp) | CAR[1,5] | 14813 | -0.02% | 0.000 | 0.475 | 0.680 | 0.14% |
| Day-0 reaction (per +5pp) | CAR[1,20] | 14813 | +0.12% | 0.000 | 0.031** | 0.180 | 0.24% |
| Seasonal SUE (per +1) | CAR[1,5] | 14670 | -0.05% | 0.000 | 0.008*** | 0.084* | 0.08% |
| Seasonal SUE (per +1) | CAR[1,20] | 14670 | -0.29% | 0.004 | <0.001*** | 0.023** | 0.34% |

| Bucket test, CAR[1,20] | n good news | n bad news | Good minus bad | t-stat | p |
|---|---|---|---|---|---|
| Day-0 reaction above +2% vs below -2% | 5008 | 4894 | +0.23% | 1.43 | 0.153 |
| SUE above +1 vs below -1 | 5953 | 1611 | -1.92% | -7.84 | <0.001*** |

Day-0 reaction effect on CAR[1,20] (per +5pp) by year, and leaving out one company at a time (range +0.09% to +0.13%):

| Year | n | Effect | p |
|---|---|---|---|
| 2016 | 11 | -0.63% | 0.548 |
| 2017 | 1278 | +0.14% | 0.374 |
| 2018 | 1354 | -0.22% | 0.132 |
| 2019 | 1394 | +0.45% | 0.002*** |
| 2020 | 1400 | +0.00% | 0.994 |
| 2021 | 1482 | +0.08% | 0.697 |
| 2022 | 1531 | +0.05% | 0.745 |
| 2023 | 1558 | +0.38% | 0.008*** |
| 2024 | 1588 | +0.34% | 0.006*** |
| 2025 | 1617 | -0.10% | 0.463 |
| 2026 | 1600 | +0.09% | 0.578 |

**Table 5 - Calendar-time long-short portfolio (could you trade it?)**  
Buy good-news stocks and short bad-news stocks at the close of day 0, hold to day +20, each position hedged with beta x SPY. One return per trading day, so overlapping events and shared market shocks are handled properly; t-stat uses Newey-West standard errors. Costs are per side on the stock trades. On days with fewer than 5 open positions the portfolio holds cash.

| Signal | Positions | Days invested | Ann. return (gross) | Sharpe (gross) | t-stat | Breakeven cost | Sharpe at 5bp | Sharpe at 10bp |
|---|---|---|---|---|---|---|---|---|
| EPS beat / miss | 12083 | 100% | +2.76% | 0.43 | 1.40 | 4.9bp | -0.01 | -0.45 |
| Day-0 reaction (+/-2%) | 9902 | 100% | -2.03% | -0.34 | -1.24 | n/a (loses before costs) | -0.80 | -1.26 |
| Seasonal SUE (+/-1) | 7564 | 100% | +2.28% | 0.29 | 0.99 | 4.1bp | -0.07 | -0.42 |

How much do the portfolio results depend on the cash rule? Sharpe (t-stat) for different minimum numbers of open positions, with the share of days invested. If these swing around, the portfolio is too thin to draw conclusions from.

| Minimum positions | EPS beat / miss | Day-0 reaction (+/-2%) | Seasonal SUE (+/-1) |
|---|---|---|---|
| 1 | 0.49 (1.57), 100% invested | -0.35 (-1.27), 100% invested | 0.31 (1.05), 100% invested |
| 3 | 0.45 (1.44), 100% invested | -0.37 (-1.33), 100% invested | 0.34 (1.14), 100% invested |
| 5 | 0.43 (1.40), 100% invested | -0.34 (-1.24), 100% invested | 0.29 (0.99), 100% invested |
| 10 | 0.37 (1.22), 99% invested | -0.26 (-0.93), 96% invested | 0.15 (0.48), 85% invested |
| 20 | 0.45 (1.38), 75% invested | -0.10 (-0.36), 72% invested | 0.24 (0.77), 61% invested |

**Statistical power.** With these sample sizes, the smallest 20-day beat-minus-miss gap the test would detect 80% of the time (at the 5% level) is 0.59%. Smaller effects could exist and go unnoticed.

**Table 6 - Multiple-testing check.** 44 tests in total; 2 have p < 0.05 before correction (about 2.2 would be expected by chance alone). After Holm correction 1 remain; after Benjamini-Hochberg 1 remain. Smallest five p-values:

| Test | p | Holm-adjusted p | BH q-value |
|---|---|---|---|
| Seasonal SUE buckets CAR[1,20] | <0.001 | <0.001 | <0.001 |
| Seasonal SUE regression CAR[1,20] (clustered) | 0.023 | 1.000 | 0.477 |
| Robustness: market model with alpha set to zero (stock minus beta x S&P 500) car1_20 | 0.053 | 1.000 | 0.477 |
| Robustness: Fama-French 4 factors with alpha set to zero car1_20 | 0.081 | 1.000 | 0.477 |
| Seasonal SUE regression CAR[1,5] (clustered) | 0.084 | 1.000 | 0.477 |

**Table 6b - Does the market model's alpha term change the answer?** The market model subtracts each stock's average extra return over the year before the event (alpha). Over a 20-day window that adds up, and good-news stocks have usually been doing well already, so it can manufacture a negative drift. Each row is a different definition of abnormal return; 20-day drift throughout.

| Abnormal return | Uses alpha | Beat minus miss | p | p (by quarter) | SUE > +1 minus SUE < -1 | p | Day-0 reaction effect (per +5pp) | p (clustered) |
|---|---|---|---|---|---|---|---|---|
| market model (beta-adjusted S&P 500) | yes | -0.25% | 0.237 | 0.831 | -1.92% | <0.001*** | +0.12% | 0.180 |
| market-adjusted (stock minus S&P 500) | no | +0.29% | 0.152 | 0.065 | -0.29% | 0.241 | +0.00% | 0.972 |
| sector-adjusted (stock minus sector ETF) | no | +0.22% | 0.252 | 0.142 | -0.20% | 0.370 | +0.05% | 0.598 |
| market model with alpha set to zero (stock minus beta x S&P 500) | no | +0.39% | 0.053* | 0.026 | -0.01% | 0.973 | +0.03% | 0.716 |
| Fama-French 3 factors + momentum | yes | -0.16% | 0.433 | 0.853 | -1.42% | <0.001*** | +0.11% | 0.210 |
| Fama-French 4 factors with alpha set to zero | no | +0.34% | 0.081* | 0.006 | +0.01% | 0.952 | +0.06% | 0.482 |

**Table 7 - Is day 0 in the right place?** Average size of the abnormal return (ignoring sign) on each day. If the timing rule works, day 0 should stand out.

| Timing | n | day -2 | day -1 | day +0 | day +1 | day +2 | Peak |
|---|---|---|---|---|---|---|---|
| all events | 14813 | 1.06% | 1.15% | 4.16% | 1.60% | 1.30% | day +0 |
| after close | 5849 | 1.12% | 1.25% | 4.57% | 1.62% | 1.37% | day +0 |
| before open | 8866 | 1.02% | 1.08% | 3.91% | 1.58% | 1.26% | day +0 |
| during hours | 93 | 1.25% | 1.32% | 2.10% | 2.35% | 1.36% | day +1 |
| unknown (assumed after close) | 5 | 0.82% | 5.59% | 2.69% | 3.33% | 1.90% | day -1 |

**Table 8 - Year by year** (20-day drift, beat minus miss)

| Year | n beats | n misses | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|
| 2016 | 7 | 2 | too few misses | | |
| 2017 | 792 | 189 | +0.74% | 1.35 | 0.179 |
| 2018 | 890 | 175 | -0.18% | -0.32 | 0.746 |
| 2019 | 831 | 222 | +0.31% | 0.68 | 0.494 |
| 2020 | 981 | 243 | -1.74% | -1.62 | 0.106 |
| 2021 | 1141 | 172 | -0.78% | -1.02 | 0.309 |
| 2022 | 998 | 272 | -0.33% | -0.62 | 0.539 |
| 2023 | 1041 | 233 | -0.05% | -0.12 | 0.908 |
| 2024 | 1039 | 237 | +0.04% | 0.08 | 0.935 |
| 2025 | 1105 | 201 | +0.86% | 1.40 | 0.162 |
| 2026 | 1148 | 164 | -1.54% | -1.87 | 0.063* |
