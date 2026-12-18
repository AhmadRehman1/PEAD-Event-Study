_Generated 2026-12-17. Data: core40, 5 years, yfinance; window ends 2026-09-23._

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
| abnormal-return definition | market model with alpha set to zero (stock minus beta x S&P 500) | car1_5 | 546 | 68 | +0.17% | 0.29 | 0.775 |
| abnormal-return definition | market model with alpha set to zero (stock minus beta x S&P 500) | car1_20 | 546 | 68 | +0.17% | 0.18 | 0.859 |
| beat/miss threshold | +/-2% | car1_20 | 546 | 68 | -0.48% | -0.49 | 0.626 |
| beat/miss threshold | +/-5% | car1_20 | 363 | 36 | -0.79% | -0.53 | 0.601 |
| beat/miss threshold | +/-10% | car1_20 | 196 | 26 | -1.02% | -0.76 | 0.455 |
| sub-period | first half (to/from 2024-04-16) | car1_20 | 272 | 44 | -1.09% | -1.02 | 0.313 |
| sub-period | second half (to/from 2024-04-16) | car1_20 | 274 | 24 | +0.56% | 0.28 | 0.782 |
| outliers | CARs winsorized at the 1st/99th percentile | car1_20 | 546 | 68 | -0.70% | -0.77 | 0.444 |
| outliers | alpha set to zero, winsorized at 1st/99th percentile | car1_20 | 546 | 68 | +0.00% | 0.00 | 0.997 |
| timing | only events with a known announcement time | car1_20 | 546 | 68 | -0.48% | -0.49 | 0.626 |

**Data audit** (how many events were removed, and why)

- raw earnings rows: 800
- dropped: missing estimate or actual (incl. future reports): 1
- dropped: |consensus EPS| < $0.20: 18
- dropped: fewer than 20 trading days of data after day 0: 4
- events kept for analysis (all labels): 777

**Table 4 - Surprise measures that don't depend on analyst consensus**  
Day-0 reaction = abnormal return on days -1 and 0 (the market's own verdict on the news). Seasonal SUE = change in EPS versus the same quarter a year earlier, divided by how much that change usually varies for the stock. Drift is still measured from day +1, so neither overlaps the drift window. Effects are the extra drift for a +5pp day-0 reaction and for +1 SUE. The clustered p-value allows for events in the same quarter sharing shocks and is the one to trust.

| Measure | Window | n | Effect | R-squared | p (simple) | p (clustered by quarter) | Smallest effect detectable (clustered) |
|---|---|---|---|---|---|---|---|
| Day-0 reaction (per +5pp) | CAR[1,5] | 777 | +0.43% | 0.020 | <0.001*** | 0.016** | 0.45% |
| Day-0 reaction (per +5pp) | CAR[1,20] | 777 | +0.73% | 0.016 | <0.001*** | 0.106 | 1.21% |
| Seasonal SUE (per +1) | CAR[1,5] | 777 | -0.08% | 0.001 | 0.287 | 0.222 | 0.18% |
| Seasonal SUE (per +1) | CAR[1,20] | 777 | -0.44% | 0.011 | 0.003*** | 0.011** | 0.44% |

| Bucket test, CAR[1,20] | n good news | n bad news | Good minus bad | t-stat | p |
|---|---|---|---|---|---|
| Day-0 reaction above +2% vs below -2% | 278 | 258 | +1.62% | 2.55 | 0.011** |
| SUE above +1 vs below -1 | 347 | 81 | -2.27% | -2.37 | 0.019** |

Day-0 reaction effect on CAR[1,20] (per +5pp) by year, and leaving out one company at a time (range +0.60% to +0.85%):

| Year | n | Effect | p |
|---|---|---|---|
| 2021 | 41 | -0.37% | 0.778 |
| 2022 | 153 | +0.58% | 0.173 |
| 2023 | 154 | +1.03% | 0.021** |
| 2024 | 158 | +1.00% | 0.007*** |
| 2025 | 159 | +0.47% | 0.382 |
| 2026 | 112 | +0.77% | 0.187 |

**Table 5 - Calendar-time long-short portfolio (could you trade it?)**  
Buy good-news stocks and short bad-news stocks at the close of day 0, hold to day +20, each position hedged with beta x SPY. One return per trading day, so overlapping events and shared market shocks are handled properly; t-stat uses Newey-West standard errors. Costs are per side on the stock trades. On days with fewer than 5 open positions the portfolio holds cash.

| Signal | Positions | Days invested | Ann. return (gross) | Sharpe (gross) | t-stat | Breakeven cost | Sharpe at 5bp | Sharpe at 10bp |
|---|---|---|---|---|---|---|---|---|
| EPS beat / miss | 614 | 63% | +6.79% | 1.00 | 2.32 | 16.9bp | 0.70 | 0.41 |
| Day-0 reaction (+/-2%) | 536 | 66% | +6.76% | 0.91 | 2.11 | 16.6bp | 0.64 | 0.36 |
| Seasonal SUE (+/-1) | 428 | 57% | -2.99% | -0.43 | -1.03 | n/a (loses before costs) | -0.67 | -0.91 |

How much do the portfolio results depend on the cash rule? Sharpe (t-stat) for different minimum numbers of open positions, with the share of days invested. If these swing around, the portfolio is too thin to draw conclusions from.

| Minimum positions | EPS beat / miss | Day-0 reaction (+/-2%) | Seasonal SUE (+/-1) |
|---|---|---|---|
| 1 | -0.20 (-0.44), 100% invested | 0.77 (1.78), 100% invested | -0.20 (-0.44), 99% invested |
| 3 | 0.21 (0.45), 89% invested | 1.02 (2.30), 93% invested | -0.22 (-0.51), 82% invested |
| 5 | 1.00 (2.32), 63% invested | 0.91 (2.11), 66% invested | -0.43 (-1.03), 57% invested |
| 10 | 0.40 (0.98), 39% invested | 1.05 (2.20), 35% invested | 0.32 (0.72), 29% invested |
| 20 | 0.42 (1.14), 20% invested | -0.14 (-0.41), 6% invested | -0.61 (-0.43), 29% invested |

**Statistical power.** With these sample sizes, the smallest 20-day beat-minus-miss gap the test would detect 80% of the time (at the 5% level) is 2.77%. Smaller effects could exist and go unnoticed.

**Table 6 - Multiple-testing check.** 40 tests in total; 6 have p < 0.05 before correction (about 2.0 would be expected by chance alone). After Holm correction 0 remain; after Benjamini-Hochberg 0 remain. Smallest five p-values:

| Test | p | Holm-adjusted p | BH q-value |
|---|---|---|---|
| Seasonal SUE regression CAR[1,20] (clustered) | 0.011 | 0.432 | 0.163 |
| Day-0 reaction buckets CAR[1,20] | 0.011 | 0.437 | 0.163 |
| Day-0 reaction regression CAR[1,5] (clustered) | 0.016 | 0.595 | 0.163 |
| Seasonal SUE buckets CAR[1,20] | 0.019 | 0.717 | 0.163 |
| Calendar-time portfolio: EPS beat / miss | 0.020 | 0.732 | 0.163 |

**Table 6b - Does the market model's alpha term change the answer?** The market model subtracts each stock's average extra return over the year before the event (alpha). Over a 20-day window that adds up, and good-news stocks have usually been doing well already, so it can manufacture a negative drift. Each row is a different definition of abnormal return; 20-day drift throughout.

| Abnormal return | Uses alpha | Beat minus miss | p | p (by quarter) | SUE > +1 minus SUE < -1 | p | Day-0 reaction effect (per +5pp) | p (clustered) |
|---|---|---|---|---|---|---|---|---|
| market model (beta-adjusted S&P 500) | yes | -0.48% | 0.626 | 0.881 | -2.27% | 0.019** | +0.73% | 0.106 |
| market-adjusted (stock minus S&P 500) | no | -0.51% | 0.631 | 0.812 | -0.72% | 0.488 | +0.76% | 0.107 |
| sector-adjusted (stock minus sector ETF) | no | -0.90% | 0.266 | 0.547 | -0.76% | 0.351 | +0.67% | 0.099* |
| market model with alpha set to zero (stock minus beta x S&P 500) | no | +0.17% | 0.859 | 0.400 | -0.61% | 0.525 | +0.79% | 0.081* |

**Table 7 - Is day 0 in the right place?** Average size of the abnormal return (ignoring sign) on each day. If the timing rule works, day 0 should stand out.

| Timing | n | day -2 | day -1 | day +0 | day +1 | day +2 | Peak |
|---|---|---|---|---|---|---|---|
| all events | 777 | 0.95% | 1.04% | 4.53% | 1.57% | 1.23% | day +0 |
| after close | 336 | 1.05% | 1.15% | 6.14% | 1.85% | 1.50% | day +0 |
| before open | 439 | 0.87% | 0.95% | 3.32% | 1.34% | 1.02% | day +0 |

**Table 8 - Year by year** (20-day drift, beat minus miss)

| Year | n beats | n misses | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|
| 2021 | 33 | 1 | too few misses | | |
| 2022 | 104 | 24 | -1.89% | -1.16 | 0.255 |
| 2023 | 109 | 14 | -0.26% | -0.16 | 0.878 |
| 2024 | 110 | 13 | -0.20% | -0.12 | 0.908 |
| 2025 | 108 | 12 | +2.57% | 0.73 | 0.481 |
| 2026 | 82 | 4 | +0.48% | 0.13 | 0.906 |
