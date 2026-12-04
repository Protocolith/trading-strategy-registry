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

META = {"kind": "returns", "round": 5, "title": "Perpetual premium cross-section: long the most discounted perpetuals, short the most stretched premium",
        "family": "basis_arbitrage", "structure": "MN", "data": {"spot": PERPS, "perp": PERPS, "fund": PERPS},
        "params": {"window": 30}, "grid": {"window": [14, 30, 60]}}


def returns(data: dict, window: int = 30, k: int = 3, hold: int = 7, cost_mult: float = 1.0) -> pd.Series:
    """Premium = log(perp / spot); z against its own `window`-day mean. Long the k lowest z, short the k highest; rebalance every `hold` days."""
    p, s = closes(data, "perp"), closes(data, "spot").reindex(columns=closes(data, "perp").columns)
    prem = np.log(p / s.reindex(p.index))
    z = (prem - prem.rolling(window, min_periods=window).mean()) / prem.rolling(window, min_periods=window).std()
    w = dollar_neutral(-z, k)
    keep = pd.Series(np.arange(len(w)) % hold == 0, index=w.index)
    w = w.where(keep, np.nan).ffill().fillna(0.0)
    return book(w, data, cost_mult)
