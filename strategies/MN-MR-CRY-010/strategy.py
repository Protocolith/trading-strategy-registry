"""Strategy Lab round 5 (process and verification: Rostyslav Shcherbyna).

Not investment advice. Parameters are fixed BEFORE any data is looked at (pre-registered, see card.md).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_common"))
from perp_book import book, closes, dollar_neutral, gross_one  # noqa: E402

PERPS = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "LTCUSDT", "LINKUSDT", "DOGEUSDT", "DOTUSDT", "AVAXUSDT", "ATOMUSDT"]

META = {"kind": "returns", "round": 5, "title": "Residual reversal on 12 perpetuals: long recent losers, short recent winners against the equal-weight index",
        "family": "mean_reversion", "structure": "MN", "data": {"perp": PERPS, "fund": PERPS},
        "params": {"lookback": 3}, "grid": {"lookback": [1, 3, 5]}}


def returns(data: dict, lookback: int = 3, hold: int = 5, cost_mult: float = 1.0) -> pd.Series:
    """Residual = coin return minus the equal-weight mean over `lookback` days; weights = minus the demeaned residual, gross 1,
    averaged over `hold` overlapping daily portfolios (lower turnover)."""
    c = closes(data)
    r = np.log(c / c.shift(lookback))
    resid = r.sub(r.mean(axis=1), axis=0)
    w = gross_one(-resid.fillna(0.0))
    w = w.where(r.notna().sum(axis=1) >= 4, 0.0)
    w = gross_one(w.rolling(hold, min_periods=1).mean())
    return book(w, data, cost_mult)
