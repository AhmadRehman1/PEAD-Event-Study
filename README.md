# Post-Earnings Announcement Drift (PEAD) Event Study

When a company beats analyst earnings expectations, does its stock keep rising in the weeks afterwards? And does it keep falling after a miss? If so, the market isn't fully pricing in the news on day one. This project tests that on 40 large US stocks over the last five years of earnings reports, using Python, yfinance and a set of t-tests.

**Result:** no post-earnings drift. Across 614 earnings reports, beats and misses get a strong day-one reaction (a 3.94 percentage point gap) but nothing significant afterwards (20-day gap -0.48%, p = 0.626), whether split by beat/miss or regressed on the surprise size directly. Details in [Results](#results).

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

## Key definitions

**Abnormal return.** The stock's actual return minus its expected return. If the market rose 1% and the stock normally moves 1.2x the market, the expected return is about 1.2%. A 3% actual move then leaves an abnormal return of about +1.8%. This strips out market-wide moves so what's left is specific to the stock.

My main method is the market model: expected return = alpha + beta x market return, with alpha and beta estimated from the stock's own history before the event. As checks I also use "stock minus S&P 500" and "stock minus its sector ETF". The sector version is a weaker check for mega-caps because the stock is a big part of its own sector ETF.

**CAR[1,20].** The abnormal returns from day +1 to day +20 added together. Starting at day +1 matters: day 0 holds the big announcement jump, which happens in any market and isn't the anomaly. Only what happens after the news is public counts as drift. I also report CAR[0,k], which includes the jump, for context only.

**t-test and p-value.** Even with no real effect, an average of a few hundred noisy stock moves won't land on exactly zero. The t-statistic asks how many "standard errors" the average sits from zero, where the standard error is the noise in individual events divided by the square root of the number of events. The p-value is the chance of seeing something at least that extreme if there were truly no effect. Below 0.05 I call it statistically significant. That says nothing about whether the effect is big, or whether you could trade it after costs.

I run a one-sample t-test for each group (is it different from zero?) and a Welch two-sample t-test for beats against misses (do they differ?). The gap between the two groups is the number I trust most, because anything that hits both groups equally cancels out.

**Clustering by quarter.** Reports bunch up in earnings seasons and share market shocks, so events aren't fully independent. As a stricter check I average within each calendar quarter first, then t-test across quarters.

**The continuous-surprise regression.** The beat/miss split throws away information: a 1% beat and a 40% beat both just count as "beat". Instead of only comparing two buckets, I also regress the 20-day CAR directly on the surprise percentage, using every classified event rather than just the ones past the +/-2% cutoff. A positive, significant slope would mean bigger surprises lead to more drift, which the bucket test alone can't show. I clip the surprise to +/-50% first, because a handful of events where the consensus estimate is a few cents produce surprises in the hundreds of percent and would otherwise dominate the line on their own.

## Avoiding lookahead bias

- Beta and alpha use only data from 250 to 31 trading days before day 0. The code asserts that this window ends before the event window starts.
- Drift is measured from the close of day 0, after the surprise is public.
- If an announcement time is missing, I assume after-close. That can only cost one day of drift and can never leak the jump into it.
- Beat/miss uses only the reported EPS and the consensus for that report.
- The 2% threshold was fixed in advance. I also show 5% and 10%, but I don't pick whichever looks best.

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

**Does the size of the surprise matter, rather than just beat vs miss?** Regressing CAR[1,20] on the surprise itself (winsorized, so a handful of near-zero-EPS quarters can't dominate the line), across all 777 classified events: a 10 percentage point larger surprise predicts -0.33% of extra 20-day drift (R-squared 0.003, p = 0.111). Also no relationship.

**Verdict: no evidence of post-earnings drift in these stocks**, whether measured by the beat/miss split or by the size of the surprise. The market reacts strongly on the day (about a 3.9 percentage point gap between beats and misses), but after that neither group drifts in a way that's distinguishable from zero, and the 20-day gap even has the wrong sign. That holds when clustering by quarter (gap +0.17%, p = 0.881), with market- and sector-adjusted returns, at 5% and 10% surprise thresholds, and in both halves of the sample. This fits the recent literature: in large, heavily-covered stocks the news seems to be priced in on day one.

One thing worth flagging from checking the data itself: 88.9% of classified reports are beats, and 15 of the 40 companies never miss consensus by more than 2% anywhere in this five-year window. I checked this wasn't a data error by pulling individual histories (ABBV, for instance, beats by a few cents almost every quarter back to 2014) - it matches the well-documented "walked-down guidance" effect, where large companies manage analyst expectations down so they can reliably beat by a cent. If most "beats" here are small, expected ones rather than genuine surprises, there's very little new information for the market to react to, which is a sharper explanation for the null result than just "large caps are efficient."

One caveat on power: there are only 68 misses, so a small effect on that side would be hard to detect.

Full tables, including the robustness checks, the surprise regression and the data audit, are in [`results/results_summary.md`](results/results_summary.md).
<!-- RESULTS:END -->

To read the tables: each window shows beats, then misses, then the gap between them. "avg" is the mean cumulative abnormal return, and the t-stat and p-value test it against zero (or, for the gap, test beats against misses). If PEAD is present I'd expect beats clearly positive, misses clearly negative, a positive gap, and p below 0.05 mainly at the longer windows.

## How to run

```bash
pip install -r requirements.txt
python pead_event_study.py
```

Prices and earnings are cached in `data/` (not committed) and downloaded on the first run; add `--refresh` to re-download. The five-year window is measured back from the last trading day in the price data, so re-running on the same data always gives the same sample. The results above used prices up to 23 September 2026; a fresh download will move the window forward.

Outputs go to `results/`, with the full tables in `results/results_summary.md`. Add `--update-readme` if you want the raw tables pasted into this README's results section instead.

## Checking the code on synthetic data

A test can find things that aren't there, so before using real data I checked the pipeline on a fake market where I know the answer.

- With a drift planted (+1% over 20 days after beats, -1% after misses), it recovered a beat-minus-miss gap of +1.93% against the true 2.0% (p < 0.001).
- With no drift planted, I ran 30 different random seeds. Two came out significant at the 5% level, against about 1.5 expected by chance alone.
- I recomputed betas, CARs and t-statistics for random events with separate code, and they matched. The day-0 timing rule has its own test.

The surprise regression passes the same checks: it recovered the planted effect (p < 0.001), and in 10 no-drift runs it came out significant once.

One side effect: in the no-drift runs both groups sat slightly below zero (about -0.3%), because the stock's normal return is estimated over a window that includes earlier earnings jumps. It hits beats and misses equally, so it cancels in the gap.

These checks are about the code, not the market. Run them with `python pead_event_study.py --selftest`, which writes to `results_selftest/`.

## Limitations

- **Survivorship bias.** The universe is today's large caps, which are past winners. Delisted or shrunken companies aren't in it. Point-in-time index membership would fix this.
- **Mega-caps are the hardest place to find PEAD.** They're covered by dozens of analysts, so any drift should be competed away fastest. The literature finds it stronger in small, illiquid stocks.
- **Low power, and very few misses.** Only 68 of 614 classified reports are misses (88.9% are beats), and 15 of the 40 companies never miss by more than 2% in the whole window. That reflects how large companies guide analysts down so they can beat by a cent, not a data error, but it leaves the miss side thin and 20-day abnormal returns are noisy. An effect of half a percent would be hard to detect. Not rejecting "no drift" isn't proof that there is none.
- **Beats that aren't really surprises.** Because of that guidance effect, many "beats" are expected by the market before the print. The EPS surprise is a noisy measure of genuine news for these companies, which biases the test towards finding nothing. Revenue surprise or guidance changes, which are harder to manage, would be a cleaner signal.
- **Data quality.** yfinance is free and unaudited. I can't confirm the stored consensus is the pre-announcement figure, or that reported EPS hasn't been adjusted since. A point-in-time source such as I/B/E/S would be better.
- **Announcement timing.** Missing times are treated as after-close. That's safe but adds noise, and the robustness table also reports results using only events with a known time.
- **Overlapping events.** Quarter clustering helps, but with about 20 quarters it has little power.
- **Confounding news.** Earnings days often bring guidance, buyback announcements and macro news. I measure the total abnormal move, not the pure effect of the EPS surprise.
- **Multiple tests.** Four windows, two groups and several robustness checks means one significant result could easily be chance. That's why the 20-day gap was fixed as the main test in advance.
- **Simple model.** A one-factor market model ignores size, value and momentum.
- **Not a strategy.** No transaction costs, spreads, borrow costs or shorting constraints, and returns assume closing prices.
- **Sample period.** 2021-2026 includes the 2022 bear market and an AI-driven rally. The first-half vs second-half check shows how stable the result is.
