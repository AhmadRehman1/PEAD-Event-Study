# Post-Earnings Announcement Drift (PEAD) Event Study

When a company beats analyst earnings expectations, does its stock keep rising in the weeks afterwards? And does it keep falling after a miss? If so, the market isn't fully pricing in the news on day one. This project tests that on 40 large US stocks over the last five years of earnings reports, using Python, yfinance and a set of t-tests, then pushes on the result from several directions: other ways of measuring the surprise, a tradeable long-short portfolio with costs, multiple-testing corrections and a check of the timing rule.

**Result:** no post-earnings drift from the EPS beat/miss signal. Across 614 earnings reports, beats and misses get a strong day-one reaction (a 3.94 percentage point gap) but nothing significant afterwards (20-day gap -0.48%, p = 0.626). The only hint of continuation comes from the market's own day-0 reaction rather than the EPS surprise, and it doesn't survive a correction for running 36 tests. Details in [Results](#results).

The effect is well known in the academic literature (Ball and Brown, 1968; Bernard and Thomas, 1989), but more recent work suggests it has mostly faded in big, heavily-covered stocks like the ones I'm using (see Martineau, "Rest in Peace Post-Earnings Announcement Drift", 2022). So I went in treating "no significant drift" as a perfectly reasonable answer. The aim was to run the test properly, not to force a result.

## What I did

1. **Universe.** A fixed list of 40 large-cap US stocks across eight sectors, chosen before looking at any results. The market benchmark is SPY.
2. **Earnings data.** For each stock I pulled report dates, announcement times, consensus EPS and reported EPS from yfinance. The script prints how much coverage it actually gets. If yfinance falls short, it can use Alpha Vantage or a CSV instead.
3. **Beat or miss.** Surprise is (actual - consensus) / |consensus|. Above +2% is a beat, below -2% is a miss, and anything in between is in-line and dropped. Reports with a consensus under $0.20 are also dropped, because percentages on tiny numbers blow up (a one-cent difference on a 10-cent estimate is a "surprise" of 10%+).
4. **Find day 0.** This is the first trading day whose closing price already reflects the news: the same day for a before-open report, the next day for an after-close one.
5. **Abnormal returns.** For every day from 5 days before to 20 days after day 0, I take the stock's return minus the return you'd expect given what the market did.
6. **Add them up** into cumulative abnormal returns (CARs) over 1, 5, 10 and 20 days after day 0.
7. **Test.** Average the CARs for beats and for misses, then t-test whether each group differs from zero and whether the two differ from each other.
8. **Check the magnitude too.** As well as the beat/miss split, regress the CAR directly on the surprise size, so events that fall in the in-line bucket still count for something.
9. **Try surprise measures that don't rely on analyst consensus:** the market's own reaction on the day, and EPS compared with the same quarter a year earlier.
10. **Turn each signal into a portfolio** you could actually have traded, one return per day, with transaction costs.
11. **Stress-test the conclusions:** how big an effect the sample could detect, what survives a multiple-testing correction, whether day 0 is really where the news lands, and how the result varies year by year.

## Key definitions

**Abnormal return.** The stock's actual return minus its expected return. If the market rose 1% and the stock normally moves 1.2x the market, the expected return is about 1.2%. A 3% actual move then leaves an abnormal return of about +1.8%. This strips out market-wide moves so what's left is specific to the stock.

My main method is the market model: expected return = alpha + beta x market return, with alpha and beta estimated from the stock's own history before the event. As checks I also use "stock minus S&P 500" and "stock minus its sector ETF", and optionally the Fama-French model (below). The sector version is a weaker check for mega-caps because the stock is a big part of its own sector ETF.

**CAR[1,20].** The abnormal returns from day +1 to day +20 added together. Starting at day +1 matters: day 0 holds the big announcement jump, which happens in any market and isn't the anomaly. Only what happens after the news is public counts as drift. I also report CAR[0,k], which includes the jump, for context only.

**t-test and p-value.** Even with no real effect, an average of a few hundred noisy stock moves won't land on exactly zero. The t-statistic asks how many "standard errors" the average sits from zero, where the standard error is the noise in individual events divided by the square root of the number of events. The p-value is the chance of seeing something at least that extreme if there were truly no effect. Below 0.05 I call it statistically significant. That says nothing about whether the effect is big, or whether you could trade it after costs.

I run a one-sample t-test for each group (is it different from zero?) and a Welch two-sample t-test for beats against misses (do they differ?). The gap between the two groups is the number I trust most, because anything that hits both groups equally cancels out.

**Clustering by quarter.** Reports bunch up in earnings seasons and share market shocks, so events aren't fully independent. Treating them as independent makes p-values look better than they should. As a stricter check I either average within each calendar quarter first and test across quarters, or, for regressions, use standard errors clustered by quarter, which allow events in the same quarter to move together.

**The continuous-surprise regression.** The beat/miss split throws away information: a 1% beat and a 40% beat both just count as "beat". So I also regress the 20-day CAR directly on the surprise percentage, using every classified event. A positive, significant slope would mean bigger surprises lead to more drift. I clip the surprise to +/-50% first, because a handful of events where the consensus estimate is a few cents produce surprises in the hundreds of percent and would otherwise dominate the line.

**Day-0 reaction.** The abnormal return over day -1 and day 0, i.e. how the market itself judged the news (Brandt, Kishore, Santa-Clara and Venkatachalam, 2008). It captures everything in the release (revenue, guidance, margins) and can't be gamed by managing analyst expectations. Drift is still measured from day +1, so it doesn't overlap.

**Seasonal SUE (standardised unexpected earnings).** This quarter's EPS minus the same quarter last year, divided by how much that change has varied for the stock over the previous two years. It uses only EPS the company had already reported, never the consensus, so it sidesteps the question of whether the stored consensus is reliable. This is the measure Bernard and Thomas (1989) used.

**Calendar-time portfolio.** Instead of averaging events, I build the strategy: at the close of day 0, buy the stock if the news was good and short it if bad, hold for 20 trading days, and hedge each position with beta x SPY so it isn't a bet on the market. Every day the portfolio is equally weighted across open positions. This gives one return per trading day, so overlapping events are handled naturally, and the t-stat uses Newey-West standard errors to allow for day-to-day correlation. The breakeven cost is how much you could pay per trade before the strategy stops making money.

**Minimum detectable effect.** The smallest true effect the test would pick up 80% of the time at the 5% level: about 2.8 standard errors. It turns "the sample might be too small" into a number.

**Multiple-testing correction.** Run enough tests and some will look significant by luck: with 36 tests at the 5% level you'd expect about 2 false positives even if nothing is there. Holm's method controls the chance of any false positive; Benjamini-Hochberg controls the share of false positives among the results you call significant. I report both.

## Avoiding lookahead bias

- Beta and alpha use only data from 250 to 31 trading days before day 0. The code asserts that this window ends before the event window starts.
- Drift is measured from the close of day 0, after the surprise is public. The portfolios also only open positions at that close, using a beta estimated before the event.
- If an announcement time is missing, I assume after-close. That can only cost one day of drift and can never leak the jump into it.
- Beat/miss uses only the reported EPS and the consensus for that report. Seasonal SUE uses only EPS reported before the announcement.
- The 2% threshold was fixed in advance. I also show 5% and 10%, but I don't pick whichever looks best.
- In the bigger runs (below), a stock only counts while it was actually in the S&P 500 on the announcement date, so the sample isn't chosen with hindsight.

## Results

![Average cumulative abnormal return for beats and misses](results/car_beats_vs_misses.png)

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

**Does the size of the surprise matter, rather than just beat vs miss?** Regressing CAR[1,20] on the surprise itself across all 777 classified events: a 10 percentage point larger surprise predicts -0.33% of extra 20-day drift (R-squared 0.003, p = 0.111). Also no relationship.

**Verdict on the EPS surprise: no evidence of post-earnings drift in these stocks.** The market reacts strongly on the day, but after that neither group drifts in a way that's distinguishable from zero, and the 20-day gap even has the wrong sign. That holds when clustering by quarter (gap +0.17%, p = 0.881), with market- and sector-adjusted returns, at 5% and 10% surprise thresholds, and in both halves of the sample.

One thing worth flagging from checking the data itself: 88.9% of classified reports are beats, and 15 of the 40 companies never miss consensus by more than 2% anywhere in this five-year window. I checked this wasn't a data error by pulling individual histories (ABBV, for instance, beats by a few cents almost every quarter back to 2014) - it matches the well-documented "walked-down guidance" effect, where large companies manage analyst expectations down so they can reliably beat by a cent. If most "beats" here are small, expected ones rather than genuine surprises, there's very little new information for the market to react to.

Full tables, including the robustness checks, the surprise regression and the data audit, are in [`results/results_summary.md`](results/results_summary.md).
<!-- RESULTS:END -->

### Beyond beat vs miss

That walked-down guidance point raised an obvious question: maybe the EPS surprise is just a bad measure of news for these companies. So I tried two measures that management can't steer.

![Long-short portfolio returns for each surprise measure](results/long_short_portfolio.png)

| Signal | What it shows | p, 20-day effect (quarter-clustered) | Portfolio Sharpe (gross) | Portfolio t-stat | Breakeven cost |
|---|---|---|---|---|---|
| EPS beat / miss | Nothing | 0.881 | -0.20 | -0.44 | none - loses before costs |
| Day-0 reaction | +0.73% extra 20-day drift per +5pp reaction | 0.106 | 0.77 | 1.78 | 17bp per side |
| Seasonal SUE | -0.44% per +1 SUE (wrong direction) | 0.011 | -0.20 | -0.44 | none - loses before costs |

- **The market's own reaction is the one signal with a hint of continuation.** Stocks that jumped on the news kept edging up and stocks that fell kept edging down: +0.43% extra over 5 days per 5 points of day-0 move (clustered p = 0.016), +0.73% over 20 days (clustered p = 0.106). Trading it gives a Sharpe of 0.77 before costs and about 0.55 at 5bp per side. It's positive in five of the six years and doesn't depend on a few stocks: leaving out any single company moves the 20-day effect only between +0.60% and +0.85%. But it falls short of 5% significance on the strictest tests, so I read it as suggestive, not proven.
- **Seasonal SUE points the wrong way.** Bigger year-on-year EPS jumps were followed by slightly weaker returns, the opposite of classic PEAD. The likely reason is that for these mega-caps, year-on-year growth is largely forecast by analysts in advance, so a big SUE isn't a surprise at all. In portfolio form it does nothing (t = -0.44).
- **Nothing survives the multiple-testing correction.** Of 36 tests, 4 come in under p = 0.05 before correction, roughly what luck alone would produce (about 2 expected). After Holm or Benjamini-Hochberg correction, none remain.
- **The sample can only see big effects.** The smallest 20-day beat-minus-miss gap this test would reliably detect is 2.77%. Academic estimates of PEAD in large caps are well under 1%, so "not detected" here is a weaker statement than it sounds.
- **The timing rule checks out.** The average absolute abnormal return on day 0 is 4.53%, against 1.0-1.6% on the days either side, for both before-open and after-close reports. So day 0 is landing on the real reaction day.
- **No single year shows drift.** The 20-day beat-minus-miss gap ranges from -1.89% (2022) to +2.57% (2025), and none is significant.

Tables 4 to 8 in [`results/results_summary.md`](results/results_summary.md) have the full numbers.

## How to run

```bash
pip install -r requirements.txt
python pead_event_study.py
```

Prices and earnings are cached in `data/` (not committed) and downloaded on the first run; add `--refresh` to re-download. The five-year window is measured back from the last trading day in the price data, so re-running on the same data always gives the same sample. The results above used prices up to 23 September 2026; a fresh download will move the window forward.

Outputs go to `results/`, with the full tables in `results/results_summary.md`. Add `--update-readme` if you want the raw tables pasted into this README's results section instead.

### Bigger runs

These address the main sample limitations (survivorship, mega-caps only, few misses, the one-factor model). They download data for hundreds of stocks, so they take a while; everything is cached per ticker and an interrupted run picks up where it stopped.

```bash
python pead_event_study.py --universe sp500 --years 10 --factors
python pead_event_study.py --universe sp1500 --years 10 --factors
```

- `--universe sp500` uses point-in-time S&P 500 membership: a company counts while it was actually in the index, including ones that have since been dropped, and the original 40 stop being hand-picked.
- `--universe sp1500` adds today's S&P 400 (mid cap) and S&P 600 (small cap) members and reports results by size group, which is where the literature says PEAD should be strongest.
- `--years 10` doubles the history.
- `--factors` downloads the Fama-French factors and adds a 3-factor + momentum model of normal returns.

Each run writes to its own folder, e.g. `results_sp1500_10y_ff/`.

## Checking the code

A test can find things that aren't there, so before using real data I checked the pipeline on a fake market where I know the answer (`python pead_event_study.py --selftest`, which writes to `results_selftest/`).

- With a drift planted (+1% over 20 days after beats, -1% after misses), it recovered a beat-minus-miss gap of +1.93% against the true 2.0% (p < 0.001). The day-0 reaction regression (p = 0.001) and the long-short portfolio (t = 5.8) both pick up the planted effect too.
- With no drift planted, I ran 30 random seeds for the original test and 10 for the newer ones. The share coming out "significant" at 5% was in line with chance each time (2 of 30; about 1 in 20 for the newer tests).
- I recomputed betas, CARs, t-statistics and the portfolio's daily returns with separate code, and they matched (the portfolio to within 1e-17). The day-0 timing rule has its own test.
- For the bigger runs, which need data I couldn't download while building them, I ran the whole pipeline against a stand-in for Yahoo that served the cached data. It checked the rate-limit retry, resuming an interrupted download and skipping delisted tickers, and it reproduced the 40-stock results exactly. I also checked the point-in-time membership logic (META counts as large in 2021, when it traded as FB; Paramount drops out after leaving the index) and the Fama-French file parser.

One side effect: in the no-drift runs both groups sat slightly below zero (about -0.3%), because the stock's normal return is estimated over a window that includes earlier earnings jumps. It hits beats and misses equally, so it cancels in the gap.

## Limitations, and what I did about them

| Limitation | Status |
|---|---|
| **Survivorship bias** - the 40 stocks are today's winners | Fix built: `--universe sp500` uses point-in-time index membership. Partly limited by Yahoo, which has no history for most delisted companies, and the mid/small-cap lists are current only. |
| **Mega-caps are the hardest place to find PEAD** | Fix built: `--universe sp1500` adds mid and small caps and reports by size. |
| **Low power, very few misses** | Measured: the smallest detectable 20-day gap is 2.77%. The bigger runs should cut this substantially. |
| **Beats that aren't really surprises** (walked-down guidance) | Done: added the day-0 reaction and seasonal SUE, neither of which uses the consensus. |
| **Data quality** of the free consensus figures | Partly: seasonal SUE avoids the consensus entirely. A point-in-time source like I/B/E/S would still be better. |
| **Announcement timing** | Done: the day-0 check confirms the reaction lands on day 0 for both before-open and after-close reports. |
| **Overlapping events** | Done: calendar-time portfolios with Newey-West t-stats, and quarter-clustered regressions. |
| **Confounding news** (guidance, buybacks, macro) | Still open. Needs news-level data I don't have; the day-0 reaction measures the combined news rather than isolating EPS. |
| **Multiple tests** | Done: Holm and Benjamini-Hochberg across all 36 tests. Nothing survives. |
| **Simple one-factor model** | Fix built: `--factors` adds Fama-French 3 factors + momentum. |
| **Not a strategy** | Done: long-short portfolios with breakeven costs and Sharpe at 5, 10 and 20bp. Still ignores borrow costs, short-selling limits and the SPY hedge's own costs (tiny for SPY). |
| **Sample period** (2022 bear market, AI rally) | Done: year-by-year table; `--years 10` extends it. |

## Files

| File | What it is |
|---|---|
| `pead_event_study.py` | The main pipeline: events, abnormal returns, tests, charts |
| `extra_analyses.py` | Alternative surprises, calendar-time portfolio, power, multiple testing, timing check |
| `universe.py` | The 40-stock list, point-in-time S&P 500 membership, S&P 400/600 lists |
| `data_sources.py` | Bulk downloads with caching and retries, Fama-French factors |
| `reference/sp500_membership.csv` | S&P 500 membership history as start/end dates per ticker |
| `results/` | Tables and charts from the 40-stock run |

The membership history is compressed from [fja05680/sp500](https://github.com/fja05680/sp500) (MIT licence); reconstructing the daily member lists from it matches the original exactly. Factor data comes from Kenneth French's data library.
