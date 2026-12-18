# Post-Earnings Announcement Drift (PEAD) Event Study

When a company beats analyst earnings expectations, does its stock keep rising in the weeks afterwards? And does it keep falling after a miss? If so, the market isn't fully pricing in the news on day one. I test this in Python on three samples: a pilot of 40 large US stocks over five years, then every S&P 500 member over ten years, then the full S&P 1500 (large, mid and small caps) over ten years.

**Result:** across 36,007 earnings reports from 1,378 S&P 1500 companies (2016-2026), I find no post-earnings drift. Stocks react strongly on the day (beats beat misses by 4.6 percentage points), but over the next 20 trading days the beat-minus-miss gap is between -0.24% and +0.11% depending on how a "normal" return is defined, and none of those is significant once events in the same quarter are allowed to move together. The sample is big enough to pick up a 20-day gap of about 0.35%, so if PEAD still exists in these stocks it is smaller than that. A long-short strategy built on it loses money before costs.

The most useful thing I learned along the way: the textbook market model, which subtracts each stock's average return over the previous year, creates a significant *negative* drift over 20-day windows (-0.42%, p < 0.001). It's an artifact, and it disappears when that term is removed. See [What the alpha term does](#what-the-alpha-term-does).

The effect is well known in the academic literature (Ball and Brown, 1968; Bernard and Thomas, 1989), but more recent work suggests it has largely faded in US stocks (see Martineau, "Rest in Peace Post-Earnings Announcement Drift", 2022). So I went in treating "no significant drift" as a perfectly reasonable answer. The aim was to run the test properly, not to force a result.

## What I did

1. **Universe.** Three samples. The pilot is a fixed list of 40 large-cap stocks across eight sectors, chosen before looking at any results. The S&P 500 run uses point-in-time index membership: a company counts while it was actually in the index, including ones that were later dropped. The S&P 1500 run adds today's S&P 400 (mid cap) and S&P 600 (small cap) members. The market benchmark is SPY throughout.
2. **Earnings data.** Report dates, announcement times, consensus EPS and reported EPS from yfinance, cached per company so an interrupted download can resume.
3. **Beat or miss.** Surprise is (actual - consensus) / |consensus|. Above +2% is a beat, below -2% is a miss, and anything in between is in-line. Reports with a consensus under $0.20 are dropped, because percentages on tiny numbers blow up (a one-cent difference on a 10-cent estimate is a "surprise" of 10%+).
4. **Find day 0.** The first trading day whose closing price already reflects the news: the same day for a before-open report, the next day for an after-close one.
5. **Abnormal returns.** For every day from 5 days before to 20 days after day 0, the stock's return minus the return you'd expect given what the market did. I use six definitions of "expected", described below.
6. **Clean the data.** Events are dropped if the price data around them looks broken (a daily move above +100% or below -90%, or a price under $1). Free data has glitches around bankruptcies, relistings and IPOs; Chord Energy, for example, shows a +25,733% "move" where Yahoo joins its pre- and post-bankruptcy shares.
7. **Add them up** into cumulative abnormal returns (CARs) over 1, 5, 10 and 20 days after day 0.
8. **Test.** Average the CARs for beats and for misses, then t-test whether each group differs from zero and whether the two differ from each other.
9. **Try other measures of the surprise**: the surprise size itself, the market's own reaction on the day, and EPS compared with the same quarter a year earlier.
10. **Turn each signal into a portfolio** you could have traded, one return per day, with transaction costs.
11. **Stress-test it:** how big an effect each sample could detect, what survives a multiple-testing correction, whether day 0 is really where the news lands, and how the answer changes by year and company size.

## Key definitions

**Abnormal return.** The stock's actual return minus its expected return. If the market rose 1% and the stock normally moves 1.2x the market, the expected return is about 1.2%. A 3% actual move then leaves an abnormal return of about +1.8%. This strips out market-wide moves so what's left is specific to the stock.

The six definitions of "expected" I compare:

| Definition | Expected return | Uses the stock's pre-event alpha? |
|---|---|---|
| Market model (the original primary) | alpha + beta x S&P 500 return | yes |
| Market model, alpha set to zero | beta x S&P 500 return | no |
| Market-adjusted | S&P 500 return | no |
| Sector-adjusted | the stock's sector ETF return | no |
| Fama-French 4-factor | alpha + exposures to market, size, value and momentum | yes |
| Fama-French 4-factor, alpha set to zero | the same without alpha | no |

Alpha and beta are estimated from the stock's own history, 250 to 31 trading days before the event. **Beta** is how much the stock typically moves when the market moves 1%. **Alpha** is the stock's average daily return over and above that, i.e. how much it was outperforming before the event.

**CAR[1,20].** The abnormal returns from day +1 to day +20 added together. Starting at day +1 matters: day 0 holds the big announcement jump, which happens in any market and isn't the anomaly. Only what happens after the news is public counts as drift.

**t-test and p-value.** Even with no real effect, an average of thousands of noisy stock moves won't land on exactly zero. The t-statistic asks how many "standard errors" the average sits from zero, where the standard error is the noise in individual events divided by the square root of the number of events. The p-value is the chance of seeing something at least that extreme if there were truly no effect. Below 0.05 I call it statistically significant. That says nothing about whether the effect is big, or whether you could trade it after costs. I use a Welch two-sample t-test for beats against misses, because the two groups differ in size and noise. The gap between them is the number I trust most, since anything that hits both groups equally cancels out.

**Clustering by quarter.** Reports bunch up in earnings seasons and share market shocks, so events aren't fully independent, and treating them as independent makes p-values look better than they should. The stricter version averages within each calendar quarter first and tests across quarters (41 quarters in the ten-year runs); for regressions I use standard errors clustered by quarter.

**Other surprise measures.** The *day-0 reaction* is the abnormal return over day -1 and day 0, i.e. how the market itself judged the whole release (Brandt, Kishore, Santa-Clara and Venkatachalam, 2008). *Seasonal SUE* (standardised unexpected earnings) is this quarter's EPS minus the same quarter last year, divided by how much that change has varied for the stock over the previous two years (Bernard and Thomas, 1989). Neither uses the analyst consensus, which companies can steer.

**Calendar-time portfolio.** Instead of averaging events, build the strategy: at the close of day 0, buy the stock on good news and short it on bad news, hold for 20 trading days, and hedge each position with beta x SPY so it isn't a bet on the market. Each day the portfolio is equally weighted across open positions, and it holds cash on days with fewer than five open. This gives one return per trading day, so overlapping events are handled properly, and the t-stat uses Newey-West standard errors. The breakeven cost is how much you could pay per trade before it stops making money.

**Minimum detectable effect.** The smallest true effect the test would pick up 80% of the time at the 5% level: about 2.8 standard errors. It turns "the sample might be too small" into a number.

**Multiple-testing correction.** Run enough tests and some look significant by luck: with 44 tests at the 5% level you'd expect about 2 false positives even if nothing is there. Holm's method controls the chance of any false positive; Benjamini-Hochberg controls the share of false positives among the results called significant.

## Avoiding lookahead bias

- Beta and alpha use only data from 250 to 31 trading days before day 0. The code asserts that this window ends before the event window starts.
- Drift is measured from the close of day 0, after the surprise is public. The portfolios also only open positions at that close, using a beta estimated before the event.
- If an announcement time is missing, I assume after-close. That can only cost one day of drift and can never leak the jump into it.
- Beat/miss uses only the reported EPS and the consensus for that report. Seasonal SUE uses only EPS reported before the announcement.
- In the S&P 500 and 1500 runs a company only counts while it was in the index on the announcement date, so the sample isn't chosen with hindsight.
- The 2% threshold was fixed in advance. I also show 5% and 10%, but don't pick whichever looks best.

## Results

### Three samples at a glance

| Sample | Earnings reports (beats / misses) | Day-0 gap | 20-day gap, market model | 20-day gap, alpha set to zero | p by quarter (alpha zero) | Smallest detectable 20-day gap | Long-short Sharpe, before costs |
|---|---|---|---|---|---|---|---|
| 40 large caps, 5 years | 614 (546 / 68) | +3.94% | -0.48% | +0.17% | 0.400 | 2.77% | unreliable - too few positions |
| S&P 500, 10 years | 12,083 (9,973 / 2,110) | +3.59% | -0.25% | +0.39% | 0.026 | 0.59% | 0.43 (breakeven 4.9bp a trade) |
| S&P 1500, 10 years | 36,007 (27,902 / 8,105) | +4.58% | -0.42% | +0.11% | 0.681 | 0.35% | -0.28 (loses before costs) |

![Average cumulative abnormal return for beats and misses, S&P 1500](results_sp1500_10y_ff/car_beats_vs_misses.png)

- **The jump is real, the drift isn't.** Every sample shows a large, highly significant day-0 reaction, and then the lines go flat.
- **The closest thing to PEAD is in large caps.** In the S&P 500, with alpha set to zero, beats outrun misses by +0.39% over 20 days (p = 0.053 event by event, 0.026 by quarter). But it is one definition out of several, it doesn't survive the multiple-testing correction, and the portfolio's breakeven is about 5bp per trade, which is roughly what trading costs.
- **No drift in mid or small caps**, which is where the literature says PEAD should be strongest. With alpha set to zero: large +0.39% (p = 0.053), mid -0.11% (p = 0.615), small -0.01% (p = 0.947).
- **The pilot was simply too small.** With 40 stocks the smallest detectable gap was 2.77%; the S&P 1500 brings that down to 0.35%.

### What the alpha term does

The market model subtracts each stock's alpha, its average outperformance over the year before the event. For a one- or two-day reaction that barely matters, but over 20 days it adds up, and it isn't the same across groups. Companies that beat expectations have usually been doing well already, so they carry a higher alpha, and subtracting it pushes their 20-day abnormal return down. In the S&P 500 sample, stocks with a strong year-on-year EPS jump carried about +0.7% of 20-day alpha going in, against about -1.2% for stocks with a big drop.

![20-day beat-minus-miss gap under each definition of abnormal return, S&P 1500](results_sp1500_10y_ff/alpha_check.png)

- Both definitions that subtract alpha (orange) show a significant *negative* gap, the opposite of PEAD. All four that don't (blue) sit around zero.
- The same thing produces a striking result for seasonal SUE: stocks with SUE above +1 trail those below -1 by 2.02% over 20 days (t = -12). With alpha set to zero the gap is +0.19% (p = 0.234).
- In the S&P 1500, 22 of 44 tests come in under p = 0.05 and 8 survive the Holm correction, but **every one of those 8 uses the alpha term**. Under Benjamini-Hochberg 15 survive, and all but one use alpha.
- I had pre-specified the market model as the primary measure, so I've kept it in every table rather than swapping it out after seeing the results. But I think the alpha-free versions are the right ones to believe, because the alpha term mechanically builds in the stock's past momentum.

### Can you trade it?

![Long-short portfolio returns for each surprise measure, S&P 1500](results_sp1500_10y_ff/long_short_portfolio.png)

| Signal (S&P 1500) | Ann. return, before costs | Sharpe | t-stat | Breakeven cost |
|---|---|---|---|---|
| EPS beat / miss | -1.76% | -0.28 | -0.92 | loses before costs |
| Day-0 reaction (+/-2%) | -3.82% | -0.84 | -2.87 | loses before costs |
| Seasonal SUE (+/-1) | +0.13% | 0.02 | 0.05 | 0.2bp |

- **EPS beat/miss:** loses money in the S&P 1500. In the S&P 500 it makes +2.76% a year before costs (Sharpe 0.43, t = 1.40), but the breakeven is 4.9bp per trade, so it's gone after realistic costs.
- **Day-0 reaction: the pilot's one interesting result didn't replicate.** In the 40 stocks, a bigger day-0 move was followed by more drift in the same direction (+0.73% per 5 points of reaction, p = 0.106 clustered). In the S&P 500 it's +0.03% (p = 0.716 with alpha set to zero), and in the S&P 1500 the portfolio *loses* money (t = -2.87): big day-0 moves partly reverse. That reversal is the only alpha-free result that survives a false-discovery correction. It's most likely the bid-ask bounce (a stock that jumps on the day tends to close near the ask price) or a short-term overreaction, and it's a cost of trading at the day-0 close rather than an opportunity.
- **Seasonal SUE:** nothing either way.
- **Robustness of the portfolios:** in the S&P 500 and 1500 the results barely move whatever the cash rule (from 1 to 20 minimum positions). In the 40-stock pilot they swing from a Sharpe of -0.20 to +1.00, which is why I call that row unreliable.

### Other checks

- **Day 0 is in the right place.** In the S&P 1500 the average absolute abnormal return on day 0 is 4.98%, against 1.40% the day before and 2.02% the day after, for both before-open and after-close reports.
- **Survivorship.** Point-in-time membership drops 2,937 S&P 1500 reports from companies that weren't in the index at the time. A further 2,964 reports are lost because Yahoo has no prices for the company, mostly firms that have since been delisted, so some survivorship bias remains.
- **Data glitches.** The price filter removes 41 events in the S&P 1500 and none in the pilot.

Full tables for each run are in [`results/results_summary.md`](results/results_summary.md) (pilot), [`results_sp500_10y_ff/results_summary.md`](results_sp500_10y_ff/results_summary.md) and [`results_sp1500_10y_ff/results_summary.md`](results_sp1500_10y_ff/results_summary.md).

### The original 40-stock pilot

![Average cumulative abnormal return for beats and misses, 40-stock pilot](results/car_beats_vs_misses.png)

<!-- RESULTS:START -->
**Sample:** 614 events across all 40 companies (546 beats, 68 misses), with reactions from September 2021 to August 2026. A further 163 in-line reports were dropped by design.

**Drift after the announcement** (from the close of day 0 - the headline test)

| Window | Beats | Misses | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|
| CAR[1,1] | +0.00% | -0.05% | +0.06% | 0.19 | 0.848 |
| CAR[1,5] | -0.05% | -0.06% | +0.01% | 0.02 | 0.985 |
| CAR[1,10] | +0.06% | -0.22% | +0.28% | 0.38 | 0.704 |
| CAR[1,20] | -0.13% | +0.35% | -0.48% | -0.49 | 0.626 |

**Including the day-0 reaction** (context only - this is the announcement jump, not drift)

| Window | Beats | Misses | Beat minus miss | t-stat | p |
|---|---|---|---|---|---|
| CAR[0,1] | +0.79% | -3.15% | +3.94% | 4.01 | <0.001 |
| CAR[0,20] | +0.65% | -2.75% | +3.40% | 2.38 | 0.020 |

**Verdict:** no evidence of post-earnings drift in these 40 stocks. The result holds when clustering by quarter (gap +0.17%, p = 0.881), with market- and sector-adjusted returns, at 5% and 10% surprise thresholds, and in both halves of the sample.

One thing the pilot flagged: 88.9% of classified reports are beats, and 15 of the 40 companies never miss consensus by more than 2% in the whole window. That isn't a data error (ABBV, for instance, beats by a few cents almost every quarter back to 2014). It's the "walked-down guidance" effect, where large companies manage analyst expectations down so they can reliably beat. That's what led me to try surprise measures that don't use the consensus.
<!-- RESULTS:END -->

## How to run

```bash
pip install -r requirements.txt
python pead_event_study.py                                   # 40-stock pilot
python pead_event_study.py --universe sp500 --years 10 --factors
python pead_event_study.py --universe sp1500 --years 10 --factors
python pead_event_study.py --selftest                        # synthetic data check
```

- **Caching.** Prices, earnings, index lists and Fama-French factors are cached in `data/` (not committed); add `--refresh` to re-download. The first S&P 1500 run downloads data for about 1,600 companies and takes 30-40 minutes. Yahoo rate-limits heavy use, so the script waits and retries, and an interrupted run carries on where it stopped.
- **Same sample every time.** The window is measured back from the last trading day in the price data, so re-running on the same cache always gives the same sample. The ten-year results above use data up to 15 December 2026.
- **Outputs.** Each run writes to its own folder (`results/`, `results_sp500_10y_ff/`, `results_sp1500_10y_ff/`). The event-level CSVs for the two big runs are 18MB and 50MB, so they're not committed; re-running from the cache recreates them in under a minute.

## Checking the code

A test can find things that aren't there, so before using real data I checked the pipeline on a fake market where I know the answer (`--selftest`, which writes to `results_selftest/`).

- With a drift planted (+1% over 20 days after beats, -1% after misses), it recovered a beat-minus-miss gap of +1.93% against the true 2.0% (p < 0.001), and the long-short portfolio found it too (t = 5.9). With no alpha in the fake data, all four definitions of abnormal return agree.
- With no drift planted, the share of tests coming out "significant" at 5% was in line with chance (2 of 30 runs for the original test; about 1 in 20 for the newer ones).
- I recomputed betas, CARs, t-statistics and the portfolio's daily returns with separate code, and they matched. When I rewrote the portfolio and the leave-one-out check to run faster, the outputs matched the old versions exactly.
- The download code for the big runs was first tested offline against a stand-in for Yahoo serving cached data, which reproduced the 40-stock results exactly. It also exercised the rate-limit retries and resume, and the point-in-time membership logic (META counts as large in 2021, when it traded as FB; Paramount drops out after leaving the index).
- Two problems surfaced only on the real data, and I fixed both. The alpha artifact showed up as a contradiction: high-SUE stocks looked bad in the event averages but made money in the portfolio, which doesn't use alpha. The broken-price problem showed up as a mid-cap standard deviation of 48% that turned out to be a single company.

## Limitations, and what I did about them

| Limitation | Status |
|---|---|
| **Survivorship bias** | Mostly addressed: point-in-time S&P 500 membership. Still partial, because Yahoo has no prices for most delisted companies (2,964 reports lost) and the mid/small-cap lists are today's. |
| **Mega-caps are the hardest place to find PEAD** | Done: the S&P 1500 run covers mid and small caps. No drift there either. |
| **Low power** | Done: the smallest detectable 20-day gap fell from 2.77% to 0.35%. |
| **Beats that aren't really surprises** (walked-down guidance) | Done: the day-0 reaction and seasonal SUE don't use the consensus. |
| **Data quality** | Partly: price-glitch filter, and SUE avoids the consensus entirely. A point-in-time source like I/B/E/S would still be better. |
| **Announcement timing** | Done: the reaction lands on day 0 for both before-open and after-close reports. |
| **Overlapping events** | Done: calendar-time portfolios, quarter-clustered tests and regressions. |
| **Choice of normal-return model** | Done: six definitions compared, which is how the alpha artifact came out. |
| **Multiple tests** | Done: Holm and Benjamini-Hochberg across 40-44 tests per run. |
| **Not a strategy** | Done: long-short portfolios with breakeven costs. Still ignores borrow costs, short-selling limits and the SPY hedge's own (tiny) costs. |
| **Sample period** | Done: ten years and a year-by-year table. No year shows a significant positive gap. |
| **Confounding news** (guidance, buybacks, macro) | Still open: needs news-level data. |

## Files

| File | What it is |
|---|---|
| `pead_event_study.py` | Main pipeline: events, abnormal returns, tests, charts |
| `extra_analyses.py` | Other surprise measures, calendar-time portfolio, power, multiple testing, timing check |
| `universe.py` | The 40-stock list, point-in-time S&P 500 membership, S&P 400/600 lists |
| `data_sources.py` | Bulk downloads with caching and retries, Fama-French factors |
| `reference/sp500_membership.csv` | S&P 500 membership history as start/end dates per ticker |
| `results/`, `results_sp500_10y_ff/`, `results_sp1500_10y_ff/` | Tables and charts for each run |

The membership history is compressed from [fja05680/sp500](https://github.com/fja05680/sp500) (MIT licence); rebuilding the daily member lists from it matches the original exactly. Factor data comes from Kenneth French's data library.
