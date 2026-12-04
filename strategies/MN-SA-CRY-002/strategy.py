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

META = {"kind": "returns", "round": 5, "title": "ETH/BTC relative trend: long ETH short BTC perpetual above the moving average of the ratio, the reverse below",
        "family": "relative_value", "structure": "MN", "data": {"perp": ["BTCUSDT", "ETHUSDT"], "fund": ["BTCUSDT", "ETHUSDT"]},
        "params": {"window": 100}, "grid": {"window": [50, 100, 200]}}


def returns(data: dict, window: int = 100, cost_mult: float = 1.0) -> pd.Series:
    """Dollar-neutral (0.5 / -0.5). Signal at close t: log(ETH/BTC) against its `window`-day mean."""
    c = closes(data)
    ratio = np.log(c["ETHUSDT"] / c["BTCUSDT"])
    s = np.sign(ratio - ratio.rolling(window, min_periods=window).mean()).fillna(0.0)
    w = pd.DataFrame({"ETHUSDT": 0.5 * s, "BTCUSDT": -0.5 * s})
    return book(w, data, cost_mult)
