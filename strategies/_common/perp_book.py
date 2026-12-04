"""Shared daily book for USD-M perpetual ideas of round 5 (Strategy Lab). Not investment advice.

Weights are decided at the close of day t (row t) and held from close t to close t+1. P&L per day = held weight x perp return
- held weight x funding of that day (longs pay positive funding, shorts receive it) - turnover x per-coin perp cost (fee + spread).
Return is on capital equal to the gross notional limit 1 (no leverage).
"""

from __future__ import annotations

import pandas as pd

from binance_costs import side_frac


def closes(data: dict, kind: str = "perp") -> pd.DataFrame:
    return pd.DataFrame({s: d.set_index("timestamp")["close"] for s, d in data.get(kind, {}).items()}).sort_index()


def fundings(data: dict, close: pd.DataFrame) -> pd.DataFrame:
    f = {s: data["fund"][s].set_index("timestamp")["funding"] for s in close.columns if s in data.get("fund", {})}
    return pd.DataFrame(f).reindex(index=close.index, columns=close.columns).fillna(0.0)


def gross_one(w: pd.DataFrame) -> pd.DataFrame:
    g = w.abs().sum(axis=1)
    return w.div(g.where(g > 0), axis=0).fillna(0.0)


def dollar_neutral(score: pd.DataFrame, k: int) -> pd.DataFrame:
    """Long the k HIGHEST scores, short the k lowest, equal weight, gross 1. Needs >= 2k coins that day."""
    r = score.rank(axis=1, method="first")
    n = score.notna().sum(axis=1)
    long = (r > (n - k).values[:, None]) & (n >= 2 * k).values[:, None]
    short = (r <= k) & (n >= 2 * k).values[:, None]
    return gross_one(long.astype(float) - short.astype(float))


def book(weights: pd.DataFrame, data: dict, cost_mult: float = 1.0) -> pd.Series:
    close = closes(data)
    w = weights.reindex(index=close.index, columns=close.columns).fillna(0.0)
    ret = close.pct_change(fill_method=None).fillna(0.0)
    fund = fundings(data, close)
    held = w.shift(1).fillna(0.0)
    turn = w.diff().abs()
    turn.iloc[0] = w.iloc[0].abs()
    cost = sum(turn[s] * side_frac(s, "perp", cost_mult) for s in w.columns)
    out = (held * ret).sum(axis=1) - (held * fund).sum(axis=1) - cost
    return out[close.notna().any(axis=1)].rename("return")
