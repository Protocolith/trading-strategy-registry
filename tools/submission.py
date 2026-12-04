# /// script
# requires-python = ">=3.11"
# dependencies = ["monte-neo==0.57.1", "pandas==3.1.1", "numpy==2.5.5", "pyarrow==26.0.1"]
# ///
"""Strategy submissions through a GitHub issue: parse the form, evaluate the strategy, write the registry files.

    python3 tools/submission.py parse --body issue.md --number 12 --created 2026-12-04T15:00:00Z --user alice --out sub.json
    uv run tools/submission.py evaluate --sub sub.json --out result.json      # runs the submitted code (untrusted job)
    python3 tools/submission.py publish --sub sub.json --result result.json   # writes files, ledger, index, catalog
    python3 tools/submission.py comment --sub sub.json --result result.json   # the issue comment (markdown)

Scope of version 1: one instrument, daily bars, `signal(df)` returning a position per bar (as in monte-neo verify):
an ETF (Yahoo daily adjusted bars) or a Binance spot pair. Windows and costs are the catalog's: ETFs discovery before
2015, validation 2015-2020, 1 + 2 bps; crypto discovery 2017-08..2020-12, validation 2021-2024, 10 + 5 bps.
The submitted code is frozen at the issue's creation time (its SHA-256 and that time go on the ledger); the verdict and
ARL come from Monte-Neo with the declared number of variants tried (n_trials). Not investment advice.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB_CODE = ROOT / "reproduce" / "lab"
CATS = {"Trend / time-series momentum (TSM)": "TSM", "Mean reversion (MR)": "MR", "Seasonality / calendar (SEA)": "SEA",
        "Volatility timing (VOL)": "VOL", "Other single-asset rule (OTH)": "OTH"}
MARKETS = {"ETF, daily (Yahoo adjusted bars)": "etf", "Crypto spot, daily (Binance)": "crypto"}
SIDES = {"Long or flat": "long_flat", "Long or short": "long_short"}
MAX_CODE = 20_000
SYMBOL = re.compile(r"^[A-Z0-9.\-]{1,12}$")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fields(body: str) -> dict[str, str]:
    """Issue-form markdown (### Label, blank line, value) -> {label: value}."""
    out, cur, buf = {}, None, []
    for line in body.replace("\r\n", "\n").split("\n"):
        if line.startswith("### "):
            if cur is not None:
                out[cur] = "\n".join(buf).strip()
            cur, buf = line[4:].strip(), []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        out[cur] = "\n".join(buf).strip()
    return out


def code_of(text: str) -> str:
    m = re.search(r"```(?:python|py)?\n(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip() + "\n"


def parse(body: str, number: int, created: str, user: str) -> dict:
    f = fields(body)
    errs = []
    code = code_of(f.get("Strategy code (strategy.py)", ""))
    market = MARKETS.get(f.get("Market", ""))
    side = SIDES.get(f.get("Position style", ""))
    cat = CATS.get(f.get("Category", ""))
    sym = f.get("Instrument", "").strip().upper()
    try:
        n_trials = int(re.sub(r"[^0-9]", "", f.get("Variants tried (n_trials)", "")) or 0)
    except ValueError:
        n_trials = 0
    if "def signal(" not in code:
        errs.append("the code has no `def signal(df)` function")
    if len(code) > MAX_CODE:
        errs.append(f"the code is longer than {MAX_CODE} characters")
    if re.search(r"^\s*(import|from)\s+(os|sys|subprocess|socket|urllib|requests|http|shutil|pathlib)\b", code, re.M):
        errs.append("the code imports a module that touches files, processes or the network; only numpy, pandas and math are allowed")
    if not market:
        errs.append("choose a market")
    if not side:
        errs.append("choose a position style")
    if not cat:
        errs.append("choose a category")
    if not SYMBOL.match(sym):
        errs.append("the instrument must be one ticker, e.g. SPY or BTCUSDT")
    if market == "crypto" and not sym.endswith("USDT"):
        errs.append("a crypto instrument is a Binance spot USDT pair, e.g. BTCUSDT")
    if n_trials < 1:
        errs.append("state how many variants you tried (a whole number, 1 or more)")
    boxes = f.get("Confirmations", "")
    if boxes.count("[x]") + boxes.count("[X]") < 3:
        errs.append("tick all three confirmations")
    name = re.sub(r"\s+", " ", f.get("Strategy name", "")).strip()[:120] or f"Submission {number}"
    return {"issue": number, "created_at": created, "user": user, "name": name, "author": f.get("Author name (as it should appear)", user).strip()[:80],
            "author_link": f.get("Author link (optional)", "").strip()[:200], "hypothesis": f.get("Hypothesis and reference", "").strip()[:4000],
            "market": market, "side": side, "category": cat, "symbol": sym, "n_trials": n_trials, "code": code,
            "code_sha256": sha(code.encode()), "errors": errs}


def lab_name(sub: dict) -> str:
    return f"user_issue_{sub['issue']}"


def module_text(sub: dict) -> str:
    """The published strategy.py: a header with META (from the form) and the submitted code unchanged below it."""
    asset = sub["symbol"] if sub["market"] == "etf" else f"spot_{sub['symbol']}"
    meta = {"kind": "verify", "title": sub["name"], "family": f"community_{sub['category'].lower()}", "asset": asset, "side": sub["side"],
            "params": {}, "grid": {}, **({"market": "etf"} if sub["market"] == "etf" else {})}
    head = (f'"""{sub["name"]}. Submitted in issue #{sub["issue"]} by {sub["author"]} on {sub["created_at"]}; code SHA-256 '
            f'{sub["code_sha256"]} (the code below this header, unchanged). MIT. Not investment advice."""\n\n'
            f"META = {json.dumps(meta)}\n\n# ---- submitted code ----\n")
    return head + sub["code"]


def evaluate(sub: dict) -> dict:
    """Run the lab pipeline (data slices, costs, Monte-Neo verify, economics) on the submitted code."""
    if sub["errors"]:
        return {"status": "invalid", "errors": sub["errors"]}
    home = Path(os.environ.get("REGISTRY_CACHE") or Path.home() / ".cache" / "trading-strategy-registry") / "submissions" / str(sub["issue"])
    view = home / "strategies_view"
    shutil.rmtree(home, ignore_errors=True)
    (view / lab_name(sub)).mkdir(parents=True)
    (view / lab_name(sub) / "strategy.py").write_text(module_text(sub))
    shutil.copytree(ROOT / "strategies" / "_common", view / "_common")
    os.environ.update(STRATEGY_LAB_HOME=str(home), LAB_STRATS=str(view), LAB_N_TRIALS=str(sub["n_trials"]),
                      LAB_ETF_OHLCV_DIR=str(home / "data_etf_ohlcv"), LAB_DATA_DIR=str(home / "data_wide"))
    sys.path.insert(0, str(ROOT / "tools"))
    sys.path.insert(0, str(LAB_CODE))
    import labstages
    import reproduce

    meta = {"market": sub["market"], "asset": sub["symbol"] if sub["market"] == "etf" else f"spot_{sub['symbol']}"}
    try:
        reproduce.fetch(home, reproduce.needs(meta), quiet=True)
        prep = labstages.stage_prepare(lab_name(sub))
        import labcore as lc

        (lc.RES / lab_name(sub)).mkdir(parents=True, exist_ok=True)
        (lc.RES / lab_name(sub) / "prepare.json").write_text(json.dumps(prep, default=str))
        got = labstages.stage_validation(lab_name(sub))
        regs = (lc.MNDIR / ".monte-neo" / "registrations.jsonl").read_text().splitlines()
        reg = json.loads(regs[-1])
    except Exception as exc:  # the strategy or the data failed: reported to the author, nothing is published
        return {"status": "failed", "errors": [f"{type(exc).__name__}: {str(exc)[:600]}"]}
    eco = got.get("economics", {})
    return {"status": "evaluated", "verdict": got["verdict"], "arl": got["arl"], "arl_depth": got.get("arl_depth"),
            "arl_headline": got.get("arl_headline"), "arl_summary": got.get("arl_summary"), "certificate_id": got.get("certificate_id"),
            "gate_open": bool(got.get("gate_open")), "economics": eco, "registration": {"id": prep["registration"], "hash": reg.get("hash"), "at": reg.get("at")},
            "checks": [{"id": c["id"], "status": c["status"], "summary": c.get("summary", "")} for c in got.get("checks", [])][:20]}


def fmt(x, nd=3):
    return None if x is None else round(float(x), nd)


def next_id(cat: str, asset: str) -> str:
    pre = f"MN-{cat}-{asset}-"
    nums = [int(p.stem.rsplit("-", 1)[1]) for p in (ROOT / "records").glob(f"{pre}*.json")]
    return f"{pre}{max(nums or [0]) + 1:03d}"


def publish(sub: dict, res: dict) -> str:
    """Write strategy, card, record, spec and manifest entry; freeze and record on the ledger; rebuild index and catalog."""
    etf = sub["market"] == "etf"
    cid = next_id(sub["category"], "ETF" if etf else "CRY")
    code = module_text(sub).encode()
    d = ROOT / "strategies" / cid
    d.mkdir(parents=True, exist_ok=True)
    (d / "strategy.py").write_bytes(code)
    (d / "card.md").write_text(f"# {sub['name']}\n\n**Author:** {sub['author']}" + (f" ({sub['author_link']})" if sub["author_link"] else "")
                               + f". Submitted in issue #{sub['issue']} on {sub['created_at']}.\n\n> Not investment advice.\n\n## Hypothesis and reference\n\n"
                               + sub["hypothesis"] + f"\n\n## Declared trials\n\n{sub['n_trials']} variants tried before submission.\n")
    eco = res["economics"]
    val, dis = eco.get("validation", {}), eco.get("discovery", {})
    bench = "spy" if etf else "btc"
    m = {"validation_net_sharpe": fmt(val.get("sharpe")), "validation_net_sharpe_costs_x2": fmt(eco.get("cost_x2_sharpe_validation")),
         "validation_deflated_sharpe": fmt(val.get("deflated_sharpe")), "validation_max_drawdown": fmt(val.get("max_drawdown")),
         "validation_total_return": fmt(val.get("total_return")), f"{bench}_buy_and_hold_sharpe": fmt(val.get("btc_buyhold_sharpe")),
         "discovery_net_sharpe": fmt(dis.get("sharpe")), "discovery_net_sharpe_costs_x2": fmt(eco.get("cost_x2_sharpe_discovery"))}
    m = {k: v for k, v in m.items() if v is not None}
    splits = ({"discovery": "inception..2014-12", "validation": "2015-01..2020-12", "holdout": "forward record after the submission"}
              if etf else {"discovery": "2017-08..2020-12", "validation": "2021-01..2024-12", "holdout": "forward record after the submission"})
    rec = {"schema_version": "strategy-evaluation/1", "catalog_id": cid, "visibility": "public",
           "taxonomy": {"return_source": "community submission", "signal": sub["name"], "structure": "single asset", "asset_class": "etf" if etf else "crypto",
                        "instrument": sub["symbol"], "horizon": "days", "rules_version": "catalog-rules/1"},
           "protocol": {"preregistration_sha256": res["registration"]["hash"], "data_manifest_sha256": None, "spec_sha256": None,
                        "n_trials": sub["n_trials"], "splits": splits, "holdout_opened": None},
           "evaluation": {"verifier": "monte-neo", "verifier_version": "0.57.1", "arl_rules_version": (re.search(r"arl-rules/\d+", res.get("arl_headline") or "") or [None])[0] or "arl-rules/2",
                          "verdict": res["verdict"], "arl_level": res["arl"], "arl_depth": res.get("arl_depth"), "certificate_id": res.get("certificate_id"), "metrics": m,
                          "gate": {"name": "Strategy Lab validation gate", "criteria": "not REJECT, positive edge, positive net Sharpe also at doubled costs", "passed": res["gate_open"]}},
           "outcome_summary": f"{res['verdict']}, ARL {res['arl']}: community submission (issue #{sub['issue']}), validation net Sharpe "
                              f"{m.get('validation_net_sharpe')}. Backtest only. Not investment advice.",
           "notes": {"submitted_by": sub["author"], "github_user": sub["user"], "issue": sub["issue"], "frozen_at": sub["created_at"],
                     "code_sha256_submitted": sub["code_sha256"], "arl_summary": res.get("arl_summary"),
                     "n_trials_basis": "declared by the author in the submission form", "reproduce": f"uv run tools/reproduce.py {cid}"},
           "license": "CC-BY-4.0"}
    spec = {"catalog_id": cid, "name": sub["name"], "rules": {"title": sub["name"], "asset": sub["symbol"], "side": sub["side"], "author": sub["author"]},
            "params": {}, "code": {"path": f"strategies/{cid}/strategy.py", "sha256": sha(code), "license": "MIT", "interfaces": ["signal"]},
            "data": {"source": "Yahoo chart API, daily adjusted bars (not republished)" if etf else "data.binance.vision monthly files (not republished)"},
            "costs": {"commission_bps": 1 if etf else 10, "slippage_bps": 2 if etf else 5, "periods_per_year": 252 if etf else 365},
            "reproduce": {"command": f"uv run tools/reproduce.py {cid}", "lab_name": lab_name(sub), "n_trials": sub["n_trials"]},
            "deploy": {"binance_spot_testnet": False, "why": "community submission: deploy after a forward record"}}
    (ROOT / "records" / f"{cid}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    (ROOT / "specs" / f"{cid}.spec.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n")
    man_p = ROOT / "reproduce" / "manifest.json"
    man = json.loads(man_p.read_text())
    man["entries"][cid] = {"lab_name": lab_name(sub), "n_trials": sub["n_trials"], "title": sub["name"],
                           "expected": {"verdict": res["verdict"], "arl_level": res["arl"], "validation_net_sharpe": m.get("validation_net_sharpe"),
                                        "validation_net_sharpe_costs_x2": m.get("validation_net_sharpe_costs_x2")}}
    man["entries"] = dict(sorted(man["entries"].items()))
    man_p.write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    if res["arl"] > 5:
        cp = ROOT / "contributors.json"
        c = json.loads(cp.read_text())
        c["special_thanks"].append({"name": sub["author"], "link": sub["author_link"] or f"https://github.com/{sub['user']}", "record": cid, "arl": res["arl"]})
        cp.write_text(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
    ledger(cid, rec, spec, sub)
    for tool in ("build_index.py", "build_catalog.py"):
        subprocess.run([sys.executable, str(ROOT / "tools" / tool)], check=True, stdout=subprocess.DEVNULL)
    return cid


def _protocolith(cmd: str, body: dict) -> dict:
    p = ROOT / f".{cmd}.json"
    p.write_text(json.dumps(body))
    try:
        r = subprocess.run(["uvx", "--from", "protocolith==0.7.0", "protocolith", cmd, "--store", str(ROOT / "ledger"), "--json", str(p)],
                           capture_output=True, text=True, check=True)
    finally:
        p.unlink(missing_ok=True)
    return json.loads(r.stdout)


def ledger(cid: str, rec: dict, spec: dict, sub: dict) -> None:
    ev = rec["evaluation"]
    fz = _protocolith("freeze", {"protocol_id": cid, "version": "1", "spec_file": f"specs/{cid}.spec.json",
                                 "code_ref": {"path": spec["code"]["path"], "sha256": spec["code"]["sha256"], "license": "MIT"},
                                 "submitted_code_sha256": sub["code_sha256"], "submitted_at": sub["created_at"], "issue": sub["issue"],
                                 "gate": f"{ev['gate']['name']}: {ev['gate']['criteria']}", "n_trials": sub["n_trials"], "splits": rec["protocol"]["splits"]})
    psha = fz.get("protocol_sha256") or fz.get("body", {}).get("protocol_sha256")
    _protocolith("record", {"protocol_sha256": psha, "run_id": f"{cid}-validation-v1", "deviations": [],
                            "status": "PASSED_UNDER_PROTOCOL" if ev["gate"]["passed"] else "NEGATIVE_RESULT_UNDER_PROTOCOL",
                            "outcome": {"verdict": ev["verdict"], "arl_level": str(ev["arl_level"]), "gate": "lab-validation", "passed": ev["gate"]["passed"]},
                            "sources": [{"id": f"specs/{cid}.spec.json", "sha256": sha((ROOT / "specs" / f"{cid}.spec.json").read_bytes())},
                                        {"id": f"records/{cid}.json", "sha256": sha((ROOT / "records" / f"{cid}.json").read_bytes())},
                                        {"id": spec["code"]["path"], "sha256": spec["code"]["sha256"]}],
                            "reproduction_level": f"public MIT code and public data; one command: uv run tools/reproduce.py {cid}",
                            "claim_boundary": ("Community submission evaluated on public historical data the author could see before submitting; "
                                               "n_trials is declared, not verified. Only a forward record after the submission time is out of sample. "
                                               "Backtest; not investment advice.")})


def comment(sub: dict, res: dict, cid: str | None = None) -> str:
    if res["status"] != "evaluated":
        items = "\n".join(f"- {e}" for e in res.get("errors", []))
        return (f"Thanks for the submission. It could not be evaluated yet:\n\n{items}\n\nEdit the issue to fix it; the bot runs again on every edit.\n\n"
                "*Not investment advice.*")
    eco, val = res["economics"], res["economics"].get("validation", {})
    rows = [("Verdict", res["verdict"]), ("ARL", f"{res['arl']} ({res.get('arl_summary') or ''})"), ("Validation net Sharpe", fmt(val.get("sharpe"), 2)),
            ("Sharpe at doubled costs", fmt(eco.get("cost_x2_sharpe_validation"), 2)), ("Max drawdown", fmt(val.get("max_drawdown"), 3)),
            ("Lab gate", "passed" if res["gate_open"] else "failed"), ("n_trials (declared)", sub["n_trials"]), ("Code SHA-256", f"`{sub['code_sha256'][:16]}...`")]
    table = "\n".join(f"| {k} | {v} |" for k, v in rows)
    bad = [c for c in res.get("checks", []) if c["status"] in ("fail", "warn")]
    checks = "\n".join(f"- {c['status']}: {c['id']}: {c['summary']}" for c in bad[:10]) or "- none"
    tail = (f"\n\nThe bot prepared it as **{cid}** (branch `submission/issue-{sub['issue']}`); a maintainer merges it with one click." if cid else "")
    return (f"Evaluated by Monte-Neo on the catalog windows with your declared n_trials.\n\n| | |\n|---|---|\n{table}\n\n**Warnings and failures:**\n{checks}{tail}\n\n"
            "Failures are published like successes. A level above ARL 5 needs a forward record after this submission. *Not investment advice.*")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["parse", "evaluate", "publish", "comment"])
    ap.add_argument("--body")
    ap.add_argument("--number", type=int)
    ap.add_argument("--created")
    ap.add_argument("--user")
    ap.add_argument("--sub")
    ap.add_argument("--result")
    ap.add_argument("--cid")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "parse":
        out = parse(Path(a.body).read_text(), a.number, a.created, a.user)
    else:
        sub = json.loads(Path(a.sub).read_text())
        if a.cmd == "evaluate":
            out = evaluate(sub)
        elif a.cmd == "publish":
            print(publish(sub, json.loads(Path(a.result).read_text())))
            return 0
        else:
            print(comment(sub, json.loads(Path(a.result).read_text()), a.cid))
            return 0
    Path(a.out).write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out[k] for k in ("status", "errors", "verdict", "arl") if k in out}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
