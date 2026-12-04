"""Certify the book a basket idea really trades with `monte-neo verify` (universe table + weight matrix), not only its score.

`monte-neo alpha` grades a score through its top-minus-bottom quantile portfolio. A Lab basket trades its own book
(labecon._weights: long_flat or long_short, optional BTC hedge, rebalance every `horizon` days). `verify --ohlcv` with a
symbol column and a strategy returning one weight per (timestamp, symbol) row certifies exactly that book. This is the
same strategy, so it is not a new trial: the n_trials stays the Lab-wide count.

    LAB_BOOK_IDEA=r2_channel_basket monte-neo verify --ohlcv book_pre.parquet --strategy book_verify.py:signal --positions weight ...

`signal` is called by Monte-Neo on the long table (and on truncated copies for the look-ahead probes), so it recomputes the
weights from the rows it receives only.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import labcore as lc  # noqa: E402
import labecon  # noqa: E402


def book_table(name: str, cut: pd.Timestamp | None) -> pd.DataFrame:
    """Long OHLCV table (timestamp, symbol, open, high, low, close, volume) of an idea's universe up to `cut`."""
    meta = lc.load_module(name).META
    parts = [d.assign(symbol=s) for s in meta["universe"] if (d := lc.load_series("spot", s, cut)) is not None and len(d)]
    return pd.concat(parts)[["timestamp", "symbol", "open", "high", "low", "close", "volume"]].reset_index(drop=True)


def signal(df: pd.DataFrame) -> np.ndarray:
    mod = lc.load_module(os.environ["LAB_BOOK_IDEA"])
    d = df.copy()
    d["timestamp"] = pd.to_datetime(d["timestamp"])
    if d["timestamp"].dt.tz is not None:
        d["timestamp"] = d["timestamp"].dt.tz_localize(None)
    pan = {s: g.drop(columns="symbol").sort_values("timestamp").reset_index(drop=True) for s, g in d.groupby("symbol")}
    decided, _ = labecon.decisions(mod, mod.META, pan)  # verify applies the one-bar lag itself
    long = decided.stack().rename("w").reset_index()
    long.columns = ["timestamp", "symbol", "w"]
    return d[["timestamp", "symbol"]].merge(long, on=["timestamp", "symbol"], how="left")["w"].fillna(0.0).to_numpy()
