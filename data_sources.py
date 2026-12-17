"""Downloaders for the bigger runs (hundreds of tickers, Fama-French factors).

Everything is cached one file per ticker under data/, so an interrupted download picks up
where it stopped instead of starting again. Yahoo rate-limits heavy use, so requests are
spaced out and retried after a pause.
"""
from __future__ import annotations

import io
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

FRENCH = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FRENCH_FILES = {"ff3": "F-F_Research_Data_Factors_daily_CSV.zip",
                "mom": "F-F_Momentum_Factor_daily_CSV.zip"}


def _rate_limited(exc: Exception) -> bool:
    text = f"{type(exc).__name__} {exc}".lower()
    return "ratelimit" in text or "rate limit" in text or "too many requests" in text or "429" in text


def _with_retries(fn, what: str, tries: int = 5, pause: int = 60):
    for attempt in range(1, tries + 1):
        try:
            return fn()
        except Exception as exc:
            if _rate_limited(exc) and attempt < tries:
                print(f"  rate-limited on {what}, waiting {pause * attempt}s (attempt {attempt}/{tries})")
                time.sleep(pause * attempt)
                continue
            raise


def parse_earnings_frame(tk: str, raw: pd.DataFrame) -> pd.DataFrame | None:
    """yfinance get_earnings_dates output -> ticker, announce_date, announce_hour, eps_est, eps_act."""
    if raw is None or len(raw) == 0:
        return None
    df = raw.reset_index()
    est_col = next((c for c in df.columns if "estimate" in str(c).lower()), None)
    act_col = next((c for c in df.columns if "reported" in str(c).lower()), None)
    if est_col is None or act_col is None:
        print(f"  ! {tk}: unexpected columns {list(df.columns)}")
        return None
    ts = pd.to_datetime(df.iloc[:, 0])
    ts = ts.dt.tz_localize("America/New_York") if ts.dt.tz is None else ts.dt.tz_convert("America/New_York")
    hour = ts.dt.hour + ts.dt.minute / 60.0
    hour[(ts.dt.hour == 0) & (ts.dt.minute == 0)] = np.nan
    return pd.DataFrame({
        "ticker": tk,
        "announce_date": ts.dt.tz_localize(None).dt.normalize(),
        "announce_hour": hour,
        "eps_est": pd.to_numeric(df[est_col], errors="coerce"),
        "eps_act": pd.to_numeric(df[act_col], errors="coerce"),
    })


def load_earnings_bulk(tickers, cache_dir: Path, limit: int, refresh: bool) -> pd.DataFrame:
    import yfinance as yf

    folder = cache_dir / "earnings"
    folder.mkdir(parents=True, exist_ok=True)
    cols = ["ticker", "announce_date", "announce_hour", "eps_est", "eps_act"]
    todo = [t for t in tickers if refresh or not (folder / f"{t}.csv").exists()]
    if todo:
        print(f"Fetching earnings history for {len(todo)} tickers ({len(tickers) - len(todo)} already cached). "
              f"Roughly {len(todo) // 60 + 1} minutes; safe to stop and re-run, it resumes.")
    for n, tk in enumerate(todo, 1):
        try:
            raw = _with_retries(lambda: yf.Ticker(tk).get_earnings_dates(limit=limit), tk)
            frame = parse_earnings_frame(tk, raw)
        except Exception as exc:
            print(f"  ! {tk}: {type(exc).__name__}: {str(exc)[:80]}")
            frame = None
        (frame if frame is not None else pd.DataFrame(columns=cols)).to_csv(folder / f"{tk}.csv", index=False)
        if n % 50 == 0:
            print(f"  {n}/{len(todo)} done")
        time.sleep(0.4)
    frames = []
    for tk in tickers:
        f = folder / f"{tk}.csv"
        if f.exists():
            d = pd.read_csv(f, parse_dates=["announce_date"])
            if len(d):
                frames.append(d)
    if not frames:
        raise RuntimeError("No earnings data could be fetched.")
    out = pd.concat(frames, ignore_index=True)
    used = out.dropna(subset=["eps_est", "eps_act"]).groupby("ticker").size()
    print(f"earnings coverage: {len(used)}/{len(tickers)} tickers with usable reports "
          f"(median {int(used.median())} reports each)")
    return out


def load_prices_bulk(symbols, start, end, cache_dir: Path, refresh: bool, chunk: int = 100) -> pd.DataFrame:
    """Adjusted closes, one cached CSV per ticker. Tickers Yahoo has nothing for (mostly
    delisted companies) are remembered in _missing.txt so they aren't re-requested."""
    import yfinance as yf

    folder = cache_dir / "prices"
    folder.mkdir(parents=True, exist_ok=True)
    missing_file = folder / "_missing.txt"
    missing = set() if refresh or not missing_file.exists() else set(missing_file.read_text().split())
    todo = [s for s in symbols if s not in missing and (refresh or not (folder / f"{s}.csv").exists())]
    if todo:
        print(f"Downloading prices for {len(todo)} symbols in chunks of {chunk} ...")
    for i in range(0, len(todo), chunk):
        part = todo[i:i + chunk]
        raw = _with_retries(lambda: yf.download(part, start=str(start), end=str(end), auto_adjust=True,
                                                progress=False, threads=True), f"prices chunk {i // chunk + 1}")
        if raw is None or raw.empty:
            close = pd.DataFrame()
        elif isinstance(raw.columns, pd.MultiIndex):
            close = raw["Close"]
        else:
            close = raw[["Close"]].rename(columns={"Close": part[0]})
        for s in part:
            if s in close.columns and close[s].notna().sum() > 0:
                ser = close[s].dropna()
                ser.index = pd.to_datetime(ser.index).tz_localize(None)
                ser.rename(s).to_csv(folder / f"{s}.csv")
            else:
                missing.add(s)
        missing_file.write_text("\n".join(sorted(missing)))
        print(f"  chunk {i // chunk + 1}/{(len(todo) - 1) // chunk + 1} done")
        time.sleep(2)
    series = []
    for s in symbols:
        f = folder / f"{s}.csv"
        if f.exists():
            series.append(pd.read_csv(f, index_col=0, parse_dates=True).iloc[:, 0].rename(s))
    px = pd.concat(series, axis=1).sort_index()
    print(f"prices: {px.shape[1]}/{len(symbols)} symbols available ({len(missing)} with no Yahoo data)")
    return px


def parse_french_csv(text: str) -> pd.DataFrame:
    """Ken French daily CSV: description lines, a header line, then YYYYMMDD rows in percent."""
    lines = text.splitlines()
    header, rows = None, []
    for line in lines:
        parts = [p.strip() for p in line.split(",")]
        if parts and len(parts[0]) == 8 and parts[0].isdigit():
            rows.append(parts)
        elif rows:
            break
        elif len(parts) > 1 and any(p for p in parts[1:]):
            header = parts
    if header is None or not rows:
        raise ValueError("unrecognised Fama-French file layout")
    names = [h for h in header[1:]]
    df = pd.DataFrame([r[1:len(names) + 1] for r in rows], columns=names,
                      index=pd.to_datetime([r[0] for r in rows], format="%Y%m%d"))
    df = df.apply(pd.to_numeric, errors="coerce") / 100.0
    df.columns = [c.strip() for c in df.columns]
    return df


def load_ff_factors(cache_dir: Path, refresh: bool) -> pd.DataFrame:
    """Daily Mkt-RF, SMB, HML, Mom and RF (decimals) from Ken French's data library."""
    cache = cache_dir / "ff_factors_daily.csv"
    if cache.exists() and not refresh:
        return pd.read_csv(cache, index_col=0, parse_dates=True)
    import requests

    parts = []
    for key, name in FRENCH_FILES.items():
        resp = requests.get(FRENCH + name, timeout=60)
        resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
            text = z.read(z.namelist()[0]).decode("latin-1")
        parts.append(parse_french_csv(text))
    ff = parts[0].join(parts[1], how="inner")
    ff = ff.rename(columns={c: "Mom" for c in ff.columns if c.lower().startswith("mom")})
    need = ["Mkt-RF", "SMB", "HML", "Mom", "RF"]
    missing = [c for c in need if c not in ff.columns]
    if missing:
        raise ValueError(f"Fama-French columns missing: {missing} (got {list(ff.columns)})")
    ff = ff[need].dropna()
    cache.parent.mkdir(parents=True, exist_ok=True)
    ff.to_csv(cache)
    print(f"Fama-French factors: {ff.index[0].date()} to {ff.index[-1].date()}")
    return ff
