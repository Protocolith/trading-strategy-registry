# /// script
# requires-python = ">=3.11"
# dependencies = ["monte-neo==0.57.1", "pandas==3.1.1", "numpy==2.5.5", "pyarrow==26.0.1"]
# ///
"""Is a shallow drawdown a merit of the signal? One number per strategy, on the same scale for the whole catalog.

    uv run tools/drawdown_timing.py                    # every entry with positions, resumable
    uv run tools/drawdown_timing.py --only MN-MR-ETF-001,MN-XSM-CRY-003
    python3 tools/drawdown_timing.py --check           # exit 1 when docs/drawdown-timing.md is out of date (CI, no dependencies)

A strategy that is often in cash falls less than the market whatever its signal does. So the positions of the validation
window are shifted in time against the prices (200 evenly spaced circular shifts, at least 5 % of the window). Every copy keeps
the exposure, the turnover, the holding periods and the costs; only the timing is gone. The number is the share of copies whose
maximum drawdown was as shallow as the real one or shallower: near 0 the timing made the drawdown shallow, near 0.5 it is what
the exposure alone gives, near 1 the timing made it worse.

Same data, book, costs and window as the record (reproduce/lab/labecon.py). The recomputed drawdown must match the record
within 0.02, otherwise the row says so. Entries stored only as a return series have no positions to shift.
The data comes from the cache of tools/reproduce.py (fastest: `python3 tools/reproduce.py --prefetch` once, then `--cached`).
Output: evidence/drawdown_timing.csv and docs/drawdown-timing.md.
Not investment advice.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
CSV = ROOT / "evidence" / "drawdown_timing.csv"
DOC = ROOT / "docs" / "drawdown-timing.md"
FIELDS = ["catalog_id", "status", "days", "time_in_market", "max_drawdown", "record_max_drawdown", "shifted_median_max_drawdown",
          "share_as_shallow", "share_as_high_return"]
N_SHIFTS = 200
TOLERANCE = 0.02


def load() -> dict[str, dict[str, str]]:
    if not CSV.is_file():
        return {}
    with CSV.open(newline="", encoding="utf-8") as f:
        return {r["catalog_id"]: r for r in csv.DictReader(f)}


def save(rows: dict[str, dict]) -> None:
    tmp = CSV.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows[k] for k in sorted(rows))
    os.replace(tmp, CSV)


def record(cid: str) -> dict:
    return json.loads((ROOT / "records" / f"{cid}.json").read_text(encoding="utf-8"))["evaluation"]


def family(cid: str) -> str:
    """The signal family: the second part of the id, unless the record corrects it (ids are permanent)."""
    notes = json.loads((ROOT / "records" / f"{cid}.json").read_text(encoding="utf-8")).get("notes", {})
    return notes.get("signal_family") or cid.split("-")[1]


def shift_test(held, ret, fee) -> dict:
    """held, ret: days x instruments; fee per unit of turnover. Shares over the shifted copies, never the strategy itself."""
    import numpy as np

    def outcome(h) -> tuple[float, float]:
        net = (h * ret).sum(1) - np.abs(np.diff(h, axis=0, prepend=h[:1])) @ fee
        eq = np.cumprod(1.0 + net)
        return float((1.0 - eq / np.maximum.accumulate(eq)).max()), float(eq[-1] - 1.0)

    n = len(held)
    lo = max(10, n // 20)
    copies = np.array([outcome(np.roll(held, int(k), axis=0)) for k in np.unique(np.linspace(lo, n - lo, N_SHIFTS).astype(int))])
    dd, total = outcome(held)
    return {"max_drawdown": dd, "shifted_median_max_drawdown": float(np.median(copies[:, 0])),
            "share_as_shallow": float((copies[:, 0] <= dd).mean()), "share_as_high_return": float((copies[:, 1] >= total).mean())}


def one(cid: str, entry: dict, cached: bool = False) -> dict:
    import numpy as np
    import pandas as pd
    import reproduce as rp

    home = rp.cache_home() / "lab"
    view = rp.strategy_view(home, cid, entry["lab_name"])
    os.environ.update(STRATEGY_LAB_HOME=str(home), LAB_STRATS=str(view), LAB_N_TRIALS=str(entry["n_trials"]),
                      LAB_ETF_OHLCV_DIR=str(home / "data_etf_ohlcv"), LAB_DATA_DIR=str(home / "data_wide"))
    sys.path.insert(0, str(rp.LAB_CODE))
    import labcore as lc
    import labecon as le

    mod = lc.load_module(entry["lab_name"])
    meta = mod.META
    row = {"catalog_id": cid, **{k: "" for k in FIELDS[1:]}}
    if meta["kind"] == "returns":
        return {**row, "status": "no_positions"}
    if not cached:
        rp.fetch(home, rp.needs(meta, (view / entry["lab_name"] / "strategy.py").read_text()), True)
    etf = lc.is_etf(meta)
    cut, start = (lc.ETF_SLICES["pre"], lc.ETF_SLICES["disc"]) if etf else (lc.HOLD_START, lc.VAL_START)
    if meta["kind"] == "alpha":
        pan = le._etf_pan(meta, cut) if etf else {s: d for s in meta["universe"] if (d := lc.load_series("spot", s, cut)) is not None}
        held, ret = le._weights(mod, meta, pan)
        venue = "spot" if meta.get("portfolio") == "long_flat" else "perp"
        fee = [(lc.ETF_COMMISSION_BPS + lc.ETF_SLIPPAGE_BPS) / 1e4 if etf else le.side_frac(s, venue, 1.0) for s in held.columns]
        ret = ret.reindex(columns=held.columns)
    else:
        df = lc.etf_frame(meta, cut) if etf else lc.load_series("spot", meta["asset"].split("_")[1], cut)
        ts = pd.DatetimeIndex(df["timestamp"])
        held = pd.DataFrame({"x": np.nan_to_num(mod.signal(df, **meta["params"]))}, index=ts).astype(float).shift(1).fillna(0)
        ret = df.set_index(ts)[["close"]].pct_change().rename(columns={"close": "x"})
        fee = [((lc.ETF_COMMISSION_BPS + lc.ETF_SLIPPAGE_BPS) if etf else (lc.COMMISSION_BPS + lc.SLIPPAGE_BPS)) / 1e4]
    window = held.index >= start
    h, r = held[window].to_numpy(float), ret[window].fillna(0).to_numpy(float)
    if not np.any(h):
        return {**row, "status": "never_traded"}
    t = shift_test(h, r, np.array(fee, float))
    stored = record(cid)["metrics"].get("validation_max_drawdown")
    same = stored is not None and abs(abs(stored) - t["max_drawdown"]) <= TOLERANCE
    return {**row, "status": "ok" if same else ("no_record_value" if stored is None else "differs_from_record"), "days": len(h),
            "time_in_market": f"{float((np.abs(h).sum(1) > 0).mean()):.3f}", "record_max_drawdown": "" if stored is None else f"{abs(stored):.4f}",
            **{k: f"{v:.4f}" for k, v in t.items()}}


FAMILY = {"CAR": "carry signal", "FAC": "factors", "MAC": "intermarket timing", "MR": "mean reversion", "SEA": "calendar",
          "TSM": "trend", "VOL": "volatility", "XSM": "cross-sectional momentum", "XSR": "cross-sectional reversal"}


def median(values: list[float]) -> float:
    v = sorted(values)
    return (v[len(v) // 2] + v[(len(v) - 1) // 2]) / 2


def family_lines(good: list[dict]) -> list[str]:
    """The same medians with every family counted once, so thirty versions of one idea are one row and not thirty."""
    out = ["## One row per family", "",
           "Thirty versions of one idea are not thirty findings. Here every family counts once, by the median of its strategies.", "",
           "| Family | Crypto strategies | Crypto median | ETF strategies | ETF median |", "|---|---|---|---|---|"]
    groups: dict[str, dict[str, list[float]]] = {"CRY": {}, "ETF": {}}
    for r in good:
        market = r["catalog_id"].split("-")[2]
        groups[market].setdefault(family(r["catalog_id"]), []).append(float(r["share_as_shallow"]))
    def cell(v: list[float] | None) -> str:
        return f"{len(v)} | {median(v) + 1e-9:.2f}" if v else "0 | -"  # 1e-9: a half rounds up

    for fam in sorted({*groups["CRY"], *groups["ETF"]}, key=lambda f: FAMILY.get(f, f)):
        out.append(f"| {FAMILY.get(fam, fam)} ({fam}) | {cell(groups['CRY'].get(fam))} | {cell(groups['ETF'].get(fam))} |")
    meds = {m: [median(v) for v in g.values()] for m, g in groups.items()}
    out.append(f"| **Median of the families** | {len(meds['CRY'])} families | **{median(meds['CRY']):.2f}** | {len(meds['ETF'])} families | **{median(meds['ETF']):.2f}** |")
    rest = [float(r["share_as_shallow"]) for r in good if "-CRY-" in r["catalog_id"] and family(r["catalog_id"]) != "XSM"]
    one = median([*rest, median(groups["CRY"]["XSM"])])
    out += ["", f"With only cross-sectional momentum counted once, the crypto median is {one:.2f}. The crypto number stays below the ETF number,",
            "but this is a hint and not proof: there are few families, some have a single strategy, and all crypto records share one",
            "market and the same four years.", ""]
    return out


def page() -> str:
    rows = load()
    usable = [r for r in rows.values() if r["share_as_shallow"]]
    good = [r for r in usable if r["status"] == "ok"]
    passed = {r["catalog_id"] for r in good if record(r["catalog_id"]).get("gate", {}).get("passed")}
    low = lambda rs: sum(float(r["share_as_shallow"]) <= 0.05 for r in rs)  # noqa: E731
    gate = [r for r in good if r["catalog_id"] in passed]
    lines = [
        "# Is the shallow drawdown a merit of the signal?", "",
        "One number per strategy, on the same scale for the whole catalog: the share of time-shifted copies of the strategy whose",
        "maximum drawdown was as shallow as the real one, or shallower. The copies keep the exposure, turnover, holding periods and",
        "costs; only the timing is gone.", "",
        "- **Near 0**: the timing made the drawdown shallow. Almost no copy did as well.",
        "- **Near 0.5**: the drawdown is what this exposure gives with random timing.",
        "- **Near 1**: the timing made the drawdown worse.", "",
        "| Records | Strategies | Median share | Share at most 0.05 | Expected by chance |", "|---|---|---|---|---|",
    ]
    def of(market: str, rs: list) -> list:
        return [r for r in rs if f"-{market}-" in r["catalog_id"]]

    for name, rs in (("ETF, all with positions", of("ETF", good)), ("ETF, passed the validation gate", of("ETF", gate)),
                     ("Crypto, all with positions", of("CRY", good)), ("Crypto, passed the validation gate", of("CRY", gate))):
        v = sorted(float(r["share_as_shallow"]) for r in rs)
        if v:
            med = (v[len(v) // 2] + v[(len(v) - 1) // 2]) / 2
            lines.append(f"| {name} | {len(v)} | {med:.2f} | {low(rs)} | about {0.05 * len(v):.0f} |")
    xsm = [r for r in good if "-CRY-" in r["catalog_id"] and family(r["catalog_id"]) == "XSM"]
    skipped = [r for r in rows.values() if r["status"] != "ok"]
    lines += [
        "", "How to read it:", "",
        "- It is a description of a past window, not a gate. No verdict, ARL or medal in this registry depends on it.",
        "- A maximum drawdown is one event. The number is much noisier than a Sharpe ratio, and copies shifted by similar amounts",
        "  resemble each other, so 200 copies are far fewer than 200 independent tests.",
        "- The records that passed the gate were chosen by their return in the same window, so a low share is partly selection.",
        "- With this many strategies some land below 0.05 by luck: compare with the last column.",
        "- Strategies of one family overlap (see [How many independent results?](independence.md)).",
        f"- Crypto is mostly one idea in one window: {low(xsm)} of its {low(of('CRY', good))} shares at or below 0.05 belong to cross-sectional momentum",
        "  (XSM), all measured on 2021 to 2024. Do not count them as separate findings.", "",
        *family_lines(good),
        "## Every strategy", "",
        "| Strategy | Time in market | Max drawdown | Median of the copies | Share as shallow | Gate |", "|---|---|---|---|---|---|",
    ]
    for r in sorted(good, key=lambda r: (float(r["share_as_shallow"]), r["catalog_id"])):
        cid = r["catalog_id"]
        lines.append(f"| [{cid}](../records/{cid}.json) | {float(r['time_in_market']):.0%} | {float(r['max_drawdown']):.1%} | "
                     f"{float(r['shifted_median_max_drawdown']):.1%} | **{float(r['share_as_shallow']):.2f}** | {'passed' if cid in passed else 'failed'} |")
    if skipped:
        why = {"no_positions": "stored as a return series, no positions to shift", "never_traded": "no position in the window",
               "differs_from_record": "the recomputed drawdown differs from the record by more than 2 points (revised data or another fill rule): left out",
               "no_record_value": "the record has no validation drawdown to compare with: left out"}
        lines += ["", "Not in the table:", ""]
        for s in sorted({r["status"] for r in skipped}):
            lines.append(f"- {why[s]}: {', '.join(sorted(r['catalog_id'] for r in skipped if r['status'] == s))}")
    lines += ["", "Data: [`evidence/drawdown_timing.csv`](../evidence/drawdown_timing.csv). The window is the validation window of each record; no holdout",
              "day is used. Recompute: `uv run tools/drawdown_timing.py`. For your own strategy: `monte-neo verify` prints the same test as",
              "`drawdown_p_value` in `timing_significance`.", "",
              "The question was asked by a reader under the strategy of the day. Not investment advice.", ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated ids; they are recomputed even when present")
    ap.add_argument("--cached", action="store_true", help="do not ask the data server; use after tools/reproduce.py --prefetch")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--page", action="store_true", help="only rewrite the page from the CSV")
    a = ap.parse_args()
    if a.check:
        if not DOC.is_file() or DOC.read_text(encoding="utf-8") != page():
            print("docs/drawdown-timing.md is out of date: run python3 tools/drawdown_timing.py --page")
            return 1
        print("ok: docs/drawdown-timing.md is current")
        return 0
    failed = 0
    if not a.page:
        man = json.loads((ROOT / "reproduce" / "manifest.json").read_text(encoding="utf-8"))["entries"]
        rows = load()
        todo = a.only.split(",") if a.only else [c for c in sorted(man) if c not in rows]
        for i, cid in enumerate(todo, 1):
            try:
                rows[cid] = one(cid, man[cid], a.cached)
                save(rows)
                print(f"[{i}/{len(todo)} {i / len(todo):.0%}] {cid} {rows[cid]['status']} {rows[cid]['share_as_shallow']}", flush=True)
            except Exception as exc:  # one entry never stops the rest; it stays missing and is retried by the next run
                failed += 1
                print(f"[{i}/{len(todo)}] {cid} ERROR {type(exc).__name__}: {str(exc)[:200]}", flush=True)
    DOC.write_text(page(), encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
