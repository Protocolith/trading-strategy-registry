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

META = {"kind": "returns", "round": 5, "title": "Time-series trend long/short on 12 perpetuals, inverse-volatility weights, funding paid",
        "family": "trend_following", "structure": "LS", "data": {"perp": PERPS, "fund": PERPS},
        "params": {"lookback": 60}, "grid": {"lookback": [30, 60, 120]}}


def returns(data: dict, lookback: int = 60, vol_window: int = 20, cost_mult: float = 1.0) -> pd.Series:
    """Sign of the trailing `lookback`-day return per coin, scaled by 1 / 20-day volatility, gross 1. Rebalanced daily (decided at close)."""
    c = closes(data)
    r = c.pct_change(fill_method=None)
    sig = np.sign(c / c.shift(lookback) - 1.0)
    vol = r.rolling(vol_window, min_periods=vol_window).std()
    return book(gross_one(sig / vol), data, cost_mult)
