"""Follow-up tests that address the limitations of the basic beat/miss event study.

- Two surprise measures that don't rely on analyst consensus (which companies can steer):
  the market's own reaction on the announcement (Brandt et al., 2008) and a seasonal
  "standardised unexpected earnings" score that compares EPS with the same quarter a year
  earlier (Bernard and Thomas, 1989).
- A calendar-time long-short portfolio: one return per trading day, so overlapping events
  are handled properly, and a realistic answer to "could you trade it after costs?".
- Minimum detectable effects, multiple-testing corrections, a day-0 timing check and a
  year-by-year breakdown.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

Z_POWER = 1.959964 + 0.841621


def seasonal_sue(earn: pd.DataFrame, min_hist: int = 4, max_hist: int = 8) -> pd.DataFrame:
    """SUE = (EPS - EPS same quarter last year) / std of that change over earlier quarters.
    Uses only reported EPS known at the time, never the consensus estimate."""
    e = (earn.dropna(subset=["eps_act"]).drop_duplicates(["ticker", "announce_date"])
         .sort_values(["ticker", "announce_date"]))
    out = []
    for tk, g in e.groupby("ticker"):
        dates = g["announce_date"].to_numpy()
        eps = g["eps_act"].to_numpy(float)
        diffs = []
        for i in range(len(g)):
            gap = (dates[i] - dates[:i]) / np.timedelta64(1, "D")
            cands = np.where((gap >= 300) & (gap <= 430))[0]
            if len(cands) == 0:
                diffs.append(np.nan)
                out.append((tk, dates[i], np.nan))
                continue
            j = cands[np.argmin(np.abs(gap[cands] - 365))]
            d = eps[i] - eps[j]
            hist = [x for x in diffs[-max_hist:] if not np.isnan(x)]
            sd = np.std(hist, ddof=1) if len(hist) >= min_hist else np.nan
            out.append((tk, dates[i], d / sd if sd and sd > 0 else np.nan))
            diffs.append(d)
    return pd.DataFrame(out, columns=["ticker", "announce_date", "sue"])


def clustered_se(X: np.ndarray, u: np.ndarray, groups: np.ndarray) -> tuple[np.ndarray, int]:
    """Cluster-robust (sandwich) covariance: events in the same cluster may share shocks."""
    xtx_inv = np.linalg.inv(X.T @ X)
    meat = np.zeros((X.shape[1], X.shape[1]))
    labels = pd.Series(groups)
    for idx in labels.groupby(labels).indices.values():
        s = X[idx].T @ u[idx]
        meat += np.outer(s, s)
    G, n, k = labels.nunique(), len(u), X.shape[1]
    c = G / (G - 1) * (n - 1) / (n - k)
    return c * xtx_inv @ meat @ xtx_inv, G


def regress(ev: pd.DataFrame, xcol: str, ycols, clip: float, scale: float, cluster: str | None = None) -> pd.DataFrame:
    """OLS of each CAR column on xcol (clipped). Slope reported per `scale` units of x.
    With `cluster`, also gives a p-value with standard errors clustered on that column
    (e.g. calendar quarter), which allows for events that share market shocks."""
    rows = []
    for ycol in ycols:
        d = ev.dropna(subset=[xcol, ycol])
        if len(d) < 10:
            continue
        x_raw = d[xcol].to_numpy(float)
        x = np.clip(x_raw, -clip, clip)
        y = d[ycol].to_numpy(float)
        r = stats.linregress(x, y)
        row = {"x": xcol, "y": ycol, "n": len(d), "n_clipped": int((np.abs(x_raw) > clip).sum()),
               "effect": r.slope * scale, "se_effect": r.stderr * scale, "r2": r.rvalue ** 2,
               "p": r.pvalue, "mde": Z_POWER * r.stderr * scale}
        if cluster is not None:
            X = np.column_stack([np.ones(len(x)), x])
            u = y - X @ np.array([r.intercept, r.slope])
            V, G = clustered_se(X, u, d[cluster].to_numpy())
            t = r.slope / np.sqrt(V[1, 1])
            row.update({"t_cluster": t, "p_cluster": 2 * stats.t.sf(abs(t), G - 1), "clusters": G,
                        "mde_cluster": Z_POWER * np.sqrt(V[1, 1]) * scale})
        rows.append(row)
    return pd.DataFrame(rows)


def bucket_test(ev: pd.DataFrame, xcol: str, ycol: str, hi: float, lo: float) -> dict:
    d = ev.dropna(subset=[xcol, ycol])
    a = d.loc[d[xcol] > hi, ycol].to_numpy(float)
    b = d.loc[d[xcol] < lo, ycol].to_numpy(float)
    if len(a) < 3 or len(b) < 3:
        return {"n_hi": len(a), "n_lo": len(b)}
    t, p = stats.ttest_ind(a, b, equal_var=False)
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return {"n_hi": len(a), "n_lo": len(b), "mean_hi": a.mean(), "mean_lo": b.mean(),
            "spread": a.mean() - b.mean(), "t": t, "p": p, "mde": Z_POWER * se}


def newey_west_t(x: np.ndarray, lags: int = 10) -> float:
    x = np.asarray(x, float)
    n = len(x)
    u = x - x.mean()
    s = u @ u / n
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (u[k:] @ u[:-k]) / n
    return x.mean() / np.sqrt(s / n) if s > 0 else np.nan


def calendar_time_portfolio(ev: pd.DataFrame, side: pd.Series, rets: pd.DataFrame, bench: str,
                            horizon: int, costs_bps=(5, 10, 20), min_positions: int = 5):
    """Each event becomes a position held from the close of day 0 to day +horizon:
    long the stock (good news) or short it (bad news), hedged with beta x SPY using the beta
    estimated before the event. Every day the portfolio is equally weighted across open
    positions. On days with fewer than `min_positions` open it sits in cash, so a couple of
    stocks can't drive the result (this mostly bites at the very start and end of the sample).
    Returns summary stats and the daily return/turnover series."""
    T = len(rets)
    side = np.asarray(side, float)
    keep = (side != 0) & ~np.isnan(side)
    if not keep.any():
        return None, None
    e = ev.loc[keep]
    s = side[keep]
    R = rets.to_numpy(float)
    rm = rets[bench].to_numpy(float)
    col = rets.columns.get_indexer(e["ticker"])
    days = e["day0_pos"].to_numpy(int)[:, None] + np.arange(1, horizon + 1)[None, :]
    inside = days < T
    days_c = np.minimum(days, T - 1)
    r = R[days_c, col[:, None]] - e["beta"].to_numpy(float)[:, None] * rm[days_c]
    valid = inside & ~np.isnan(r) & (col[:, None] >= 0)
    n = np.zeros(T)
    tot = np.zeros(T)
    np.add.at(n, days_c[valid], 1)
    np.add.at(tot, days_c[valid], (s[:, None] * np.where(valid, r, 0.0))[valid])
    active = n >= min_positions
    w = np.where(valid & active[days_c], s[:, None] / np.maximum(n[days_c], 1), 0.0)
    w_full = np.concatenate([w, np.zeros((len(w), 1))], axis=1)
    prev = np.concatenate([np.zeros((len(w), 1)), w], axis=1)
    when = np.concatenate([days, days[:, -1:] + 1], axis=1)
    turn = np.zeros(T + horizon + 2)
    np.add.at(turn, when.ravel(), np.abs(w_full - prev).ravel())
    first, last = np.argmax(active), T - 1 - np.argmax(active[::-1])
    span = slice(first, last + 1)
    daily = np.where(active, tot / np.where(active, n, 1), 0.0)[span]
    turnover = turn[:T][span]
    idx = rets.index[span]
    mean_to = turnover.mean()
    summary = {"days": len(daily), "pct_days_invested": active[span].mean(), "avg_positions": n[span][active[span]].mean(),
               "ann_return": daily.mean() * 252, "ann_vol": daily.std(ddof=1) * np.sqrt(252),
               "sharpe": daily.mean() / daily.std(ddof=1) * np.sqrt(252), "t_nw": newey_west_t(daily),
               "avg_daily_turnover": mean_to,
               "breakeven_bps": daily.mean() / mean_to * 1e4 if mean_to > 0 else np.nan}
    for c in costs_bps:
        net = daily - c / 1e4 * turnover
        summary[f"sharpe_net_{c}bp"] = net.mean() / net.std(ddof=1) * np.sqrt(252)
        summary[f"ann_return_net_{c}bp"] = net.mean() * 252
    series = pd.DataFrame({"gross": daily, "turnover": turnover}, index=idx)
    return summary, series


def holm(p) -> np.ndarray:
    p = np.asarray(p, float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        adj[i] = running
    return adj


def benjamini_hochberg(p) -> np.ndarray:
    p = np.asarray(p, float)
    m = len(p)
    order = np.argsort(p)[::-1]
    adj = np.empty(m)
    running = 1.0
    for k, i in enumerate(order):
        rank = m - k
        running = min(running, p[i] * m / rank)
        adj[i] = running
    return adj


def timing_diagnostic(ev: pd.DataFrame, path: np.ndarray, pre_days: int) -> pd.DataFrame:
    """Average |abnormal return| on each day around day 0. If day 0 is assigned correctly,
    the biggest moves should land on day 0, not the day before or after."""
    days = [-2, -1, 0, 1, 2]
    col = {d: d + pre_days for d in days}
    ar = {d: np.abs(path[:, col[d]] - path[:, col[d] - 1]) for d in days}
    rows = []
    for name, mask in [("all events", np.ones(len(ev), bool))] + \
                      [(t, (ev["timing"] == t).to_numpy()) for t in ev["timing"].unique()]:
        if mask.sum() < 5:
            continue
        r = {"timing": name, "n": int(mask.sum())}
        for d in days:
            r[f"day {d:+d}"] = ar[d][mask].mean()
        r["peak_day"] = max(days, key=lambda d: r[f"day {d:+d}"])
        rows.append(r)
    return pd.DataFrame(rows)


def by_period(ev: pd.DataFrame, col: str, key: pd.Series, label: str) -> pd.DataFrame:
    rows = []
    for k, g in ev.groupby(key):
        b = g.loc[g.label == "beat", col].dropna().to_numpy()
        m = g.loc[g.label == "miss", col].dropna().to_numpy()
        row = {label: k, "n_beat": len(b), "n_miss": len(m),
               "mean_beat": b.mean() if len(b) else np.nan, "mean_miss": m.mean() if len(m) else np.nan}
        if len(b) >= 3 and len(m) >= 3:
            t, p = stats.ttest_ind(b, m, equal_var=False)
            row.update({"spread": b.mean() - m.mean(), "t": t, "p": p})
        rows.append(row)
    return pd.DataFrame(rows)


def leave_one_out_slopes(ev: pd.DataFrame, xcol: str, ycol: str, group: str, clip: float, scale: float) -> pd.Series:
    """OLS slope of y on clipped x, re-estimated leaving out each group (company) in turn.
    Done from per-group sums, so it costs one pass instead of one regression per company."""
    d = ev.dropna(subset=[xcol, ycol])
    x = np.clip(d[xcol].to_numpy(float), -clip, clip)
    y = d[ycol].to_numpy(float)
    g = pd.DataFrame({"g": d[group].to_numpy(), "n": 1.0, "x": x, "y": y, "xx": x * x, "xy": x * y}).groupby("g").sum()
    tot = g.sum()
    rest = tot - g
    slope = (rest.n * rest.xy - rest.x * rest.y) / (rest.n * rest.xx - rest.x ** 2)
    return slope * scale
