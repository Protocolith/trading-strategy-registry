# /// script
# requires-python = ">=3.11"
# dependencies = ["monte-neo==0.57.1", "pandas==3.1.1", "numpy==2.5.5", "pyarrow==26.0.1"]
# ///
"""Reproduce one registry entry from scratch: public data, the published strategy code, the same lab pipeline.

    uv run tools/reproduce.py MN-MR-ETF-001            # download data, re-run the validation, compare with the record
    uv run tools/reproduce.py --list                   # every reproducible id
    uv run tools/reproduce.py MN-MR-ETF-001 --json     # machine-readable result

What it does, in order:
  1. reads reproduce/manifest.json: which lab idea the id is, which n_trials the record used, which data it needs;
  2. downloads that data once into a cache (crypto: monthly files of data.binance.vision, checksums checked;
     ETFs: daily adjusted bars of the Yahoo chart API). Market data is never republished by this registry;
  3. runs the published lab code (reproduce/lab) on the published strategy (strategies/<id>/strategy.py):
     the same data slices, costs and Monte-Neo verifier as the original run, with the record's n_trials;
  4. compares verdict, ARL and validation net Sharpe (also at doubled costs) with the record (reproduce/manifest.json\n     holds the same numbers; for MN-TSM-CRY-001, whose record is a holdout result, the lab validation run).

Exit code: 0 reproduced, 1 a difference beyond tolerance, 2 a data or setup error. Re-running resumes: data already
in the cache is not downloaded again, and months the server does not have are asked for only once. Cache: $REGISTRY_CACHE, else ~/.cache/trading-strategy-registry.
Yahoo revises adjusted ETF history when new dividends arrive, so ETF Sharpe ratios may move in the second decimal.
Not investment advice: a backtest re-run, nothing more.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB_CODE = ROOT / "reproduce" / "lab"
MANIFEST = ROOT / "reproduce" / "manifest.json"
SHARPE_TOL = 0.05


def cache_home() -> Path:
    return Path(os.environ.get("REGISTRY_CACHE") or Path.home() / ".cache" / "trading-strategy-registry")


def say(msg: str, quiet: bool) -> None:
    if not quiet:
        print(msg, flush=True)


def strategy_view(home: Path, cid: str, lab_name: str) -> Path:
    """The lab loads strategies by their lab name; copy the published file under that name (copies, not symlinks: Windows)."""
    view = home / "strategies_view"
    (view / lab_name).mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "strategies" / cid).iterdir():
        if f.is_file():
            shutil.copy2(f, view / lab_name / f.name)
    shutil.copytree(ROOT / "strategies" / "_common", view / "_common", dirs_exist_ok=True)
    return view


def needs(meta: dict, source: str = "") -> dict[str, list[str]]:
    """Data the idea reads, plus the benchmark the economics use (BTC for crypto, SPY for ETFs).

    A cross-sectional idea whose code reads funding files itself (fund_<SYM>_1d.parquet) also needs the perpetual
    series of its universe."""
    if meta.get("market") == "etf":
        syms = [meta["asset"], *meta.get("feeds", [])] if meta.get("asset") else list(meta.get("universe", []))
        return {"etf": sorted({*syms, "SPY"})}
    spot, perp = set(), set()
    if meta.get("asset"):
        spot.add(meta["asset"].split("_", 1)[1])
    spot.update(meta.get("universe", []))
    for kind, syms in (meta.get("data") or {}).items():
        (perp if kind in ("perp", "fund") else spot).update(syms)
    if "fund_" in source:
        perp.update(meta.get("universe", []))
    spot.add("BTCUSDT")
    return {"spot": sorted(spot), "perp": sorted(perp)}


def fetch(home: Path, need: dict[str, list[str]], quiet: bool) -> None:
    if "etf" in need:
        sys.path.insert(0, str(LAB_CODE))
        import etf_ohlcv

        for sym in need["etf"]:
            if (Path(etf_ohlcv.OUT) / f"{sym}.parquet").exists():
                continue
            say(f"download {sym} (Yahoo daily, adjusted)", quiet)
            etf_ohlcv.write_symbol(sym, etf_ohlcv.fetch_yahoo(sym))
            time.sleep(1.0)
        return
    cmd = [sys.executable, str(LAB_CODE / "fetch_data.py"), "--root", str(home / "data"), "--start", "2017-08", "--end", "2026-10",
           "--spot", ",".join(need["spot"]), "--perp", ",".join(need["perp"]),
           "--threads", os.environ.get("REPRODUCE_THREADS", "12")]
    say(f"download {len(need['spot'])} spot and {len(need['perp'])} perpetual series from data.binance.vision (cached after the first run)", quiet)
    r = subprocess.run(cmd, stdout=None if not quiet else subprocess.DEVNULL)
    if r.returncode == 1:
        raise RuntimeError("data.binance.vision: checksum mismatch, see data/logs/fetch.log in the cache")


def compare(exp: dict, got: dict) -> list[dict]:
    """exp: the expected values of reproduce/manifest.json (the same numbers as records/<id>.json, rounded)."""
    eco = got.get("economics", {})
    rows = [("verdict", exp["verdict"], got["verdict"], None), ("arl_level", exp["arl_level"], got["arl"], None)]
    if exp.get("validation_net_sharpe") is not None:
        rows.append(("validation_net_sharpe", exp["validation_net_sharpe"], eco.get("validation", {}).get("sharpe"), SHARPE_TOL))
    if exp.get("validation_net_sharpe_costs_x2") is not None:
        rows.append(("validation_net_sharpe_costs_x2", exp["validation_net_sharpe_costs_x2"], eco.get("cost_x2_sharpe_validation"), SHARPE_TOL))
    out = []
    for key, want, have, tol in rows:
        ok = (have is not None and abs(float(have) - float(want)) <= tol) if tol is not None else (want == have)
        out.append({"field": key, "record": want, "reproduced": None if have is None else (round(float(have), 3) if tol else have), "ok": ok})
    return out


def run(cid: str, quiet: bool = False) -> dict:
    man = json.loads(MANIFEST.read_text())["entries"]
    if cid not in man:
        raise SystemExit(f"{cid}: not in reproduce/manifest.json (see --list)")
    e = man[cid]
    home = cache_home() / "lab"
    view = strategy_view(home, cid, e["lab_name"])
    os.environ.update(STRATEGY_LAB_HOME=str(home), LAB_STRATS=str(view), LAB_N_TRIALS=str(e["n_trials"]),
                      LAB_ETF_OHLCV_DIR=str(home / "data_etf_ohlcv"), LAB_DATA_DIR=str(home / "data_wide"))
    sys.path.insert(0, str(LAB_CODE))
    import labcore as lc
    import labstages

    meta = lc.load_module(e["lab_name"]).META
    fetch(home, needs(meta, (view / e["lab_name"] / "strategy.py").read_text()), quiet)
    t0 = time.time()
    say(f"{cid}: prepare data slices and register the hypothesis", quiet)
    prep = labstages.stage_prepare(e["lab_name"])
    (lc.RES / e["lab_name"]).mkdir(parents=True, exist_ok=True)
    (lc.RES / e["lab_name"] / "prepare.json").write_text(json.dumps(prep, indent=1, default=str))
    say(f"{cid}: validation run with n_trials {e['n_trials']} (Monte-Neo verifier)", quiet)
    got = labstages.stage_validation(e["lab_name"])
    cmp_rows = compare(e["expected"], got)
    core_ok = all(r["ok"] for r in cmp_rows if r["field"] in ("verdict", "arl_level"))
    revised = bool(e.get("known_data_revision")) and core_ok and not all(r["ok"] for r in cmp_rows)
    res = {"id": cid, "lab_name": e["lab_name"], "reproduced": all(r["ok"] for r in cmp_rows) or revised, "data_revision": e.get("known_data_revision") if revised else None,
           "comparison": cmp_rows,
           "seconds": round(time.time() - t0, 1), "certificate_id": got.get("certificate_id")}
    out = home / "reports" / f"{cid}.reproduce.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({**res, "result": got}, indent=1, default=str))
    res["report"] = str(out)
    return res


def prefetch(quiet: bool = False) -> None:
    """Download the data of every manifest entry once (one ETF pass, one crypto pass), e.g. for a CI cache."""
    man = json.loads(MANIFEST.read_text())["entries"]
    home = cache_home() / "lab"
    os.environ.update(STRATEGY_LAB_HOME=str(home), LAB_ETF_OHLCV_DIR=str(home / "data_etf_ohlcv"), LAB_DATA_DIR=str(home / "data_wide"))
    etf, spot, perp = set(), set(), set()
    for cid, e in sorted(man.items()):
        view = strategy_view(home, cid, e["lab_name"])
        os.environ["LAB_STRATS"] = str(view)
        sys.path.insert(0, str(LAB_CODE))
        import labcore as lc

        n = needs(lc.load_module(e["lab_name"]).META, (view / e["lab_name"] / "strategy.py").read_text())
        etf.update(n.get("etf", []))
        spot.update(n.get("spot", []))
        perp.update(n.get("perp", []))
    say(f"prefetch: {len(etf)} ETFs, {len(spot)} spot and {len(perp)} perpetual series", quiet)
    if etf:
        fetch(home, {"etf": sorted(etf)}, quiet)
    if spot or perp:
        fetch(home, {"spot": sorted(spot), "perp": sorted(perp)}, quiet)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("id", nargs="?")
    ap.add_argument("--list", action="store_true", help="print every reproducible id")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    ap.add_argument("--prefetch", action="store_true", help="download the data of every entry once (for a cache), then exit")
    a = ap.parse_args()
    if a.prefetch:
        prefetch()
        return 0
    if a.list or not a.id:
        for cid, e in sorted(json.loads(MANIFEST.read_text())["entries"].items()):
            print(f"{cid}  {e['title']}")
        return 0
    try:
        res = run(a.id, quiet=a.json)
    except (RuntimeError, OSError) as exc:
        print(f"{a.id}: setup or data error: {exc}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(res, indent=1))
    else:
        word = "REPRODUCED (verdict and ARL; the provider revised its data)" if res.get("data_revision") else ("REPRODUCED" if res["reproduced"] else "DIFFERENT")
        print(f"\n{a.id}: {word} in {res['seconds']} s")
        for r in res["comparison"]:
            print(f"  {'ok ' if r['ok'] else 'BAD'} {r['field']:32s} record {r['record']!s:22s} reproduced {r['reproduced']}")
        if res.get("data_revision"):
            print(f"  note: {res['data_revision']}")
        print(f"  full report: {res['report']}\n  Not investment advice.")
    return 0 if res["reproduced"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
