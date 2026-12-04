"""Strategy Lab round 6: ETF daily OHLCV (split/dividend adjusted) from the Yahoo chart API, one parquet per symbol.

Adjustment: open, high, low, close are scaled by adjclose/close (so returns include dividends); volume is kept as is.
Files: strategy_lab/data_etf_ohlcv/<SYM>.parquet (timestamp tz-naive, open, high, low, close, volume) and manifest.json
(first, last, rows, sha256 per symbol). Resumable (symbols already in the manifest are skipped), retries with back-off,
atomic writes, log in strategy_lab/logs/etf_ohlcv.log. The file holds everything Yahoo returns; the Lab loader
(labcore.load_etf_ohlcv) cuts it at 2021-01-01, the sealed period is never read by the r6 stages.

  python scripts/strategy_lab/etf_ohlcv.py fetch [--refresh]
  python scripts/strategy_lab/etf_ohlcv.py status
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HOME = Path(os.environ["STRATEGY_LAB_HOME"]) if os.environ.get("STRATEGY_LAB_HOME") else ROOT / "strategy_lab"
OUT = Path(os.environ.get("LAB_ETF_OHLCV_DIR") or HOME / "data_etf_ohlcv")
LOG = HOME / "logs" / "etf_ohlcv.log"
CATALOG = Path(__file__).resolve().parent / "r6_catalog.json"
UA = {"User-Agent": "Mozilla/5.0 (research script; monte-neo strategy lab)"}


def symbols() -> list[str]:
    uni = json.loads(CATALOG.read_text())["universes"]
    out: list[str] = []
    for syms in (v for v in uni.values() if isinstance(v, list)):  # ALL45 is a derived universe (a text entry)
        out += [s for s in syms if s not in out]
    return out


def log(msg: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{datetime.now(UTC).isoformat(timespec='seconds')} {msg}\n")


def _atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def fetch_yahoo(sym: str, tries: int = 6) -> pd.DataFrame:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1=0&period2={int(time.time()) + 86400}&interval=1d&events=div%2Csplit"
    last: Exception | None = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                j = json.load(r)
            res = j["chart"]["result"][0]
            q = res["indicators"]["quote"][0]
            adj = res["indicators"]["adjclose"][0]["adjclose"]
            df = pd.DataFrame({"timestamp": pd.to_datetime(res["timestamp"], unit="s").normalize(), "open": q["open"], "high": q["high"],
                               "low": q["low"], "close": q["close"], "adjclose": adj, "volume": q["volume"]})
            df = df.dropna(subset=["open", "high", "low", "close", "adjclose"])
            f = df["adjclose"] / df["close"]
            for c in ("open", "high", "low", "close"):
                df[c] = df[c] * f
            df["volume"] = df["volume"].fillna(0).astype("float64")
            df = df.drop(columns="adjclose").drop_duplicates("timestamp").sort_values("timestamp").reset_index(drop=True)
            return df[["timestamp", "open", "high", "low", "close", "volume"]]
        except Exception as e:  # noqa: BLE001 - retry on any network/parse error
            last = e
            log(f"{sym}: try {k + 1}/{tries} failed: {e!r}"[:300])
            time.sleep(min(60, 2 ** (k + 1)))
    raise RuntimeError(f"{sym}: {last}")


def write_symbol(sym: str, df: pd.DataFrame) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{sym}.parquet"
    tmp = p.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, p)
    return {"first": str(df["timestamp"].iloc[0].date()), "last": str(df["timestamp"].iloc[-1].date()), "rows": len(df),
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}


def cmd_fetch(refresh: bool) -> int:
    man_p = OUT / "manifest.json"
    man = json.loads(man_p.read_text()) if man_p.exists() else {}
    syms, failed = symbols(), []
    for i, sym in enumerate(syms, 1):
        if sym in man and (OUT / f"{sym}.parquet").exists() and not refresh:
            print(f"[{i}/{len(syms)}] {sym}: have it ({man[sym]['rows']} rows)", flush=True)
            continue
        try:
            man[sym] = write_symbol(sym, fetch_yahoo(sym))
        except Exception as e:  # noqa: BLE001
            failed.append(sym)
            log(f"FAILED {sym}: {e}")
            print(f"[{i}/{len(syms)}] {sym}: FAILED {e}", flush=True)
            continue
        _atomic(man_p, json.dumps(man, indent=1, sort_keys=True).encode())
        log(f"{sym}: {man[sym]['first']}..{man[sym]['last']} rows={man[sym]['rows']}")
        print(f"[{i}/{len(syms)}] {sym}: {man[sym]['first']}..{man[sym]['last']} ({man[sym]['rows']} rows)", flush=True)
        time.sleep(1.0)
    print("done" if not failed and all(s in man for s in syms) else f"incomplete, failed: {failed}")
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["fetch", "status"])
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    if a.cmd == "status":
        m = json.loads((OUT / "manifest.json").read_text()) if (OUT / "manifest.json").exists() else {}
        print(f"{len(m)}/{len(symbols())} symbols; missing: {[s for s in symbols() if s not in m]}")
        return 0
    return cmd_fetch(a.refresh)


if __name__ == "__main__":
    raise SystemExit(main())
