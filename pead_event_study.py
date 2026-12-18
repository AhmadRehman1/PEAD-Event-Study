from __future__ import annotations

import argparse
import os
import sys
import time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import extra_analyses as xa
from data_sources import load_earnings_bulk, load_ff_factors, load_prices_bulk
from universe import CORE40, Universe


UNIVERSE = CORE40
BENCH = "SPY"

YEARS_BACK = 5
BEAT_THRESHOLD = 0.02
MISS_THRESHOLD = -0.02
MIN_ABS_ESTIMATE = 0.20
SURPRISE_CLIP = 0.50

HORIZONS = [1, 5, 10, 20]
PRE_DAYS = 5
POST_DAYS = max(HORIZONS)
EST_WINDOW = (-250, -31)
MIN_EST_OBS = 120
MAX_DAILY_UP, MAX_DAILY_DOWN, MIN_PRICE = 1.00, -0.90, 1.0
AFTER_CLOSE_HOUR = 16.0
OPEN_HOUR = 9.5

METHODS = {
    "mm": "market model (beta-adjusted S&P 500)  [PRIMARY]",
    "ma": "market-adjusted (stock minus S&P 500)",
    "sa": "sector-adjusted (stock minus sector ETF)",
    "bo": "market model with alpha set to zero (stock minus beta x S&P 500)",
    "ff4": "Fama-French 3 factors + momentum",
    "ff4z": "Fama-French 4 factors with alpha set to zero",
}
PRIMARY = "mm"


BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, INK2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"


def load_prices(symbols, start, end, cache: Path, refresh: bool) -> pd.DataFrame:
    """Daily ADJUSTED closing prices (adjusted for splits and dividends)."""
    if cache.exists() and not refresh:
        px = pd.read_csv(cache, index_col=0, parse_dates=True)
        if all(s in px.columns for s in symbols):
            return px
    import yfinance as yf

    print(f"Downloading prices for {len(symbols)} symbols from Yahoo Finance ...")
    raw = yf.download(symbols, start=str(start), end=str(end), auto_adjust=True, progress=False)
    if raw is None or raw.empty:
        raise RuntimeError("yfinance returned no price data (offline, or Yahoo blocked the request).")
    px = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]]
    px = px.dropna(how="all")
    px.index = pd.to_datetime(px.index).tz_localize(None)
    cache.parent.mkdir(parents=True, exist_ok=True)
    px.to_csv(cache)
    return px


def load_earnings_yfinance(tickers, cache: Path, refresh: bool) -> pd.DataFrame:
    """Earnings history from yfinance: date+time, consensus estimate, reported EPS."""
    if cache.exists() and not refresh:
        return pd.read_csv(cache, parse_dates=["announce_date"])
    import yfinance as yf

    frames, weak = [], []
    for tk in tickers:
        try:
            raw = yf.Ticker(tk).get_earnings_dates(limit=40)
        except Exception as exc:
            print(f"  ! {tk}: could not fetch earnings dates ({type(exc).__name__}: {str(exc)[:80]})")
            weak.append(tk)
            continue
        if raw is None or len(raw) == 0:
            weak.append(tk)
            continue
        df = raw.reset_index()
        est_col = next((c for c in df.columns if "estimate" in str(c).lower()), None)
        act_col = next((c for c in df.columns if "reported" in str(c).lower()), None)
        if est_col is None or act_col is None:
            print(f"  ! {tk}: unexpected columns {list(df.columns)}")
            weak.append(tk)
            continue
        ts = pd.to_datetime(df.iloc[:, 0])
        ts = ts.dt.tz_localize("America/New_York") if ts.dt.tz is None else ts.dt.tz_convert("America/New_York")
        hour = ts.dt.hour + ts.dt.minute / 60.0
        hour[(ts.dt.hour == 0) & (ts.dt.minute == 0)] = np.nan
        frames.append(pd.DataFrame({
            "ticker": tk,
            "announce_date": ts.dt.tz_localize(None).dt.normalize(),
            "announce_hour": hour,
            "eps_est": pd.to_numeric(df[est_col], errors="coerce"),
            "eps_act": pd.to_numeric(df[act_col], errors="coerce"),
        }))
    if not frames:
        raise RuntimeError("No earnings data could be fetched from yfinance.")
    out = pd.concat(frames, ignore_index=True)
    used = out.dropna(subset=["eps_est", "eps_act"]).groupby("ticker").size()
    print(f"yfinance coverage: {len(used)}/{len(tickers)} tickers with usable reports, "
          f"median {int(used.median())} reports per ticker (min {int(used.min())}, max {int(used.max())}).")
    if weak:
        print(f"  no/weak coverage for: {', '.join(weak)}")
    cache.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(cache, index=False)
    return out


def load_earnings_alphavantage(tickers, cache: Path, refresh: bool) -> pd.DataFrame:
    """Fallback source. Free key: https://www.alphavantage.co/support/ (get a free key there)
    The free tier allows ~25 requests/day, so 40 tickers needs two days (results are cached)."""
    import requests

    key = os.environ.get("ALPHAVANTAGE_API_KEY")
    if not key:
        raise RuntimeError("Set the ALPHAVANTAGE_API_KEY environment variable to use --source alphavantage.")
    have = pd.read_csv(cache, parse_dates=["announce_date"]) if cache.exists() and not refresh else pd.DataFrame()
    done = set(have["ticker"]) if len(have) else set()
    frames = [have] if len(have) else []
    for tk in tickers:
        if tk in done:
            continue
        js = requests.get("https://www.alphavantage.co/query",
                          params={"function": "EARNINGS", "symbol": tk, "apikey": key}, timeout=30).json()
        if "quarterlyEarnings" not in js:
            print(f"  ! stopping at {tk}: {str(js)[:120]}  (daily limit? re-run tomorrow, cache is kept)")
            break
        rows = []
        for q in js["quarterlyEarnings"]:
            rt = str(q.get("reportTime", "")).lower()
            hour = 8.0 if "pre" in rt else 17.0 if "post" in rt else np.nan
            rows.append({"ticker": tk, "announce_date": pd.to_datetime(q.get("reportedDate")),
                         "announce_hour": hour,
                         "eps_est": pd.to_numeric(q.get("estimatedEPS"), errors="coerce"),
                         "eps_act": pd.to_numeric(q.get("reportedEPS"), errors="coerce")})
        frames.append(pd.DataFrame(rows))
        time.sleep(1.2)
    if not frames:
        raise RuntimeError("Alpha Vantage returned nothing.")
    out = pd.concat(frames, ignore_index=True)
    cache.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(cache, index=False)
    return out


def load_earnings_csv(path: str) -> pd.DataFrame:
    """Your own file. Columns: ticker, announce_date, eps_est, eps_act, [announce_hour]."""
    df = pd.read_csv(path, parse_dates=["announce_date"])
    if "announce_hour" not in df.columns:
        df["announce_hour"] = np.nan
    return df[["ticker", "announce_date", "announce_hour", "eps_est", "eps_act"]]


def make_synthetic(planted_drift: float, seed: int):
    """Fake market with a planted drift of `planted_drift` per day for 20 days after a
    beat (and the opposite after a miss). With planted_drift=0 there is NO effect, so a
    correct pipeline must find nothing. This tests the machinery, not the market."""
    rng = np.random.default_rng(seed)
    cal = pd.bdate_range("2020-06-01", "2026-09-18")
    n = len(cal)
    mkt = rng.normal(0.0004, 0.010, n)
    rets = {BENCH: mkt}
    for sec in sorted(set(UNIVERSE.values())):
        rets[sec] = mkt + rng.normal(0, 0.004, n)
    rows = []
    for tk in UNIVERSE:
        beta = rng.uniform(0.7, 1.4)
        r = beta * mkt + rng.normal(0, 0.012, n)
        pos = int(rng.integers(30, 80))
        while pos < n - 30:
            after_close = rng.random() < 0.6
            est = rng.uniform(0.5, 3.0)
            surprise = rng.normal(0.04, 0.10)
            day0 = pos + 1 if after_close else pos
            r[day0] += 0.30 * np.clip(surprise, -0.3, 0.3) + rng.normal(0, 0.02)
            if abs(surprise) >= BEAT_THRESHOLD:
                r[day0 + 1: day0 + 1 + POST_DAYS] += np.sign(surprise) * planted_drift
            rows.append({"ticker": tk, "announce_date": cal[pos],
                         "announce_hour": 16.25 if after_close else 7.0,
                         "eps_est": est, "eps_act": est * (1 + surprise)})
            pos += int(rng.integers(60, 66))
        rets[tk] = r
    px = pd.DataFrame({k: 100 * np.cumprod(1 + v) for k, v in rets.items()}, index=cal)
    return px, pd.DataFrame(rows)


def classify_events(earn: pd.DataFrame, beat_th: float, miss_th: float, audit: Counter) -> pd.DataFrame:
    """Surprise = (actual - estimate) / |estimate|.  beat > +2%, miss < -2%, else in-line."""
    e = earn.drop_duplicates(subset=["ticker", "announce_date"]).copy()
    audit["raw earnings rows"] = len(e)
    e = e.dropna(subset=["eps_est", "eps_act"])
    audit["dropped: missing estimate or actual (incl. future reports)"] = audit["raw earnings rows"] - len(e)
    small = e["eps_est"].abs() < MIN_ABS_ESTIMATE
    audit[f"dropped: |consensus EPS| < ${MIN_ABS_ESTIMATE:.2f}"] = int(small.sum())
    e = e[~small].copy()

    e["surprise"] = (e["eps_act"] - e["eps_est"]) / e["eps_est"].abs()
    e["label"] = np.where(e["surprise"] > beat_th, "beat", np.where(e["surprise"] < miss_th, "miss", "inline"))
    return e


def assign_day0(e: pd.DataFrame, cal: pd.DatetimeIndex) -> pd.DataFrame:
    """Day 0 = the first trading day whose CLOSE already reflects the announcement.
       before open / during hours -> same day.   after close (or time unknown) -> next trading day."""
    e = e.copy()
    hr = e["announce_hour"]
    after = hr.isna() | (hr >= AFTER_CLOSE_HOUR)
    e["timing"] = np.where(hr.isna(), "unknown (assumed after close)",
                   np.where(hr >= AFTER_CLOSE_HOUR, "after close",
                   np.where(hr < OPEN_HOUR, "before open", "during hours")))
    pos = []
    for d, a in zip(e["announce_date"], after):
        pos.append(cal.searchsorted(d, side="right" if a else "left"))
    e["day0_pos"] = pos
    return e


def compute_abnormal_returns(events: pd.DataFrame, rets: pd.DataFrame, cal: pd.DatetimeIndex, audit: Counter,
                             sector_map: dict, factors: pd.DataFrame | None = None, prices: pd.DataFrame | None = None):
    """For each event build the abnormal-return path from day -PRE_DAYS to day +POST_DAYS.

    abnormal return (AR) on a day = actual stock return - "normal" return
    cumulative abnormal return (CAR) = AR added up over the days of the window.
    Events are dropped if the price data around them looks broken: a daily move above +100% or
    below -90%, or a price under $1 (free data has glitches around bankruptcies, relistings
    and IPOs that would otherwise swamp the averages).
    The sector and Fama-French versions are left blank for an event when their data doesn't
    cover it (e.g. the XLC sector ETF only starts in 2018), rather than dropping the event.
    """
    idx = {t: i for i, t in enumerate(range(-PRE_DAYS, POST_DAYS + 1))}
    bench = rets[BENCH].to_numpy()
    if factors is not None:
        f = factors.reindex(cal)
        fx = f[["Mkt-RF", "SMB", "HML", "Mom"]].to_numpy(float)
        rf = f["RF"].to_numpy(float)
    methods = [m for m in METHODS if not m.startswith("ff4") or factors is not None]
    nan_path = np.full(PRE_DAYS + POST_DAYS + 1, np.nan)
    keep, out_rows, paths = [], [], {m: [] for m in methods}
    for i, ev in events.iterrows():
        p0 = int(ev["day0_pos"])
        lo_est, hi_est = p0 + EST_WINDOW[0], p0 + EST_WINDOW[1]
        lo_ev, hi_ev = p0 - PRE_DAYS, p0 + POST_DAYS
        if ev["ticker"] not in rets.columns:
            audit["dropped: no price data for the stock"] += 1
            continue
        if hi_ev >= len(cal):
            audit["dropped: fewer than 20 trading days of data after day 0"] += 1
            continue
        if lo_est < 1:
            audit["dropped: not enough price history before the event"] += 1
            continue
        assert hi_est < lo_ev, "LOOKAHEAD GUARD: estimation window must end before the event window starts"
        s = rets[ev["ticker"]].to_numpy()
        w = s[lo_est:hi_ev + 1]
        lvl = prices[ev["ticker"]].to_numpy()[lo_est:hi_ev + 1] if prices is not None else np.array([np.inf])
        if (np.nanmax(w, initial=0) > MAX_DAILY_UP or np.nanmin(w, initial=0) < MAX_DAILY_DOWN
                or np.nanmin(lvl, initial=np.inf) < MIN_PRICE):
            audit["dropped: suspect price data (daily move above +100% or below -90%, or price under $1)"] += 1
            continue
        sec_name = sector_map.get(ev["ticker"], BENCH)
        sec = rets[sec_name].to_numpy() if sec_name in rets.columns else bench

        y, x = s[lo_est:hi_est + 1], bench[lo_est:hi_est + 1]
        ok = ~np.isnan(y) & ~np.isnan(x)
        if ok.sum() < MIN_EST_OBS:
            audit["dropped: too few valid days to estimate beta"] += 1
            continue
        yv, xv = y[ok], x[ok]
        beta = np.cov(xv, yv, ddof=1)[0, 1] / np.var(xv, ddof=1)
        alpha = yv.mean() - beta * xv.mean()

        ys, xs, ss = s[lo_ev:hi_ev + 1], bench[lo_ev:hi_ev + 1], sec[lo_ev:hi_ev + 1]
        if np.isnan(ys).any() or np.isnan(xs).any():
            audit["dropped: missing prices inside the event window"] += 1
            continue
        ar = {"mm": ys - (alpha + beta * xs), "ma": ys - xs, "sa": ys - ss, "bo": ys - beta * xs}

        if factors is not None:
            fe, re_ = fx[lo_est:hi_est + 1], rf[lo_est:hi_est + 1]
            okf = ok & ~np.isnan(fe).any(axis=1) & ~np.isnan(re_)
            fw, rw = fx[lo_ev:hi_ev + 1], rf[lo_ev:hi_ev + 1]
            if okf.sum() >= MIN_EST_OBS and not np.isnan(fw).any() and not np.isnan(rw).any():
                X = np.column_stack([np.ones(okf.sum()), fe[okf]])
                coef = np.linalg.lstsq(X, y[okf] - re_[okf], rcond=None)[0]
                ar["ff4"] = (ys - rw) - (coef[0] + fw @ coef[1:])
                ar["ff4z"] = (ys - rw) - fw @ coef[1:]
            else:
                ar["ff4"] = ar["ff4z"] = nan_path

        row = {"beta": beta}
        for m, a in ar.items():
            cum = np.cumsum(a)
            rebased = cum - cum[idx[-1]]
            paths[m].append(rebased)
            for k in HORIZONS:
                row[f"{m}_car0_{k}"] = rebased[idx[k]]
                row[f"{m}_car1_{k}"] = rebased[idx[k]] - rebased[idx[0]]
            row[f"{m}_ear"] = rebased[idx[0]] - rebased[idx[-2]]
        keep.append(i)
        out_rows.append(row)
    ev2 = events.loc[keep].copy()
    ev2 = pd.concat([ev2.reset_index(drop=True), pd.DataFrame(out_rows)], axis=1)
    ev2["day0_date"] = cal[ev2["day0_pos"].astype(int)]
    paths = {m: np.vstack(v) for m, v in paths.items()}
    return ev2, paths


def t_one(x):
    """One-sample t-test: is the average different from zero?"""
    x = np.asarray(x, float)
    if len(x) < 3:
        return np.nan, np.nan
    t, p = stats.ttest_1samp(x, 0.0)
    return float(t), float(p)


def t_diff(a, b):
    """Welch two-sample t-test: are the two averages different from EACH OTHER?"""
    if len(a) < 3 or len(b) < 3:
        return np.nan, np.nan
    t, p = stats.ttest_ind(a, b, equal_var=False)
    return float(t), float(p)


def summary_table(ev: pd.DataFrame, method: str, start: int) -> pd.DataFrame:
    rows = []
    for k in HORIZONS:
        col = f"{method}_car{start}_{k}"
        b = ev.loc[ev["label"] == "beat", col].to_numpy()
        m = ev.loc[ev["label"] == "miss", col].to_numpy()
        tb, pb = t_one(b)
        tm, pm = t_one(m)
        td, pd_ = t_diff(b, m)
        rows.append({"window": f"CAR[{start},{k}]", "k": k,
                     "n_beat": len(b), "mean_beat": b.mean(), "median_beat": np.median(b), "t_beat": tb, "p_beat": pb,
                     "n_miss": len(m), "mean_miss": m.mean(), "median_miss": np.median(m), "t_miss": tm, "p_miss": pm,
                     "spread": b.mean() - m.mean(), "t_spread": td, "p_spread": pd_})
    return pd.DataFrame(rows)


def season_test(ev: pd.DataFrame, col: str) -> dict:
    """Clustered check. Events in the same earnings season share market shocks, so they are not
    fully independent. Average within each calendar quarter first, then t-test across quarters."""
    d = ev[ev["label"].isin(["beat", "miss"])].copy()
    d["season"] = d["day0_date"].dt.to_period("Q")
    pv = d.groupby(["season", "label"])[col].mean().unstack()
    res = {"n_seasons": int(len(pv))}
    for g in ("beat", "miss"):
        if g in pv:
            res[f"mean_{g}"] = pv[g].mean()
            res[f"t_{g}"], res[f"p_{g}"] = t_one(pv[g].dropna())
    if {"beat", "miss"} <= set(pv.columns):
        sp = (pv["beat"] - pv["miss"]).dropna()
        res["mean_spread"] = sp.mean()
        res["t_spread"], res["p_spread"] = t_one(sp)
        res["n_seasons"] = int(len(sp))
    return res


def surprise_regression(ev: pd.DataFrame, method: str) -> pd.DataFrame:
    """Regress CAR on the surprise itself rather than the beat/miss bucket, so every
    classified event counts (not just the ones past the +/-2% threshold). Surprise is
    clipped to +/-SURPRISE_CLIP first: a handful of near-zero-EPS quarters otherwise
    produce surprises in the hundreds of percent and dominate the line."""
    rows = []
    for k in (5, 20):
        col = f"{method}_car1_{k}"
        d = ev.dropna(subset=["surprise", col])
        x_raw = d["surprise"].to_numpy()
        x = np.clip(x_raw, -SURPRISE_CLIP, SURPRISE_CLIP)
        y = d[col].to_numpy()
        reg = stats.linregress(x, y)
        rows.append({"window": f"CAR[1,{k}]", "k": k, "n": len(d),
                     "n_clipped": int((np.abs(x_raw) > SURPRISE_CLIP).sum()),
                     "slope": reg.slope, "r2": reg.rvalue ** 2, "p": reg.pvalue})
    return pd.DataFrame(rows)


def robustness_checks(ev: pd.DataFrame) -> pd.DataFrame:
    rows = []

    def add(check, variant, col, b, m):
        b, m = b[~np.isnan(b)], m[~np.isnan(m)]
        t, p = t_diff(b, m)
        rows.append({"check": check, "variant": variant, "window": col.split("_", 1)[1],
                     "n_beat": len(b), "n_miss": len(m), "mean_beat": np.mean(b), "mean_miss": np.mean(m),
                     "spread": np.mean(b) - np.mean(m), "t_spread": t, "p_spread": p})


    for meth, desc in METHODS.items():
        if f"{meth}_car1_5" not in ev.columns:
            continue
        for k in (5, 20):
            col = f"{meth}_car1_{k}"
            add("abnormal-return definition", desc.split("  ")[0], col,
                ev.loc[ev.label == "beat", col].to_numpy(float), ev.loc[ev.label == "miss", col].to_numpy(float))

    col = f"{PRIMARY}_car1_20"
    for th in (0.02, 0.05, 0.10):
        add("beat/miss threshold", f"+/-{th:.0%}", col,
            ev.loc[ev.surprise > th, col].to_numpy(), ev.loc[ev.surprise < -th, col].to_numpy())

    cut = ev["day0_date"].sort_values().iloc[len(ev) // 2]
    for name, sub in (("first half", ev[ev.day0_date < cut]), ("second half", ev[ev.day0_date >= cut])):
        add("sub-period", f"{name} (to/from {cut.date()})", col,
            sub.loc[sub.label == "beat", col].to_numpy(), sub.loc[sub.label == "miss", col].to_numpy())

    lo, hi = ev[col].quantile([0.01, 0.99])
    wz = ev[col].clip(lo, hi)
    add("outliers", "CARs winsorized at the 1st/99th percentile", col,
        wz[ev.label == "beat"].to_numpy(float), wz[ev.label == "miss"].to_numpy(float))
    bo = "bo_car1_20"
    if bo in ev.columns:
        lo, hi = ev[bo].quantile([0.01, 0.99])
        wz = ev[bo].clip(lo, hi)
        add("outliers", "alpha set to zero, winsorized at 1st/99th percentile", bo,
            wz[ev.label == "beat"].to_numpy(float), wz[ev.label == "miss"].to_numpy(float))

    known = ev[~ev.timing.str.startswith("unknown")]
    add("timing", "only events with a known announcement time", col,
        known.loc[known.label == "beat", col].to_numpy(), known.loc[known.label == "miss", col].to_numpy())
    return pd.DataFrame(rows)


def make_chart(paths: np.ndarray, ev: pd.DataFrame, out_png: Path, watermark: str | None):
    T = np.arange(-PRE_DAYS, POST_DAYS + 1)
    lab = ev["label"].to_numpy()
    fig, ax = plt.subplots(figsize=(10, 6.4), dpi=160)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    ends = {}
    for label, color, name in (("beat", BLUE, "Beats"), ("miss", ORANGE, "Misses")):
        P = paths[lab == label] * 100
        n = len(P)
        mean = P.mean(axis=0)
        se = P.std(axis=0, ddof=1) / np.sqrt(n)
        ax.fill_between(T, mean - 1.96 * se, mean + 1.96 * se, color=color, alpha=0.12, lw=0)
        ax.plot(T, mean, color=color, lw=2, solid_capstyle="round", label=name)
        ax.plot([T[-1]], [mean[-1]], "o", ms=8, color=color, mec=SURFACE, mew=2, zorder=5)
        ends[label] = (mean, n)
    ax.axhline(0, color=AXIS, lw=1)
    ax.axvline(0, color=AXIS, lw=1)
    ymax = ax.get_ylim()[1]
    ax.text(0.25, ymax, "Day 0: first close that\nreflects the results", ha="left", va="top", fontsize=9, color=MUTED)
    ax.grid(axis="y", color=GRID, lw=1)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(colors=MUTED, length=0, labelsize=10)
    ax.set_xlabel("Trading days relative to the earnings reaction (day 0)", color=INK2, fontsize=10.5, labelpad=8)
    ax.set_ylabel("Cumulative abnormal return", color=INK2, fontsize=10.5)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%" if v else "0%"))
    ax.set_xticks(range(-PRE_DAYS, POST_DAYS + 1, 5))
    ax.set_xlim(-PRE_DAYS, POST_DAYS + 3.5)

    (mb, nb), (mm_, nm) = ends["beat"], ends["miss"]
    i0 = PRE_DAYS
    for mean, txt in ((mb, f"Beats {mb[-1]:+.2f}%"), (mm_, f"Misses {mm_[-1]:+.2f}%")):
        ax.text(POST_DAYS + 0.6, mean[-1], txt, va="center", ha="left", fontsize=10, color=INK)
    leg = ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.93), frameon=False, fontsize=10, labelcolor=INK2)
    for h in leg.get_lines():
        h.set_linewidth(2)

    fig.text(0.075, 0.955, "After an earnings surprise, do stocks keep drifting?", fontsize=15,
             fontweight="semibold", color=INK, ha="left")
    drift_b = (mb[-1] - mb[i0]); drift_m = (mm_[-1] - mm_[i0])
    fig.text(0.075, 0.915,
             f"Average cumulative abnormal return. Drift after day 0 (days +1 to +{POST_DAYS}): "
             f"beats {drift_b:+.2f}%, misses {drift_m:+.2f}%", fontsize=10.5, color=INK2, ha="left")
    fig.text(0.075, 0.015,
             "Abnormal return = stock return minus beta-adjusted S&P 500 return (beta estimated only from data before the event).\n"
             f"Shaded bands = 95% confidence interval of the average. n = {nb} beats, {nm} misses; in-line reports (|surprise| <= {BEAT_THRESHOLD:.0%}) excluded.",
             fontsize=8.5, color=MUTED, ha="left", va="bottom")
    if watermark:
        fig.text(0.5, 0.5, watermark, fontsize=30, color="#b0aea5", alpha=0.35, ha="center", va="center", rotation=25)
    fig.subplots_adjust(left=0.09, right=0.93, top=0.86, bottom=0.17)
    fig.savefig(out_png, facecolor=SURFACE)
    plt.close(fig)


def pct(x, d=2):
    return "n/a" if pd.isna(x) else f"{x * 100:+.{d}f}%"


def pv(p):
    return "n/a" if pd.isna(p) else ("<0.001" if p < 0.001 else f"{p:.3f}")


def peq(p):
    """'p = 0.012' or 'p < 0.001' for use inside sentences."""
    return "p n/a" if pd.isna(p) else ("p < 0.001" if p < 0.001 else f"p = {p:.3f}")


def stars(p):
    return "" if pd.isna(p) else "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""


def results_markdown(ev, tab1, tab0, seas, robust, reg, audit, universe_n, run_label, cfg) -> str:
    n_beat, n_miss = int((ev.label == "beat").sum()), int((ev.label == "miss").sum())
    n_in = int((ev.label == "inline").sum())
    n_co = ev.loc[ev.label.isin(["beat", "miss"]), "ticker"].nunique()
    d0, d1 = ev.day0_date.min().date(), ev.day0_date.max().date()
    L = []
    L.append(f"_{run_label}_\n")
    L.append(f"**Sample: {n_beat + n_miss} usable events ({n_beat} beats, {n_miss} misses) across {n_co} companies** "
             f"(of {universe_n} in the universe), reactions from {d0} to {d1}. "
             f"A further {n_in} in-line reports (|surprise| <= {cfg['beat']:.0%}) were excluded by design.\n")

    def block(tab, title, note):
        L.append(f"**{title}**  \n{note}\n")
        L.append("| Window | Beats: avg | t-stat | p | Misses: avg | t-stat | p | Beat minus miss | t-stat | p |")
        L.append("|---|---|---|---|---|---|---|---|---|---|")
        for _, r in tab.iterrows():
            L.append(f"| {r.window} | {pct(r.mean_beat)} | {r.t_beat:.2f} | {pv(r.p_beat)}{stars(r.p_beat)} | "
                     f"{pct(r.mean_miss)} | {r.t_miss:.2f} | {pv(r.p_miss)}{stars(r.p_miss)} | "
                     f"{pct(r.spread)} | {r.t_spread:.2f} | {pv(r.p_spread)}{stars(r.p_spread)} |")
        L.append("")

    block(tab1, "Table 1 - Post-announcement DRIFT (starts at the close of day 0; the headline result)",
          "Average cumulative abnormal return from the day after the reaction. `***` p<0.01, `**` p<0.05, `*` p<0.10.")
    block(tab0, "Table 2 - Full reaction window (includes the day-0 jump)",
          "Shown for context: this mostly measures the immediate price reaction, which is NOT the anomaly.")

    L.append(f"**Table 3 - Continuous surprise regression (every classified event, not just beat/miss)**  \n"
             f"CAR[1,k] regressed on the surprise itself, clipped to +/-{SURPRISE_CLIP:.0%} so a few near-zero-EPS "
             f"quarters with huge percentage surprises don't dominate the line. A positive slope means bigger "
             f"surprises are followed by more drift in the same direction.\n")
    L.append("| Window | n | n clipped | CAR per +10pp surprise | R-squared | p |")
    L.append("|---|---|---|---|---|---|")
    for _, x in reg.iterrows():
        L.append(f"| {x.window} | {int(x.n)} | {int(x.n_clipped)} | {pct(x.slope * 0.10)} | {x.r2:.3f} | "
                 f"{pv(x.p)}{stars(x.p)} |")
    L.append("")

    r = tab1[tab1.k == POST_DAYS].iloc[0]
    L.append("**Plain-English verdict (generated automatically from the numbers above)**\n")
    v = []
    v.append(f"Over the 20 trading days after the reaction, beats moved {pct(r.mean_beat)} versus the market-adjusted "
             f"norm (t = {r.t_beat:.2f}, {peq(r.p_beat)}) - "
             f"{'statistically distinguishable from zero' if r.p_beat < 0.05 else 'NOT statistically distinguishable from zero'} at the 5% level.")
    v.append(f"Misses moved {pct(r.mean_miss)} (t = {r.t_miss:.2f}, {peq(r.p_miss)}) - "
             f"{'statistically distinguishable from zero' if r.p_miss < 0.05 else 'NOT statistically distinguishable from zero'} at the 5% level.")
    if r.p_spread >= 0.05:
        gap_verdict = "we cannot conclude the two groups drift differently at the 5% level"
    elif r.spread > 0:
        gap_verdict = "the two groups do drift differently at the 5% level, in the direction PEAD predicts"
    else:
        gap_verdict = ("the gap is significant at the 5% level but in the opposite direction to PEAD "
                       "(see Table 6b before reading anything into this)")
    v.append(f"The beat-minus-miss gap was {pct(r.spread)} (t = {r.t_spread:.2f}, {peq(r.p_spread)}), i.e. {gap_verdict}.")
    sp = seas
    if not pd.isna(sp.get("p_spread", np.nan)):
        v.append(f"Robustness - clustering by earnings season ({sp['n_seasons']} quarters): the 20-day gap is "
                 f"{pct(sp['mean_spread'])} (t = {sp['t_spread']:.2f}, {peq(sp['p_spread'])}) - "
                 f"{'still significant' if sp['p_spread'] < 0.05 else 'not significant'} at 5%.")
    rg = reg[reg.k == POST_DAYS].iloc[0]
    v.append(f"Using the surprise size directly instead of the beat/miss split (Table 3, {int(rg.n)} events): "
             f"a +10 percentage point larger surprise is followed by {pct(rg.slope * 0.10)} of extra 20-day CAR "
             f"(R-squared {rg.r2:.3f}, {peq(rg.p)}) - "
             f"{'a real relationship' if rg.p < 0.05 else 'not distinguishable from no relationship'} at the 5% level.")
    L.append("\n".join(f"- {s}" for s in v) + "\n")

    L.append("**Robustness checks** (20-day and 5-day drift, beat minus miss)\n")
    L.append("| Check | Variant | Window | n beats | n misses | Beat minus miss | t-stat | p |")
    L.append("|---|---|---|---|---|---|---|---|")
    for _, x in robust.iterrows():
        L.append(f"| {x.check} | {x.variant} | {x.window} | {x.n_beat} | {x.n_miss} | {pct(x.spread)} | "
                 f"{x.t_spread:.2f} | {pv(x.p_spread)}{stars(x.p_spread)} |")
    L.append("")
    L.append("**Data audit** (how many events were removed, and why)\n")
    for k, v_ in audit.items():
        L.append(f"- {k}: {v_}")
    L.append("")
    return "\n".join(L)


def inject_into_readme(readme: Path, md: str):
    a, b = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"
    if not readme.exists():
        return False
    txt = readme.read_text(encoding="utf-8")
    if a not in txt or b not in txt:
        return False
    head, rest = txt.split(a, 1)
    _, tail = rest.split(b, 1)
    readme.write_text(f"{head}{a}\n{md}\n{b}{tail}", encoding="utf-8")
    return True


def run_extra_analyses(ev: pd.DataFrame, paths: dict, rets: pd.DataFrame) -> dict:
    col20, col5 = f"{PRIMARY}_car1_20", f"{PRIMARY}_car1_5"
    ycols = [col5, col20]
    x = {}
    ev = ev.assign(quarter=ev["day0_date"].dt.to_period("Q").astype(str))
    x["reg_ear"] = xa.regress(ev, f"{PRIMARY}_ear", ycols, clip=0.20, scale=0.05, cluster="quarter")
    x["reg_sue"] = xa.regress(ev, "sue", ycols, clip=5.0, scale=1.0, cluster="quarter")
    ear = f"{PRIMARY}_ear"
    x["ear_by_year"] = pd.concat([xa.regress(g, ear, [col20], clip=0.20, scale=0.05).assign(year=y)
                                  for y, g in ev.groupby(ev["day0_date"].dt.year)], ignore_index=True)
    loo = xa.leave_one_out_slopes(ev, ear, col20, "ticker", clip=0.20, scale=0.05)
    x["ear_leave_one_out"] = (loo.min(), loo.max())
    x["bucket_ear"] = xa.bucket_test(ev, f"{PRIMARY}_ear", col20, 0.02, -0.02)
    x["bucket_sue"] = xa.bucket_test(ev, "sue", col20, 1.0, -1.0)

    signals = {
        "EPS beat / miss": np.where(ev.label == "beat", 1, np.where(ev.label == "miss", -1, 0)),
        "Day-0 reaction (+/-2%)": np.where(ev[f"{PRIMARY}_ear"] > 0.02, 1, np.where(ev[f"{PRIMARY}_ear"] < -0.02, -1, 0)),
        "Seasonal SUE (+/-1)": np.where(ev["sue"] > 1, 1, np.where(ev["sue"] < -1, -1, 0)),
    }
    port_rows, port_series = [], {}
    for name, side in signals.items():
        summ, ser = xa.calendar_time_portfolio(ev, pd.Series(side), rets, BENCH, POST_DAYS)
        if summ is None:
            continue
        port_rows.append({"signal": name, "positions": int((side != 0).sum()), **summ})
        port_series[name] = ser
    x["portfolio"] = pd.DataFrame(port_rows)
    x["portfolio_series"] = port_series
    sens = []
    for k in (1, 3, 5, 10, 20):
        row = {"min_positions": k}
        for name, side in signals.items():
            summ, _ = xa.calendar_time_portfolio(ev, pd.Series(side), rets, BENCH, POST_DAYS, min_positions=k)
            if summ is not None:
                row[f"{name}|sharpe"], row[f"{name}|t"] = summ["sharpe"], summ["t_nw"]
                row[f"{name}|invested"] = summ["pct_days_invested"]
        sens.append(row)
    x["portfolio_sensitivity"] = pd.DataFrame(sens)

    b = ev.loc[ev.label == "beat", col20].to_numpy(float)
    m = ev.loc[ev.label == "miss", col20].to_numpy(float)
    se = np.sqrt(b.var(ddof=1) / len(b) + m.var(ddof=1) / len(m))
    x["mde_spread20"] = xa.Z_POWER * se

    x["alpha_check"] = alpha_check(ev)
    x["timing"] = xa.timing_diagnostic(ev, paths[PRIMARY], PRE_DAYS)
    x["by_year"] = xa.by_period(ev, col20, ev["day0_date"].dt.year, "year")
    if ev["group"].nunique() > 1:
        x["by_group"] = xa.by_period(ev, col20, ev["group"], "group")
        x["by_group_bo"] = xa.by_period(ev, "bo_car1_20", ev["group"], "group")
    return x


def alpha_check(ev: pd.DataFrame) -> pd.DataFrame:
    """The market model subtracts each stock's average extra return from the year before the
    event (alpha). Over 20 days that adds up, and it differs between groups: stocks with good
    news have usually been doing well already. This compares every definition of abnormal
    return, with and without that alpha term, on the main tests."""
    q = ev["day0_date"].dt.to_period("Q").astype(str)
    rows = []
    for m, desc in METHODS.items():
        col = f"{m}_car1_20"
        if col not in ev.columns:
            continue
        d = ev.dropna(subset=[col])
        b = d.loc[d.label == "beat", col].to_numpy(float)
        mi = d.loc[d.label == "miss", col].to_numpy(float)
        t, p = t_diff(b, mi)
        per_q = d[d.label.isin(["beat", "miss"])].groupby([q, "label"])[col].mean().unstack().dropna()
        tq, pq = t_one((per_q["beat"] - per_q["miss"]).to_numpy())
        sue = xa.bucket_test(d, "sue", col, 1.0, -1.0)
        ear = xa.regress(d.assign(quarter=q), f"{m}_ear", [col], clip=0.20, scale=0.05, cluster="quarter")
        rows.append({"method": desc.split("  ")[0], "uses_alpha": m in ("mm", "ff4"), "gap": b.mean() - mi.mean(),
                     "t_gap": t, "p_gap": p, "p_gap_quarters": pq,
                     "sue_gap": sue.get("spread", np.nan), "p_sue": sue.get("p", np.nan),
                     "ear_effect": ear.effect.iloc[0] if len(ear) else np.nan,
                     "p_ear_cluster": ear.p_cluster.iloc[0] if len(ear) else np.nan})
    return pd.DataFrame(rows)


def multiple_testing(tab1, reg, robust, seas, extra) -> pd.DataFrame:
    fam = []
    for _, r in tab1.iterrows():
        fam += [(f"{r.window} beats vs 0", r.p_beat), (f"{r.window} misses vs 0", r.p_miss),
                (f"{r.window} beat minus miss", r.p_spread)]
    for _, r in reg.iterrows():
        fam.append((f"EPS surprise regression {r.window}", r.p))
    for key, name in (("reg_ear", "Day-0 reaction regression"), ("reg_sue", "Seasonal SUE regression")):
        for _, r in extra[key].iterrows():
            fam.append((f"{name} {'CAR[1,5]' if r.y.endswith('_5') else 'CAR[1,20]'} (clustered)", r.p_cluster))
    for key, name in (("bucket_ear", "Day-0 reaction buckets"), ("bucket_sue", "Seasonal SUE buckets")):
        if "p" in extra[key]:
            fam.append((f"{name} CAR[1,20]", extra[key]["p"]))
    for _, r in extra["portfolio"].iterrows():
        fam.append((f"Calendar-time portfolio: {r.signal}", 2 * stats.norm.sf(abs(r.t_nw))))
    for _, r in robust.iterrows():
        fam.append((f"Robustness: {r.variant} {r.window}", r.p_spread))
    if not pd.isna(seas.get("p_spread", np.nan)):
        fam.append(("Quarter-clustered gap CAR[1,20]", seas["p_spread"]))
    df = pd.DataFrame(fam, columns=["test", "p"]).dropna()
    df["p_holm"] = xa.holm(df.p)
    df["q_bh"] = xa.benjamini_hochberg(df.p)
    return df.sort_values("p").reset_index(drop=True)


def extra_markdown(x: dict, mt: pd.DataFrame) -> str:
    L = []
    L.append("**Table 4 - Surprise measures that don't depend on analyst consensus**  \n"
             "Day-0 reaction = abnormal return on days -1 and 0 (the market's own verdict on the news). "
             "Seasonal SUE = change in EPS versus the same quarter a year earlier, divided by how much that "
             "change usually varies for the stock. Drift is still measured from day +1, so neither overlaps "
             "the drift window. Effects are the extra drift for a +5pp day-0 reaction and for +1 SUE. "
             "The clustered p-value allows for events in the same quarter sharing shocks and is the one to trust.\n")
    L.append("| Measure | Window | n | Effect | R-squared | p (simple) | p (clustered by quarter) | "
             "Smallest effect detectable (clustered) |")
    L.append("|---|---|---|---|---|---|---|---|")
    for key, name in (("reg_ear", "Day-0 reaction (per +5pp)"), ("reg_sue", "Seasonal SUE (per +1)")):
        for _, r in x[key].iterrows():
            w = "CAR[1,5]" if r.y.endswith("_5") else "CAR[1,20]"
            L.append(f"| {name} | {w} | {int(r.n)} | {pct(r.effect)} | {r.r2:.3f} | {pv(r.p)}{stars(r.p)} | "
                     f"{pv(r.p_cluster)}{stars(r.p_cluster)} | {abs(r.mde_cluster) * 100:.2f}% |")
    L.append("")
    L.append("| Bucket test, CAR[1,20] | n good news | n bad news | Good minus bad | t-stat | p |")
    L.append("|---|---|---|---|---|---|")
    for key, name in (("bucket_ear", "Day-0 reaction above +2% vs below -2%"),
                      ("bucket_sue", "SUE above +1 vs below -1")):
        r = x[key]
        if "p" in r:
            L.append(f"| {name} | {r['n_hi']} | {r['n_lo']} | {pct(r['spread'])} | {r['t']:.2f} | "
                     f"{pv(r['p'])}{stars(r['p'])} |")
    L.append("")

    lo, hi = x["ear_leave_one_out"]
    L.append(f"Day-0 reaction effect on CAR[1,20] (per +5pp) by year, and leaving out one company at a time "
             f"(range {pct(lo)} to {pct(hi)}):\n")
    L.append("| Year | n | Effect | p |")
    L.append("|---|---|---|---|")
    for _, r in x["ear_by_year"].iterrows():
        L.append(f"| {int(r.year)} | {int(r.n)} | {pct(r.effect)} | {pv(r.p)}{stars(r.p)} |")
    L.append("")

    L.append("**Table 5 - Calendar-time long-short portfolio (could you trade it?)**  \n"
             "Buy good-news stocks and short bad-news stocks at the close of day 0, hold to day +20, each "
             "position hedged with beta x SPY. One return per trading day, so overlapping events and shared "
             "market shocks are handled properly; t-stat uses Newey-West standard errors. Costs are per side "
             "on the stock trades. On days with fewer than 5 open positions the portfolio holds cash.\n")
    L.append("| Signal | Positions | Days invested | Ann. return (gross) | Sharpe (gross) | t-stat | "
             "Breakeven cost | Sharpe at 5bp | Sharpe at 10bp |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for _, r in x["portfolio"].iterrows():
        be = "n/a (loses before costs)" if r.breakeven_bps <= 0 else f"{r.breakeven_bps:.1f}bp"
        L.append(f"| {r.signal} | {r.positions} | {r.pct_days_invested:.0%} | {pct(r.ann_return)} | "
                 f"{r.sharpe:.2f} | {r.t_nw:.2f} | {be} | {r.sharpe_net_5bp:.2f} | {r.sharpe_net_10bp:.2f} |")
    L.append("")

    sens = x["portfolio_sensitivity"]
    names = [c.split("|")[0] for c in sens.columns if c.endswith("|sharpe")]
    L.append("How much do the portfolio results depend on the cash rule? Sharpe (t-stat) for different minimum "
             "numbers of open positions, with the share of days invested. If these swing around, the portfolio "
             "is too thin to draw conclusions from.\n")
    L.append("| Minimum positions | " + " | ".join(names) + " |")
    L.append("|---|" + "---|" * len(names))
    for _, r in sens.iterrows():
        cells = [f"{r[f'{n}|sharpe']:.2f} ({r[f'{n}|t']:.2f}), {r[f'{n}|invested']:.0%} invested" for n in names]
        L.append(f"| {int(r.min_positions)} | " + " | ".join(cells) + " |")
    L.append("")

    L.append(f"**Statistical power.** With these sample sizes, the smallest 20-day beat-minus-miss gap the test "
             f"would detect 80% of the time (at the 5% level) is {x['mde_spread20'] * 100:.2f}%. Smaller "
             f"effects could exist and go unnoticed.\n")

    n_raw = int((mt.p < 0.05).sum())
    L.append(f"**Table 6 - Multiple-testing check.** {len(mt)} tests in total; {n_raw} have p < 0.05 before "
             f"correction (about {len(mt) * 0.05:.1f} would be expected by chance alone). After Holm correction "
             f"{int((mt.p_holm < 0.05).sum())} remain; after Benjamini-Hochberg {int((mt.q_bh < 0.05).sum())} remain. "
             f"Smallest five p-values:\n")
    L.append("| Test | p | Holm-adjusted p | BH q-value |")
    L.append("|---|---|---|---|")
    for _, r in mt.head(5).iterrows():
        L.append(f"| {r.test} | {pv(r.p)} | {pv(r.p_holm)} | {pv(r.q_bh)} |")
    L.append("")

    L.append("**Table 6b - Does the market model's alpha term change the answer?** The market model subtracts "
             "each stock's average extra return over the year before the event (alpha). Over a 20-day window that "
             "adds up, and good-news stocks have usually been doing well already, so it can manufacture a negative "
             "drift. Each row is a different definition of abnormal return; 20-day drift throughout.\n")
    L.append("| Abnormal return | Uses alpha | Beat minus miss | p | p (by quarter) | SUE > +1 minus SUE < -1 | p | "
             "Day-0 reaction effect (per +5pp) | p (clustered) |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for _, r in x["alpha_check"].iterrows():
        L.append(f"| {r.method} | {'yes' if r.uses_alpha else 'no'} | {pct(r.gap)} | {pv(r.p_gap)}{stars(r.p_gap)} | "
                 f"{pv(r.p_gap_quarters)} | {pct(r.sue_gap)} | {pv(r.p_sue)}{stars(r.p_sue)} | {pct(r.ear_effect)} | "
                 f"{pv(r.p_ear_cluster)}{stars(r.p_ear_cluster)} |")
    L.append("")

    L.append("**Table 7 - Is day 0 in the right place?** Average size of the abnormal return (ignoring sign) on "
             "each day. If the timing rule works, day 0 should stand out.\n")
    t = x["timing"]
    days = [c for c in t.columns if c.startswith("day")]
    L.append("| Timing | n | " + " | ".join(days) + " | Peak |")
    L.append("|" + "---|" * (len(days) + 3))
    for _, r in t.iterrows():
        L.append(f"| {r.timing} | {r.n} | " + " | ".join(f"{r[d] * 100:.2f}%" for d in days) +
                 f" | day {int(r.peak_day):+d} |")
    L.append("")

    def period_table(df, key, title):
        L.append(title)
        L.append(f"| {key.title()} | n beats | n misses | Beat minus miss | t-stat | p |")
        L.append("|---|---|---|---|---|---|")
        for _, r in df.iterrows():
            k = int(r[key]) if isinstance(r[key], float) and float(r[key]).is_integer() else r[key]
            if "p" in r and not pd.isna(r.get("p")):
                L.append(f"| {k} | {int(r.n_beat)} | {int(r.n_miss)} | {pct(r.spread)} | {r.t:.2f} | "
                         f"{pv(r.p)}{stars(r.p)} |")
            else:
                L.append(f"| {k} | {int(r.n_beat)} | {int(r.n_miss)} | too few misses | | |")
        L.append("")

    period_table(x["by_year"], "year", "**Table 8 - Year by year** (20-day drift, beat minus miss)\n")
    if "by_group" in x:
        period_table(x["by_group"], "group", "**Table 9 - By company size** (index membership at the time; "
                                             "20-day drift, beat minus miss, market model)\n")
        period_table(x["by_group_bo"], "group", "**Table 9b - By company size, alpha set to zero** "
                                                "(see Table 6b for why this matters)\n")
    return "\n".join(L)


def make_portfolio_chart(series: dict, summary: pd.DataFrame, out_png: Path, watermark: str | None):
    """Cumulative return before costs for each signal's long-short portfolio."""
    colors = [BLUE, ORANGE, "#1baf7a"]
    fig, ax = plt.subplots(figsize=(10, 6.4), dpi=160)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    ends = []
    for (name, ser), color in zip(series.items(), colors):
        cum = (np.cumprod(1 + ser["gross"].to_numpy()) - 1) * 100
        sh = summary.set_index("signal").loc[name]
        ax.plot(ser.index, cum, color=color, lw=2, label=f"{name}  (Sharpe {sh.sharpe:.2f}, t = {sh.t_nw:.2f})")
        ax.plot([ser.index[-1]], [cum[-1]], "o", ms=8, color=color, mec=SURFACE, mew=2, zorder=5)
        ends.append([cum[-1], cum[-1], ser.index[-1]])
    lo, hi = ax.get_ylim()
    gap = (hi - lo) * 0.045
    ends.sort(key=lambda e: e[0])
    for i in range(1, len(ends)):
        ends[i][1] = max(ends[i][1], ends[i - 1][1] + gap)
    for value, y, x_end in ends:
        ax.annotate(f"{value:+.0f}%", xy=(x_end, y), xytext=(9, 0), textcoords="offset points",
                    va="center", ha="left", fontsize=10, color=INK)
    ax.axhline(0, color=AXIS, lw=1)
    ax.grid(axis="y", color=GRID, lw=1)
    for sp in ("top", "right", "left", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(colors=MUTED, length=0, labelsize=10)
    ax.set_ylabel("Cumulative return before costs", color=INK2, fontsize=10.5)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%" if v else "0%"))
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), frameon=False, fontsize=9.5, labelcolor=INK2)
    fig.text(0.075, 0.95, "Which definition of 'surprise' can you trade?", fontsize=15,
             fontweight="semibold", color=INK, ha="left")
    fig.text(0.075, 0.905, "Long good news, short bad news, from the close of day 0 to day +20, hedged with beta x SPY",
             fontsize=10.5, color=INK2, ha="left")
    fig.text(0.075, 0.015, "Equal weight across open positions (cash on days with fewer than 5); one return per trading day.\n"
                           "Before transaction costs - see Table 5 for breakeven costs. t-stats use Newey-West standard errors.",
             fontsize=8.5, color=MUTED, ha="left", va="bottom")
    if watermark:
        fig.text(0.5, 0.5, watermark, fontsize=30, color="#b0aea5", alpha=0.35, ha="center", va="center", rotation=25)
    fig.subplots_adjust(left=0.09, right=0.91, top=0.74, bottom=0.13)
    fig.savefig(out_png, facecolor=SURFACE)
    plt.close(fig)


def make_alpha_chart(check: pd.DataFrame, out_png: Path, watermark: str | None):
    """20-day beat-minus-miss gap with a 95% interval for each definition of abnormal return."""
    d = check.dropna(subset=["gap", "t_gap"]).iloc[::-1].reset_index(drop=True)
    se = (d.gap / d.t_gap).abs()
    short = {"market model (beta-adjusted S&P 500)": "Market model",
             "market-adjusted (stock minus S&P 500)": "Stock minus S&P 500",
             "sector-adjusted (stock minus sector ETF)": "Stock minus sector ETF",
             "market model with alpha set to zero (stock minus beta x S&P 500)": "Market model, alpha set to zero",
             "Fama-French 3 factors + momentum": "Fama-French 4-factor",
             "Fama-French 4 factors with alpha set to zero": "Fama-French 4-factor, alpha set to zero"}
    fig, ax = plt.subplots(figsize=(10, 1.6 + 0.62 * len(d)), dpi=160)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    for i, r in d.iterrows():
        color = ORANGE if r.uses_alpha else BLUE
        lo, hi = (r.gap - 1.96 * se[i]) * 100, (r.gap + 1.96 * se[i]) * 100
        ax.plot([lo, hi], [i, i], color=color, lw=2, solid_capstyle="round")
        ax.plot([r.gap * 100], [i], "o", ms=9, color=color, mec=SURFACE, mew=2, zorder=5)
        ax.annotate(f"{r.gap * 100:+.2f}%", xy=(hi, i), xytext=(8, 0), textcoords="offset points",
                    va="center", fontsize=9.5, color=INK)
    ax.set_yticks(range(len(d)))
    ax.set_yticklabels([short.get(m, m) for m in d.method], color=INK2, fontsize=10)
    ax.axvline(0, color=AXIS, lw=1)
    ax.grid(axis="x", color=GRID, lw=1)
    for sp in ("top", "right", "left", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(colors=MUTED, length=0, labelsize=10)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:+.1f}%" if v else "0%"))
    ax.set_xlabel("20-day drift, beats minus misses (dot = estimate, line = 95% interval)", color=INK2, fontsize=10)
    lo_x, hi_x = ax.get_xlim()
    ax.set_xlim(lo_x, hi_x + (hi_x - lo_x) * 0.12)
    ax.plot([], [], "o", color=ORANGE, label="Subtracts the stock's pre-event alpha")
    ax.plot([], [], "o", color=BLUE, label="Alpha set to zero")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2, frameon=False, fontsize=9.5, labelcolor=INK2)
    h = 1.6 + 0.62 * len(d)
    fig.text(0.03, 1 - 0.18 / h, "Does subtracting each stock's pre-event alpha change the answer?", fontsize=14,
             fontweight="semibold", color=INK, ha="left", va="top")
    if watermark:
        fig.text(0.5, 0.5, watermark, fontsize=26, color="#b0aea5", alpha=0.35, ha="center", va="center", rotation=15)
    fig.subplots_adjust(left=0.3, right=0.96, top=1 - 0.95 / h, bottom=0.6 / h)
    fig.savefig(out_png, facecolor=SURFACE)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--universe", choices=["core40", "sp500", "sp1500"], default="core40",
                    help="core40 = the original 40 stocks; sp500 = point-in-time S&P 500; "
                         "sp1500 = sp500 plus today's S&P 400 and 600")
    ap.add_argument("--years", type=int, default=YEARS_BACK, help="years of earnings events to study")
    ap.add_argument("--factors", action="store_true", help="also compute Fama-French 4-factor abnormal returns")
    ap.add_argument("--source", choices=["yfinance", "alphavantage", "csv"], default="yfinance",
                    help="where earnings data comes from for core40 (prices always come from yfinance)")
    ap.add_argument("--earnings-csv", help="path to your own earnings CSV (with --source csv)")
    ap.add_argument("--refresh", action="store_true", help="ignore cached data and re-download")
    ap.add_argument("--selftest", action="store_true", help="run on synthetic data with a planted drift")
    ap.add_argument("--planted-drift", type=float, default=0.0005, help="selftest: daily drift planted after beats/misses")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--beat-threshold", type=float, default=BEAT_THRESHOLD)
    ap.add_argument("--update-readme", action="store_true",
                    help="overwrite the README results section with the raw tables")
    args = ap.parse_args()

    beat_th, miss_th = args.beat_threshold, -args.beat_threshold
    audit: Counter = Counter()
    legacy = args.universe == "core40" and args.years == YEARS_BACK
    if args.selftest:
        out_dir = ROOT / "results_selftest"
    elif legacy and not args.factors:
        out_dir = ROOT / "results"
    else:
        out_dir = ROOT / f"results_{args.universe}_{args.years}y{'_ff' if args.factors else ''}"
    out_dir.mkdir(exist_ok=True)

    factors = None
    n_universe = len(UNIVERSE)
    if args.selftest:
        print(f"SELF-TEST: synthetic data, planted drift = {args.planted_drift:+.4%} per day for {POST_DAYS} days.")
        px, earn = make_synthetic(args.planted_drift, args.seed)
        today = px.index[-1].date()
        uni = Universe("core40", DATA_DIR)
    else:
        today = date.today()
        uni = Universe(args.universe, DATA_DIR, args.refresh)
        start_px = today - timedelta(days=int(365.25 * args.years) + 500)
        if legacy:
            symbols = list(UNIVERSE) + [BENCH] + sorted(set(UNIVERSE.values()))
            px = load_prices(symbols, start_px, today + timedelta(days=1), DATA_DIR / "prices.csv", args.refresh)
            if args.source == "yfinance":
                earn = load_earnings_yfinance(list(UNIVERSE), DATA_DIR / "earnings_yfinance.csv", args.refresh)
            elif args.source == "alphavantage":
                earn = load_earnings_alphavantage(list(UNIVERSE), DATA_DIR / "earnings_alphavantage.csv", args.refresh)
            else:
                earn = load_earnings_csv(args.earnings_csv)
        else:
            window_start = today - timedelta(days=int(365.25 * args.years) + 30)
            tickers = uni.tickers_active_between(window_start, today)
            print(f"Universe {args.universe}: {len(tickers)} tickers were members at some point in the window.")
            n_universe = len(tickers)
            etfs = sorted(set(uni.sector_map.values()) - {BENCH})
            px = load_prices_bulk([BENCH] + etfs + tickers, start_px, today + timedelta(days=1),
                                  DATA_DIR, args.refresh)
            earn = load_earnings_bulk(tickers, DATA_DIR, min(100, args.years * 4 + 16), args.refresh)
        if args.factors:
            try:
                factors = load_ff_factors(DATA_DIR, args.refresh)
            except Exception as exc:
                print(f"  ! Fama-French download failed ({type(exc).__name__}: {str(exc)[:100]}); "
                      f"carrying on without the 4-factor model")

    cal = px[BENCH].dropna().index
    rets = px.reindex(cal).pct_change(fill_method=None)

    sue = xa.seasonal_sue(earn)
    as_of = cal[-1].date()
    event_start = pd.Timestamp(as_of) - pd.DateOffset(years=args.years)
    earn = earn[(earn["announce_date"] >= event_start) & (earn["announce_date"] <= pd.Timestamp(as_of))]
    earn = earn[earn["ticker"].isin(uni.tickers)]
    before = len(earn.drop_duplicates(subset=["ticker", "announce_date"]))
    earn = uni.assign_groups(earn)
    if before - len(earn.drop_duplicates(subset=["ticker", "announce_date"])):
        audit["dropped: stock not in the index on the announcement date"] = \
            before - len(earn.drop_duplicates(subset=["ticker", "announce_date"]))

    events = classify_events(earn, beat_th, miss_th, audit)
    events = assign_day0(events, cal)
    events = events.merge(sue, on=["ticker", "announce_date"], how="left")
    ev, paths = compute_abnormal_returns(events, rets, cal, audit, uni.sector_map, factors, px.reindex(cal))
    if ev.empty:
        sys.exit("No usable events - check the data audit above.")
    audit["events kept for analysis (all labels)"] = len(ev)
    print("\nDATA AUDIT")
    for k, v in audit.items():
        print(f"  {k}: {v}")
    print("\nTiming of announcements:", {k: int(v) for k, v in ev["timing"].value_counts().items()})
    print("Labels:", {k: int(v) for k, v in ev["label"].value_counts().items()})

    tab1 = summary_table(ev, PRIMARY, start=1)
    tab0 = summary_table(ev, PRIMARY, start=0)
    seas = season_test(ev, f"{PRIMARY}_car1_{POST_DAYS}")
    robust = robustness_checks(ev)
    reg = surprise_regression(ev, PRIMARY)
    extra = run_extra_analyses(ev, paths, rets)
    mt = multiple_testing(tab1, reg, robust, seas, extra)

    ev.drop(columns=["day0_pos"]).to_csv(out_dir / "event_level_results.csv", index=False)
    tab1.to_csv(out_dir / "summary_drift_car1_k.csv", index=False)
    tab0.to_csv(out_dir / "summary_full_window_car0_k.csv", index=False)
    robust.to_csv(out_dir / "robustness_checks.csv", index=False)
    reg.to_csv(out_dir / "surprise_regression.csv", index=False)
    pd.concat([extra["reg_ear"], extra["reg_sue"]]).to_csv(out_dir / "alt_surprise_regressions.csv", index=False)
    extra["portfolio"].to_csv(out_dir / "calendar_time_portfolio.csv", index=False)
    mt.to_csv(out_dir / "multiple_testing.csv", index=False)
    extra["timing"].to_csv(out_dir / "timing_check.csv", index=False)
    extra["alpha_check"].to_csv(out_dir / "alpha_check.csv", index=False)
    extra["portfolio_sensitivity"].to_csv(out_dir / "portfolio_sensitivity.csv", index=False)
    extra["by_year"].to_csv(out_dir / "by_year.csv", index=False)
    if "by_group" in extra:
        extra["by_group"].to_csv(out_dir / "by_size_group.csv", index=False)
        extra["by_group_bo"].to_csv(out_dir / "by_size_group_alpha_zero.csv", index=False)

    src = "synthetic" if args.selftest else f"{args.universe}, {args.years} years, yfinance"
    label = ("SYNTHETIC SELF-TEST - NOT REAL MARKET DATA" if args.selftest
             else f"Generated {today}. Data: {src}; window ends {as_of}.")
    md = results_markdown(ev, tab1, tab0, seas, robust, reg, audit, n_universe, label,
                          {"beat": beat_th})
    md = md + "\n" + extra_markdown(extra, mt)
    (out_dir / "results_summary.md").write_text(md, encoding="utf-8")
    wm = "SYNTHETIC SELF-TEST\nNOT REAL DATA" if args.selftest else None
    make_chart(paths[PRIMARY][(ev.label.isin(["beat", "miss"])).to_numpy()],
               ev[ev.label.isin(["beat", "miss"])], out_dir / "car_beats_vs_misses.png", wm)
    make_alpha_chart(extra["alpha_check"], out_dir / "alpha_check.png", wm)
    if extra["portfolio_series"]:
        make_portfolio_chart(extra["portfolio_series"], extra["portfolio"], out_dir / "long_short_portfolio.png", wm)
    print("\n" + md)
    if not args.selftest and args.update_readme:
        if inject_into_readme(ROOT / "README.md", md):
            print("README.md results section updated.")
    print(f"\nOutputs written to {out_dir}")


if __name__ == "__main__":
    main()
