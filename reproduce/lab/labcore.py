"""Strategy Lab core: data splits, strategy registry, one function per stage. No trading, no keys, no network.

Time is cut into discovery (< 2021-01-01, data from 2017-08), validation (2021-01-01 .. 2024-12-31: bull 2021, bear 2022, recovery 2023-24)
and a sealed holdout (>= 2025-01-01). Round 1 used validation 2023-24 only; its results are archived in results_round1/.
The holdout is only read by ``stage_holdout`` and only for a candidate frozen in a git commit (see freeze.py).
"""

from __future__ import annotations

import hashlib
import importlib.util
import itertools
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HOME_OVERRIDE = os.environ.get("STRATEGY_LAB_HOME")  # set only by lab.py --dry-run/--self-test: everything goes to a scratch folder
LAB = Path(HOME_OVERRIDE) if HOME_OVERRIDE else ROOT / "strategy_lab"
WORK, RES = LAB / "work", LAB / "results"
DATA = LAB / "data" / "processed"
STRATS = Path(os.environ.get("LAB_STRATS") or ROOT / "examples" / "strategies")  # tools/reproduce.py points this at a view of strategies/
VAL_START, HOLD_START = pd.Timestamp("2021-01-01"), pd.Timestamp("2025-01-01")
COMMISSION_BPS, SLIPPAGE_BPS, PPY = 10, 5, 365
AUM_QUOTE = 50_000  # planned capital in USDT for the market-impact and participation checks of the alpha path
SLICES = {"disc": VAL_START, "pre": HOLD_START, "full": None}  # pre = discovery + validation (no holdout)
PROCESS_AUTHOR = "Rostyslav Shcherbyna"
LAB_LEDGER = WORK / "ledger.jsonl"
FUND_FRAC = 0.0  # reserved

# Round 6 (ETF daily, META "market": "etf"). Own slices and costs; crypto constants above stay untouched for crypto ideas.
# There is NO sealed slice: 2021+ was already opened for the ETF book, so it is never prepared, never read, never a holdout.
ETF_SLICES = {"disc": pd.Timestamp("2015-01-01"), "pre": pd.Timestamp("2021-01-01")}
ETF_COMMISSION_BPS, ETF_SLIPPAGE_BPS, ETF_PPY, ETF_AUM = 1, 2, 252, 50_000
ETF_DIR = LAB / "data_etf_ohlcv" if HOME_OVERRIDE else Path(os.environ.get("LAB_ETF_OHLCV_DIR") or LAB / "data_etf_ohlcv")


def is_etf(meta: dict[str, Any]) -> bool:
    return meta.get("market") == "etf"


def slices(meta: dict[str, Any]) -> dict[str, pd.Timestamp | None]:
    return ETF_SLICES if is_etf(meta) else SLICES


def costs(meta: dict[str, Any]) -> tuple[float, float, float, float]:
    """(commission bps, slippage bps, periods per year, aum) of an idea."""
    return (ETF_COMMISSION_BPS, ETF_SLIPPAGE_BPS, ETF_PPY, ETF_AUM) if is_etf(meta) else (COMMISSION_BPS, SLIPPAGE_BPS, PPY, AUM_QUOTE)


def load_etf_ohlcv(sym: str, cut: pd.Timestamp) -> pd.DataFrame | None:
    """Adjusted daily OHLCV of one ETF with timestamp < cut. The cut is applied in the parquet reader, so rows from the cut on are never
    loaded; a cut after 2021-01-01 is refused (round 6 has no holdout)."""
    if cut is None or pd.Timestamp(cut) > ETF_SLICES["pre"]:
        raise PermissionError("ETF round 6: nothing from 2021-01-01 on may be read (no sealed slice, no holdout)")
    p = ETF_DIR / f"{sym}.parquet"
    if not p.exists():
        return None
    df = pd.read_parquet(p, filters=[("timestamp", "<", pd.Timestamp(cut))])
    df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.tz_localize(None)
    return df.sort_values("timestamp").reset_index(drop=True)


def etf_frame(meta: dict[str, Any], cut: pd.Timestamp) -> pd.DataFrame:
    """OHLCV of the traded ETF plus the feeds of META["feeds"] as lower-case columns <symbol>_open ... <symbol>_volume (the verify --feeds
    layout; `verify --feeds` itself needs a quotes table, and load_ohlcv lower-cases column names), aligned to the traded asset's bars,
    forward-filled only, never back-filled."""
    df = load_etf_ohlcv(meta["asset"], cut)
    for f in meta.get("feeds", []):
        d = load_etf_ohlcv(f, cut)
        d = d.set_index("timestamp")[["open", "high", "low", "close", "volume"]].add_prefix(f"{f.lower()}_")
        df = df.join(d, on="timestamp")
        df[list(d.columns)] = df[list(d.columns)].ffill()
    return df


def report_dir(name: str) -> Path:
    """Where report.md goes: next to the strategy normally, in the scratch folder for dry runs (never touch the repo)."""
    d = LAB / "reports" / name if HOME_OVERRIDE else STRATS / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def names() -> list[str]:
    return sorted(p.parent.name for p in STRATS.glob("*/strategy.py"))


def load_module(name: str):
    spec = importlib.util.spec_from_file_location(f"lab_{name}", STRATS / name / "strategy.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def combos(grid: dict[str, list[Any]]) -> list[dict[str, Any]]:
    keys = list(grid)
    return [dict(zip(keys, v)) for v in itertools.product(*grid.values())]


def screened_variants() -> int:
    """Variants screened by the round-4 searches (batches/batch*.json) that did NOT become ideas: they were tried on the
    discovery slice to pick the candidates, so they count as trials too (found 2026-11-26: 6648 screened, 36 kept)."""
    tot = 0
    for f in sorted((LAB / "batches").glob("batch*.json")):
        if "hash" in f.name:
            continue
        b = json.loads(f.read_text())
        tot += int(b.get("screened_variants") or 0) - len(b.get("candidates", []))
    return tot


def lab_trials() -> int:
    """Every variant the Lab tried anywhere: all grids of all ideas plus the screened search variants (n_trials of certificates)."""
    if os.environ.get("LAB_N_TRIALS"):  # reproduction: the n_trials stated in the registry record
        return int(os.environ["LAB_N_TRIALS"])
    return sum(len(combos(load_module(n).META["grid"])) for n in names()) + screened_variants()


def total_trials() -> int:
    """n_trials of every certificate that spans the whole Lab: all crypto variants of all rounds plus the pre-registered ETF grid points."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from etf_ideas import etf_trials

    return lab_trials() + etf_trials()


def load_etf_panel(upto: str, sealed: bool = False):
    """(adjusted close, close) of the ETF track up to a date; 2021+ only with sealed=True (frozen candidate). Crypto loaders are untouched."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import etf_data

    return etf_data.load_panel(upto, sealed=sealed)


def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


DATA_BREAKS = json.loads((Path(__file__).resolve().parent / "data_breaks.json").read_text())["breaks"]
WIDE = Path(os.environ.get("LAB_DATA_DIR") or LAB / "data_wide") / "processed"  # the wide (rounds 4+) archive; set LAB_DATA_DIR to move it to a disk


def load_series(kind: str, sym: str, cut: pd.Timestamp | None) -> pd.DataFrame | None:
    p = DATA / f"{kind}_{sym}_1d.parquet"
    if not p.exists():
        p = WIDE / f"{kind}_{sym}_1d.parquet"
    if not p.exists():
        return None
    df = pd.read_parquet(p)
    df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.tz_localize(None)
    if sym in DATA_BREAKS:  # splice, redenomination or long halt: the instrument ends here (see data_breaks.json); no return across it
        df = df[df["timestamp"] <= pd.Timestamp(DATA_BREAKS[sym]["last_before"])].reset_index(drop=True)
    return df if cut is None else df[df["timestamp"] < cut].reset_index(drop=True)


def membership(symbols: list[str], kind: str = "spot") -> pd.DataFrame:
    """Listing and delisting dates from the full history: a coin whose data stops before the others is treated as delisted
    the day after its last bar (so the survivorship and universe checks see it stop), the rest stay members."""
    full = {s: load_series(kind, s, None) for s in symbols}
    full = {s: d for s, d in full.items() if d is not None and len(d)}
    data_end = pd.Series([d["timestamp"].max() for d in full.values()]).median()  # most coins trade to the end of the archive
    rows = []
    for s, d in full.items():
        last = d["timestamp"].max()
        end = (last + pd.Timedelta(days=1)).date().isoformat() if last < data_end - pd.Timedelta(days=3) else "2100-01-01"
        rows.append((s, d["timestamp"].min().date().isoformat(), end))
    return pd.DataFrame(rows, columns=["symbol", "start", "end"])


def panel(meta: dict[str, Any], cut: pd.Timestamp | None) -> dict[str, dict[str, pd.DataFrame]]:
    return {k: {s: d for s in syms if (d := load_series(k, s, cut)) is not None} for k, syms in meta["data"].items()}


MNDIR = WORK / "mn"  # cwd of the CLI: .monte-neo/registrations.jsonl and oracle.jsonl live here (git-ignored)


def mn(*args: str, cwd: Path | None = None, threads: int = 1, timeout: int = 3600, env_extra: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """Run the monte-neo CLI in a subprocess with limited threads (exit codes 1-2 are verdicts, not failures)."""
    env = {**os.environ, "PYTHONPATH": f"{ROOT / 'src'}{os.pathsep}{os.environ.get('PYTHONPATH', '')}",
           **{k: str(threads) for k in ("OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}, **(env_extra or {})}
    MNDIR.mkdir(parents=True, exist_ok=True)
    return subprocess.run([sys.executable, "-c", "from monte_neo.cli.entry import main; main()", *args],
                          capture_output=True, text=True, env=env, cwd=cwd or MNDIR, timeout=timeout)


def work(name: str) -> Path:
    d = WORK / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def prepare(name: str) -> dict[str, Any]:
    """Write the three data slices of one idea. The sealed slice is written too but only stage_holdout passes it on."""
    mod = load_module(name)
    meta, w = mod.META, work(name)
    info: dict[str, Any] = {}
    etf = is_etf(meta)
    for tag, cut in slices(meta).items():
        if etf and meta["kind"] == "verify":
            df = etf_frame(meta, cut)
            df.to_parquet(w / f"ohlcv_{tag}.parquet")
            info[tag] = {"bars": len(df), "first": str(df.timestamp.iloc[0].date()), "last": str(df.timestamp.iloc[-1].date())}
        elif etf and meta["kind"] == "alpha":
            pan = {s: d for s in meta["universe"] if (d := load_etf_ohlcv(s, cut)) is not None and len(d) > 0}
            long = pd.concat([d.assign(symbol=s) for s, d in pan.items()])[["timestamp", "symbol", "close", "volume"]]
            long.to_parquet(w / f"universe_{tag}.parquet")
            sc = mod.scores(pan, **{k: v for k, v in meta["params"].items() if k != "horizon"})
            sc = sc[sc["symbol"].isin(pan) & sc["score"].notna()]
            sc.to_parquet(w / f"scores_{tag}.parquet")
            listed = [(s, load_etf_ohlcv(s, ETF_SLICES["pre"])["timestamp"].iloc[0].date().isoformat()) for s in pan]  # listing date = first bar
            pd.DataFrame(listed, columns=["symbol", "start"]).assign(end="2100-01-01").to_csv(w / f"membership_{tag}.csv", index=False)
            if meta.get("groups"):  # alpha --groups: robustness by group (symbol, group)
                pd.DataFrame([(x, meta["groups"][x]) for x in pan], columns=["symbol", "group"]).to_csv(w / f"groups_{tag}.csv", index=False)
            info[tag] = {"rows": len(long), "symbols": len(pan)}
        elif meta["kind"] == "verify":
            df = load_series("spot", meta["asset"].split("_")[1], cut)
            df.to_parquet(w / f"ohlcv_{tag}.parquet")
            info[tag] = {"bars": len(df), "first": str(df.timestamp.iloc[0].date()), "last": str(df.timestamp.iloc[-1].date())}
        elif meta["kind"] == "alpha":
            pan = {s: d for s in meta["universe"] if (d := load_series("spot", s, cut)) is not None and len(d) > 0}
            long = pd.concat([d.assign(symbol=s) for s, d in pan.items()])[["timestamp", "symbol", "close", "volume"]]
            long.to_parquet(w / f"universe_{tag}.parquet")
            sc = mod.scores(pan, **{k: v for k, v in meta["params"].items() if k != "horizon"})
            # coins with no bars in this slice and NaN scores carry no information (pandas 3 stack keeps NaN rows)
            sc = sc[sc["symbol"].isin(pan) & sc["score"].notna()]
            sc.to_parquet(w / f"scores_{tag}.parquet")
            membership([s for s in meta["universe"] if s in pan]).to_csv(w / f"membership_{tag}.csv", index=False)  # listing and delisting dates
            info[tag] = {"rows": len(long), "symbols": len(pan)}
        else:
            r = mod.returns(panel(meta, cut), **meta["params"])
            r.index = pd.to_datetime(r.index).tz_localize(None) if r.index.tz is not None else r.index
            r.rename_axis("date").to_csv(w / f"returns_{tag}.csv", header=["return"])
            info[tag] = {"bars": len(r)}
    return info


def _read(p: Path) -> dict[str, Any]:
    return json.loads(Path(p).read_text())


def summarize(cert: dict[str, Any], alpha: dict[str, Any] | None = None) -> dict[str, Any]:
    from monte_neo.readiness import readiness

    rd = readiness(certificate=cert or None, alpha=alpha)
    rep = alpha or cert
    m = rep.get("metrics", {}) or {}
    return {"verdict": rep.get("verdict"), "certificate_id": rep.get("certificate_id"), "arl": rd["level"], "arl_depth": rd.get("depth"), "arl_headline": rd.get("headline"), "arl_provisional": rd.get("provisional"),
            "arl_summary": rd.get("summary"),
            "sharpe": m.get("sharpe_annualized", m.get("sharpe")), "deflated_sharpe": m.get("deflated_sharpe", m.get("dsr")),
            "ic_t_stat": m.get("ic_t_stat"), "mean_ic": m.get("mean_ic"), "total_return": m.get("total_return"),
            "max_drawdown": m.get("max_drawdown"), "bars": m.get("bars"), "timing_p": m.get("timing_p_value"),
            "benchmark_sharpe": m.get("benchmark_sharpe_annualized"), "benchmark_total_return": m.get("benchmark_total_return"),
            "checks": [{"id": c["id"], "status": c["status"], "summary": c.get("summary", "")} for c in rep.get("checks", [])],
            "reasons": rep.get("reasons", [])[:8]}


def add_input_evidence(rep: dict[str, Any], meta: dict[str, Any]) -> list[str]:
    """A returns-only certificate has no price data, so `data_integrity` is "not run" and the ARL falls to 0 by construction.
    Run the same integrity check on the OHLCV the return series was built from and add its row to the evidence (in memory; the
    certificate file is untouched). Honest: it says the INPUT prices are clean, nothing more."""
    import numpy as np
    from monte_neo.verify.checks import data_integrity

    if any(c["id"] == "data_integrity" and c["status"] != "skip" for c in rep.get("checks", [])):
        return []
    worst, found = "pass", []
    for kind in ("spot", "perp"):
        for sym in meta["data"].get(kind, []):
            d = load_series(kind, sym, HOLD_START)
            if d is None:
                continue
            row = data_integrity({k: d[k].to_numpy(float) for k in ("open", "high", "low", "close")}, d["timestamp"])
            if row["status"] != "pass":
                worst = row["status"]
                found.append(f"{kind}_{sym}: {row['summary']}")
    rep.setdefault("checks", []).append({"id": "data_integrity", "category": "integrity", "status": worst, "details": {"scope": "input prices of the return series"},
                                         "summary": "input prices are clean" if not found else "; ".join(found[:3])})
    return ["data_integrity"]


def run_verify(name: str, tag: str, n_trials: int, extra: list[str], threads: int, label: str, html: bool = True) -> dict[str, Any]:
    """Verify one idea on one slice; return the compact record. Certificates stay in strategy_lab/work (git-ignored)."""
    mod = load_module(name)
    meta, w = mod.META, work(name)
    out, cert_p = w / f"{label}.cert.json", w / f"{label}.cert.json"
    if is_etf(meta) and tag not in ETF_SLICES:
        raise PermissionError(f"{name}: ETF round 6 has no '{tag}' slice (no holdout)")
    commission, slippage, ppy, aum = costs(meta)
    base = ["--commission-bps", str(commission), "--slippage-bps", str(slippage), "--periods-per-year", str(ppy)]
    if is_etf(meta) and meta["kind"] == "verify":
        base += ["--side-mode", meta.get("side", "long_flat")]
        if meta.get("positions"):
            base += ["--positions", meta["positions"]]  # composite ideas return weights in [0, 1]
    alpha_p = None
    if meta["kind"] == "verify":
        args = ["verify", "--ohlcv", str(w / f"ohlcv_{tag}.parquet"), "--strategy", str(STRATS / name / "strategy.py"), *base,
                "--n-trials", str(n_trials), "--ledger", str(LAB_LEDGER), "--out", str(out), *extra]
        if html:
            args += ["--html", str(w / f"{label}.html")]
    elif meta["kind"] == "returns":
        args = ["verify", "--returns", str(w / f"returns_{tag}.csv"), "--n-strategies", str(n_trials), "--periods-per-year", str(ppy), "--out", str(out), *extra]
    else:
        alpha_p = w / f"{label}.alpha.json"
        args = ["alpha", "--ohlcv", str(w / f"universe_{tag}.parquet"), "--scores", str(w / f"scores_{tag}.parquet"), "--horizon", str(meta["horizon"]),
                "--n-trials", str(n_trials), "--out", str(alpha_p), "--aum", str(aum),
                "--membership", str(w / f"membership_{tag}.csv"), "--ledger", str(LAB_LEDGER), *extra]
        if meta.get("groups"):
            args += ["--groups", str(w / f"groups_{tag}.csv")]
        # --ledger: the Lab's append-only trial ledger is the evidence for n_trials; without it every basket is capped at
        # ARL 3 (trial_evidence). The larger of the ledger count and --n-trials is used, so the count stays honest.
    r = mn(*args, threads=threads)
    target = alpha_p or out
    if not target.exists():
        raise RuntimeError(f"monte-neo produced no report (exit {r.returncode}): {r.stderr[-600:] or r.stdout[-600:]}")
    rep = _read(target)
    added = add_input_evidence(rep, meta) if meta["kind"] == "returns" else []
    rec = summarize(None, rep) if alpha_p else summarize(rep)
    if added:
        rec["evidence_added"] = added
        rec["arl_scope"] = ("returns-only evidence: the Lab added data_integrity of the input prices; signal-level checks (ic, timing, placebo) cannot run on a "
                            "return series, so the ARL is capped by construction and is not comparable with signal certificates")
    rec.update(slice=tag, n_trials=n_trials, exit_code=r.returncode, report_sha256=sha256_file(target))
    return rec


def run_book(name: str, tag: str, n_trials: int, threads: int, label: str) -> dict[str, Any]:
    """Certify the book a basket idea really trades (book_verify.py: verify --ohlcv universe + weight matrix).

    Same strategy as its score, so the same Lab-wide n_trials and ledger; the side mode follows the book: long_flat only for
    an unhedged long_flat portfolio, long_short otherwise (a BTC hedge or a long-short book holds negative weights)."""
    meta, w = load_module(name).META, work(name)
    if is_etf(meta) and tag not in ETF_SLICES:
        raise PermissionError(f"{name}: ETF round 6 has no '{tag}' slice (no holdout)")
    cut = (ETF_SLICES if is_etf(meta) else SLICES)[tag]
    load = (lambda s: load_etf_ohlcv(s, cut)) if is_etf(meta) else (lambda s: load_series("spot", s, cut))
    parts = [d.assign(symbol=s) for s in meta["universe"] if (d := load(s)) is not None and len(d)]
    table = w / f"book_{tag}.parquet"
    pd.concat(parts)[["timestamp", "symbol", "open", "high", "low", "close", "volume"]].to_parquet(table)
    commission, slippage, ppy, _ = costs(meta)
    side = "long_flat" if meta.get("portfolio", "long_short") == "long_flat" and not meta.get("hedge_btc") else "long_short"
    out = w / f"{label}.book.cert.json"
    r = mn("verify", "--ohlcv", str(table), "--strategy", f"{Path(__file__).resolve().parent / 'book_verify.py'}:signal", "--positions", "weight",
           "--side-mode", side, "--commission-bps", str(commission), "--slippage-bps", str(slippage), "--periods-per-year", str(ppy),
           "--n-trials", str(n_trials), "--ledger", str(LAB_LEDGER), "--out", str(out), threads=threads, env_extra={"LAB_BOOK_IDEA": name})
    if not out.exists():
        raise RuntimeError(f"book verify produced no certificate (exit {r.returncode}): {r.stderr[-600:] or r.stdout[-600:]}")
    rec = summarize(_read(out))
    rec.update(side_mode=side, exit_code=r.returncode, report_sha256=sha256_file(out))
    return rec


def load_version() -> str:
    from monte_neo import __version__

    return __version__
