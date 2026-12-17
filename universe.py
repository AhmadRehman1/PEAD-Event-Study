"""Which stocks are in the study, and when.

core40  - the original fixed list of 40 large caps (today's names, so survivorship bias applies).
sp500   - every stock that was in the S&P 500 at the time of each earnings report, using
          point-in-time membership history (reference/sp500_membership.csv), so companies that
          later dropped out of the index still count while they were in it.
sp1500  - sp500 plus today's S&P 400 (mid cap) and S&P 600 (small cap) members. The mid and
          small cap lists are current, so they still carry survivorship bias.
"""
from __future__ import annotations

from io import StringIO
from pathlib import Path

import pandas as pd

CORE40 = {
    "AAPL": "XLK", "MSFT": "XLK", "NVDA": "XLK", "AVGO": "XLK", "ORCL": "XLK",
    "CRM": "XLK", "ADBE": "XLK", "CSCO": "XLK", "AMD": "XLK", "QCOM": "XLK",
    "GOOGL": "XLC", "META": "XLC", "NFLX": "XLC",
    "AMZN": "XLY", "TSLA": "XLY", "HD": "XLY", "MCD": "XLY", "NKE": "XLY",
    "WMT": "XLP", "PG": "XLP", "KO": "XLP", "COST": "XLP",
    "UNH": "XLV", "JNJ": "XLV", "LLY": "XLV", "PFE": "XLV", "MRK": "XLV", "ABBV": "XLV",
    "JPM": "XLF", "BAC": "XLF", "GS": "XLF", "MS": "XLF", "V": "XLF", "MA": "XLF",
    "CAT": "XLI", "HON": "XLI", "GE": "XLI", "UPS": "XLI",
    "XOM": "XLE", "CVX": "XLE",
}

SECTOR_ETF = {
    "information technology": "XLK", "communication services": "XLC",
    "consumer discretionary": "XLY", "consumer staples": "XLP", "health care": "XLV",
    "financials": "XLF", "industrials": "XLI", "energy": "XLE", "materials": "XLB",
    "real estate": "XLRE", "utilities": "XLU",
}

RENAMED = {
    "FB": "META", "ANTM": "ELV", "FI": "FISV", "PKI": "RVTY", "WLTW": "WTW", "BLL": "BALL",
    "ABC": "COR", "RE": "EG", "FLT": "CPAY", "PEAK": "DOC", "CDAY": "DAY", "UTX": "RTX",
    "COG": "CTRA", "LB": "BBWI", "NLOK": "GEN", "JEC": "J", "HRS": "LHX", "HFC": "DINO",
    "FBHS": "FBIN", "DISCA": "WBD",
}

WIKI = {
    "large": "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
    "mid": "https://en.wikipedia.org/wiki/List_of_S%26P_400_companies",
    "small": "https://en.wikipedia.org/wiki/List_of_S%26P_600_companies",
}

ROOT = Path(__file__).resolve().parent
MEMBERSHIP_FILE = ROOT / "reference" / "sp500_membership.csv"


def yahoo_symbol(ticker: str) -> str:
    return ticker.strip().upper().replace(".", "-")


def wiki_constituents(group: str, cache_dir: Path, refresh: bool) -> pd.DataFrame:
    """Today's members of an S&P index from Wikipedia: ticker + GICS sector. Cached."""
    cache = cache_dir / f"wiki_{group}.csv"
    if cache.exists() and not refresh:
        return pd.read_csv(cache)
    import requests

    html = requests.get(WIKI[group], timeout=30,
                        headers={"User-Agent": "Mozilla/5.0 (PEAD event study; personal research)"}).text
    for tab in pd.read_html(StringIO(html)):
        cols = {str(c).lower(): c for c in tab.columns}
        sym = next((cols[c] for c in cols if "symbol" in c or "ticker" in c), None)
        sec = next((cols[c] for c in cols if "sector" in c), None)
        if sym is not None and sec is not None and len(tab) > 100:
            out = pd.DataFrame({"ticker": tab[sym].astype(str).map(yahoo_symbol),
                                "sector": tab[sec].astype(str).str.strip()})
            cache_dir.mkdir(parents=True, exist_ok=True)
            out.to_csv(cache, index=False)
            print(f"  {group}: {len(out)} current constituents from Wikipedia")
            return out
    raise RuntimeError(f"Could not find the constituents table on {WIKI[group]}")


def sp500_membership() -> pd.DataFrame:
    """Point-in-time S&P 500 membership as (yahoo ticker, start, end) intervals.
    Source: github.com/fja05680/sp500 (MIT licence), compressed from daily lists."""
    iv = pd.read_csv(MEMBERSHIP_FILE, parse_dates=["start", "end"])
    iv["ticker"] = iv["ticker"].map(lambda t: yahoo_symbol(RENAMED.get(t, t)))
    return iv


class Universe:
    def __init__(self, name: str, cache_dir: Path, refresh: bool = False):
        self.name = name
        self.intervals = None
        if name == "core40":
            self.table = pd.DataFrame({"ticker": list(CORE40), "sector_etf": list(CORE40.values()),
                                       "group": "large"})
            return
        if name not in ("sp500", "sp1500"):
            raise ValueError(f"unknown universe {name}")
        self.intervals = sp500_membership()
        groups = ["large"] + (["mid", "small"] if name == "sp1500" else [])
        sectors, rows = {}, []
        for g in groups:
            try:
                w = wiki_constituents(g, cache_dir, refresh)
            except Exception as exc:
                if g == "large":
                    print(f"  ! could not load S&P 500 sectors ({exc}); sector-adjusted returns fall back to SPY")
                    continue
                raise
            for t, s in zip(w.ticker, w.sector):
                sectors.setdefault(t, s)
                if g != "large":
                    rows.append((t, g))
        tickers = sorted(set(self.intervals.ticker) | {t for t, _ in rows})
        cur_group = {t: g for t, g in rows}
        self.table = pd.DataFrame({
            "ticker": tickers,
            "sector_etf": [SECTOR_ETF.get(str(sectors.get(t, "")).lower(), "SPY") for t in tickers],
            "group": [cur_group.get(t, "large") for t in tickers],
        })
        self.current_small_mid = cur_group

    @property
    def tickers(self) -> list[str]:
        return list(self.table.ticker)

    @property
    def sector_map(self) -> dict:
        return dict(zip(self.table.ticker, self.table.sector_etf))

    def tickers_active_between(self, start, end) -> list[str]:
        if self.intervals is None:
            return self.tickers
        iv = self.intervals
        live = iv[(iv.start <= pd.Timestamp(end)) & (iv.end.isna() | (iv.end >= pd.Timestamp(start)))]
        extra = list(getattr(self, "current_small_mid", {}))
        return sorted(set(live.ticker) | set(extra))

    def assign_groups(self, events: pd.DataFrame) -> pd.DataFrame:
        """Keep an event only if the stock was in the universe on the announcement date,
        and label it large / mid / small by the index it belonged to at that time."""
        e = events.copy()
        if self.intervals is None:
            e["group"] = "large"
            return e
        iv = self.intervals
        m = e[["ticker", "announce_date"]].reset_index().merge(iv, on="ticker", how="left")
        inside = (m.start <= m.announce_date) & (m.end.isna() | (m.end >= m.announce_date))
        in_sp500 = set(m.loc[inside, "index"])
        cur = getattr(self, "current_small_mid", {})
        groups = []
        for i, t in zip(e.index, e.ticker):
            groups.append("large" if i in in_sp500 else cur.get(t))
        e["group"] = groups
        return e[e["group"].notna()]
