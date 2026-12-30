"""Strategy Lab economics: an independent, cost-aware daily P&L for every idea, in plain pandas (no verifier involved).

It answers what the certificates do not: how much of the return is BTC beta, what the net Sharpe is with realistic Binance
costs and with the costs doubled, and how the result splits by calendar year (bull and bear regimes). Funding of perpetual
shorts in the long-short ideas is not modelled (stated in every report). Not investment advice.
"""

from __future__ import annotations

import json
import sys
from typing import Any

import labcore as lc
import numpy as np
import pandas as pd

sys.path.insert(0, str(lc.STRATS / "_common"))
from binance_costs import side_frac  # noqa: E402


def _btc(cut: pd.Timestamp | None) -> pd.Series:
    d = lc.load_series("spot", "BTCUSDT", cut)
    return d.set_index("timestamp")["close"].pct_change()


def decisions(mod, meta: dict[str, Any], pan: dict[str, pd.DataFrame], offset: int = 0, hedge: bool | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Target weights decided at each close (from data up to that close only) and the daily returns of the same columns."""
    close = pd.DataFrame({s: d.set_index("timestamp")["close"] for s, d in pan.items()}).sort_index()
    ret = close.pct_change()
    sc = mod.scores(pan, **{k: v for k, v in meta["params"].items() if k != "horizon"})
    wide = sc.pivot(index="timestamp", columns="symbol", values="score").reindex(close.index)
    if meta.get("portfolio", "long_short") == "long_short":
        r = wide.rank(axis=1, pct=True)
        lo, hi = (r <= 1 / 3).astype(float), (r > 2 / 3).astype(float)
        w = hi.div(hi.sum(axis=1).replace(0, np.nan), axis=0).fillna(0) * 0.5 - lo.div(lo.sum(axis=1).replace(0, np.nan), axis=0).fillna(0) * 0.5
    else:  # long_flat: equal weight of capital over the coins that trade, in cash when the score is not positive
        n = close.notna().sum(axis=1).replace(0, np.nan)
        w = (wide > 0).astype(float).div(n, axis=0).fillna(0)
    if meta.get("hedge_btc") if hedge is None else hedge:
        btc = ret["BTCUSDT"]
        beta = ret.rolling(90).cov(btc).div(btc.rolling(90).var(), axis=0).fillna(0)
        w = w.copy()
        w["BTCUSDT"] = w.get("BTCUSDT", 0) - (w.drop(columns="BTCUSDT", errors="ignore") * beta.drop(columns="BTCUSDT")).sum(axis=1)
    mask = pd.Series((np.arange(len(close)) - offset) % int(meta["horizon"]) == 0, index=close.index)
    return w.where(mask).ffill().fillna(0), ret  # rebalanced every `horizon` days at the close


def _weights(mod, meta: dict[str, Any], pan: dict[str, pd.DataFrame], offset: int = 0, hedge: bool | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Target weights held over each day (decided at the previous close) and the daily returns of the same columns."""
    dec, ret = decisions(mod, meta, pan, offset, hedge)
    return dec.shift(1).fillna(0), ret  # earns from the next bar


def net_returns(name: str, cut: pd.Timestamp | None, cost_mult: float = 1.0, pan: dict | None = None, offset: int = 0, hedge: bool | None = None) -> pd.Series | None:
    mod = lc.load_module(name)
    meta = mod.META
    if meta["kind"] == "alpha":
        if pan is None:
            pan = {s: d for s in meta["universe"] if (d := lc.load_series("spot", s, cut)) is not None}
        held, ret = _weights(mod, meta, pan, offset, hedge)
        venue = "spot" if meta.get("portfolio") == "long_flat" else "perp"
        fee = pd.Series({s: side_frac(s, venue, cost_mult) for s in held.columns})
        cost = held.diff().abs().fillna(0).mul(fee, axis=1).sum(axis=1)
        return ((held * ret.reindex(columns=held.columns).fillna(0)).sum(axis=1) - cost).rename("net")
    if meta["kind"] == "returns":
        try:
            return mod.returns(lc.panel(meta, cut), **meta["params"], **({"cost_mult": cost_mult} if cost_mult != 1.0 else {})).rename("net")
        except TypeError:  # no cost_mult parameter: scale the module's own cost constant instead (funding_carry_basket)
            if cost_mult == 1.0:
                return mod.returns(lc.panel(meta, cut), **meta["params"]).rename("net")
            if not hasattr(mod, "SWITCH_COST"):
                return None  # costs cannot be scaled: the doubled-cost Sharpe stays missing and the gate stays closed
            base = mod.SWITCH_COST
            try:
                mod.SWITCH_COST = base * cost_mult
                return mod.returns(lc.panel(meta, cut), **meta["params"]).rename("net")
            finally:
                mod.SWITCH_COST = base
    df = lc.load_series("spot", meta["asset"].split("_")[1], cut)  # verify kind: the signal file, next-bar fills
    pos = pd.Series(np.nan_to_num(mod.signal(df, **meta["params"])), index=df["timestamp"]).shift(1).fillna(0)
    c = (lc.COMMISSION_BPS + lc.SLIPPAGE_BPS) / 1e4 * cost_mult
    return (pos * df.set_index("timestamp")["close"].pct_change().fillna(0) - pos.diff().abs().fillna(0) * c).rename("net")


def _sharpe(r: pd.Series, ppy: float | None = None) -> float | None:
    r = r.dropna()
    return round(float(r.mean() / r.std() * np.sqrt(ppy or lc.PPY)), 3) if len(r) > 30 and r.std() > 0 else None


def _etf_pan(meta: dict[str, Any], cut: pd.Timestamp) -> dict[str, pd.DataFrame]:
    return {s: d for s in meta["universe"] if (d := lc.load_etf_ohlcv(s, cut)) is not None}


def etf_net_returns(name: str, cut: pd.Timestamp, cost_mult: float = 1.0) -> pd.Series:
    """Round 6: the same independent daily P&L for an ETF idea (next-bar fills, 1 bps commission + 2 bps slippage per side, no short
    financing). Alpha ideas: top third long / bottom third short, rebalanced every horizon days."""
    mod = lc.load_module(name)
    meta = mod.META
    c = (lc.ETF_COMMISSION_BPS + lc.ETF_SLIPPAGE_BPS) / 1e4 * cost_mult
    if meta["kind"] == "alpha":
        held, ret = _weights(mod, meta, _etf_pan(meta, cut))
        cost = held.diff().abs().fillna(0).sum(axis=1) * c
        return ((held * ret.reindex(columns=held.columns).fillna(0)).sum(axis=1) - cost).rename("net")
    df = lc.etf_frame(meta, cut)
    pos = pd.Series(np.nan_to_num(mod.signal(df, **meta["params"])), index=df["timestamp"]).shift(1).fillna(0)
    return (pos * df.set_index("timestamp")["close"].pct_change().fillna(0) - pos.diff().abs().fillna(0) * c).rename("net")


def etf_economics(name: str, n_trials: int) -> dict[str, Any]:
    """Round 6 economics on the pre slice (< 2021-01-01), split at 2015-01-01 into discovery and validation, with costs doubled.
    The benchmark columns keep their crypto names (corr_btc ...) but hold SPY buy-and-hold here."""
    from monte_neo.verify.stats import deflated_sharpe

    cut, split, ppy = lc.ETF_SLICES["pre"], lc.ETF_SLICES["disc"], lc.ETF_PPY
    bench = lc.load_etf_ohlcv("SPY", cut).set_index("timestamp")["close"].pct_change()
    base, dbl = etf_net_returns(name, cut), etf_net_returns(name, cut, 2.0)

    def met(net: pd.Series) -> dict[str, Any]:
        net = net.dropna()
        if len(net) < 60 or net.std() == 0:
            return {"bars": int(len(net))}
        b = bench.reindex(net.index).fillna(0)
        corr = float(np.corrcoef(net, b)[0, 1]) if b.std() > 0 else float("nan")
        beta = float(np.cov(net, b)[0, 1] / b.var()) if b.var() > 0 else float("nan")
        resid = net - beta * b
        eq = (1 + net).cumprod()
        ds = deflated_sharpe(net.to_numpy(float), n_trials=n_trials, periods_per_year=ppy)
        return {"bars": int(len(net)), "sharpe": _sharpe(net, ppy), "total_return": round(float(eq.iloc[-1] - 1), 4), "max_drawdown": round(float((eq / eq.cummax() - 1).min()), 4),
                "corr_btc": round(corr, 3), "beta_btc": round(beta, 3), "beta_share": round(corr**2, 3),
                "alpha_t_vs_btc": round(float(resid.mean() / (resid.std() / np.sqrt(len(resid)))) if resid.std() > 0 else float("nan"), 2),
                "deflated_sharpe": round(float(ds["deflated_sharpe"]), 3), "btc_buyhold_sharpe": _sharpe(b, ppy)}

    val, disc = base[base.index >= split], base[base.index < split]
    out: dict[str, Any] = {"benchmark": "SPY", "validation": met(val), "discovery": met(disc),
                           "cost_x2_sharpe_validation": _sharpe(dbl[dbl.index >= split], ppy), "cost_x2_sharpe_discovery": _sharpe(dbl[dbl.index < split], ppy)}
    out["by_year"] = {str(y): {"sharpe": _sharpe(g, ppy), "return": round(float((1 + g).prod() - 1), 3), "btc_return": round(float((1 + bench.reindex(g.index).fillna(0)).prod() - 1), 3)}
                      for y, g in base.groupby(base.index.year)}
    out["notes"] = ["ETF round 6: daily adjusted bars, next-bar fills, 1 bps commission + 2 bps slippage per side, no short financing; "
                    "'validation' = 2015-2020, 'discovery' = before 2015; *_btc keys hold SPY buy-and-hold here"]
    return out


def metrics(net: pd.Series, bench: pd.Series, n_trials: int) -> dict[str, Any]:
    from monte_neo.verify.stats import deflated_sharpe

    net = net.dropna()
    if len(net) < 60 or net.std() == 0:
        return {"bars": int(len(net))}
    b = bench.reindex(net.index).fillna(0)
    corr = float(np.corrcoef(net, b)[0, 1]) if b.std() > 0 else float("nan")
    beta = float(np.cov(net, b)[0, 1] / b.var()) if b.var() > 0 else float("nan")
    resid = net - beta * b
    t_alpha = float(resid.mean() / (resid.std() / np.sqrt(len(resid)))) if resid.std() > 0 else float("nan")
    eq = (1 + net).cumprod()
    dd = float((eq / eq.cummax() - 1).min())
    ds = deflated_sharpe(net.to_numpy(float), n_trials=n_trials, periods_per_year=lc.PPY)
    return {"bars": int(len(net)), "sharpe": _sharpe(net), "total_return": round(float(eq.iloc[-1] - 1), 4), "max_drawdown": round(dd, 4),
            "corr_btc": round(corr, 3), "beta_btc": round(beta, 3), "beta_share": round(corr**2, 3), "alpha_t_vs_btc": round(t_alpha, 2),
            "deflated_sharpe": round(float(ds["deflated_sharpe"]), 3), "btc_buyhold_sharpe": _sharpe(b)}


def universe_note(name: str) -> str:
    """The wide list holds coins that were delisted later (each one trades until its data ends); the short lists hold today's survivors."""
    wide = set(json.loads((lc.STRATS / "_common" / "wide_universe.json").read_text()))
    if set(lc.load_module(name).META.get("universe") or []) == wide:
        return f"{len(wide)}-coin universe that includes delisted coins while the archive has their data"
    return "survivors-only universe"


def economics(name: str, n_trials: int) -> dict[str, Any]:
    """Cost-aware P&L on everything before the holdout (the holdout is never read), split into discovery and validation, with cost x2."""
    if lc.is_etf(lc.load_module(name).META):
        return etf_economics(name, n_trials)
    cut = lc.HOLD_START
    bench = _btc(cut)
    base, dbl = net_returns(name, cut), net_returns(name, cut, 2.0)
    if base is None:
        return {"note": "no economics available"}
    base.index, bench.index = pd.to_datetime(base.index).tz_localize(None), pd.to_datetime(bench.index).tz_localize(None)
    val, disc = base[base.index >= lc.VAL_START], base[base.index < lc.VAL_START]
    out: dict[str, Any] = {"validation": metrics(val, bench, n_trials), "discovery": metrics(disc, bench, n_trials)}
    if dbl is not None:
        dbl.index = pd.to_datetime(dbl.index).tz_localize(None)
        out["cost_x2_sharpe_validation"] = _sharpe(dbl[dbl.index >= lc.VAL_START])
        out["cost_x2_sharpe_discovery"] = _sharpe(dbl[dbl.index < lc.VAL_START])
    out["by_year"] = {str(y): {"sharpe": _sharpe(g), "return": round(float((1 + g).prod() - 1), 3), "btc_return": round(float((1 + bench.reindex(g.index).fillna(0)).prod() - 1), 3)}
                      for y, g in base.groupby(base.index.year)}
    out["notes"] = [f"daily bars, fills at the next close, per-coin Binance fees + spread (VIP0), no funding on perpetual shorts, {universe_note(name)}"]
    return out
