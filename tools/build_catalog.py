"""Build the human-readable catalog from records/: docs/catalog.md (every record) and the leaderboard and summary
blocks of README.md (between the BEGIN/END markers). Stdlib only.

    python3 tools/build_catalog.py           # write
    python3 tools/build_catalog.py --check   # exit 1 when README.md or docs/catalog.md is out of date (CI)

Ranking: ARL level first (evidence), then validation net Sharpe at doubled costs (robustness to costs), then the
validation net Sharpe. Only records that passed their gate are ranked. A rank is about backtest evidence under
the record's protocol, never a forecast. Not investment advice.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOP = 25
CONTRIB = ROOT / "contributors.json"


def records() -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "records").glob("*.json"))]


def specs() -> dict[str, dict]:
    return {p.name.split(".spec")[0]: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "specs").glob("*.spec.json")}


def num(x, nd=2) -> str:
    return "" if x is None else f"{x:.{nd}f}"


def row(r: dict, sp: dict) -> dict:
    ev, m = r["evaluation"], r["evaluation"].get("metrics", {})
    manifest = json.loads((ROOT / "reproduce" / "manifest.json").read_text())
    cid = r["catalog_id"]
    how = ("`uv run tools/reproduce.py " + cid + "`") if cid in manifest["entries"] else (
        "`monte-neo registry try " + cid + "`" if cid == "MN-TSM-CRY-002" else "not a single strategy")
    return {"id": cid, "name": display_name(sp.get("name", cid), r), "rules": ev.get("arl_rules_version", ""), "asset": r["taxonomy"].get("asset_class", ""), "verdict": ev["verdict"],
            "arl": ev["arl_level"], "gate": bool(ev.get("gate", {}).get("passed")), "x2": m.get("validation_net_sharpe_costs_x2"),
            "sharpe": m.get("validation_net_sharpe"), "dd": m.get("validation_max_drawdown"), "how": how,
            "category": r.get("notes", {}).get("signal_family") or cid.split("-")[1], "signal": r["taxonomy"].get("signal", "")}


def display_name(name: str, r: dict) -> str:
    """A readable name: search candidates and ETF ideas are named by their signal, not by the lab's internal title."""
    tax = r["taxonomy"]
    signal = re.sub(r"\s*\([^()]*\)$", "", tax.get("signal", "")).strip()
    if name.startswith("Search candidate"):
        uni = re.search(r"top \d+ liquid coins", name)
        rev = ", reversed sign" if "sign -1" in name else ""
        return f"{signal[:1].upper()}{signal[1:]}{rev}" + (f", {uni.group(0)}" if uni else "")
    if name.endswith("(ETF daily)") and tax.get("structure") == "single asset":
        return f"{signal[:1].upper()}{signal[1:]}, {name.split()[1]}"
    if name.endswith("(ETF daily)"):
        return f"{signal[:1].upper()}{signal[1:]}, {tax.get('instrument', '')}"
    return name


def rank_key(x: dict):
    return (-x["arl"], -(x["x2"] if x["x2"] is not None else -9), -(x["sharpe"] if x["sharpe"] is not None else -9), x["id"])


def link(x: dict) -> str:
    return f"[{x['id']}](records/{x['id']}.json)"


VERDICT_SHORT = {"PASS": "pass", "PASS_WITH_WARNINGS": "pass, warnings", "NEEDS_MORE_EVIDENCE": "more evidence"}
REPRO = "`uv run tools/reproduce.py "


def leaderboard(rows: list[dict]) -> str:
    ranked = sorted([x for x in rows if x["gate"]], key=rank_key)[:TOP]
    note = " (rows marked * have no public code: result only)" if any(not x["how"].startswith(REPRO) for x in ranked) else ""
    out = [f"Reproduce any row with one command: `uv run tools/reproduce.py <Id>`{note}.",
           "",
           "| # | Strategy | Asset | Verdict | ARL | Sharpe (2x costs) | Max DD |",
           "|---:|---|---|---|:---:|---:|---:|"]
    for i, x in enumerate(ranked, 1):
        dd = f"{abs(x['dd']) * 100:.0f}%" if x["dd"] is not None else ""
        star = "" if x["how"].startswith(REPRO) else " *"
        verdict = VERDICT_SHORT.get(x["verdict"], x["verdict"].lower().replace("_", " "))
        out.append(f"| {i} | {link(x)}{star}<br><sub>{x['name']}</sub> | {x['asset']} | {verdict} | **{x['arl']}** "
                   f"| {num(x['sharpe'])} ({num(x['x2'])}) | {dd} |")
    return "\n".join(out)


def summary(rows: list[dict]) -> str:
    n = len(rows)
    cur = [x for x in rows if x["rules"] == "arl-rules/2"]
    old = [x for x in rows if x["rules"] != "arl-rules/2"]
    arl = Counter(x["arl"] for x in cur)
    ver = Counter(x["verdict"] for x in rows)
    asset = Counter(x["asset"] for x in rows)
    gate = sum(x["gate"] for x in rows)
    repro = sum(x["how"].startswith("`uv run") or x["how"].startswith("`monte-neo") for x in rows)
    top = max(arl)
    lines = [
        f"- **{n} strategies**, {repro} reproducible with one command: "
        + ", ".join(f"{v} {k}" for k, v in sorted(asset.items(), key=lambda kv: -kv[1])) + ".",
        "- Verdicts: " + ", ".join(f"{k} {v}" for k, v in sorted(ver.items(), key=lambda kv: -kv[1])) + ".",
        "- ARL (Alpha Readiness Level, 0-9) under the current rules `arl-rules/2`: " + ", ".join(f"level {k}: {arl[k]}" for k in sorted(arl))
        + f". Highest: **{top}**."
        + (f" ({len(old)} earlier records keep their level under `arl-rules/1`: " + ", ".join(f"{x['id']} {x['arl']}" for x in old) + ".)" if old else ""),
        f"- Lab validation gate passed: {gate} of {n}. A passed gate is a backtest result, not a holdout or live result.",
        "- **No strategy here is proven robust yet.** None has a holdout or forward record above ARL 5. Finding one, together, is the point.",
    ]
    return "\n".join(lines)


def contributors() -> str:
    people = json.loads(CONTRIB.read_text(encoding="utf-8"))["special_thanks"] if CONTRIB.exists() else []
    if not people:
        return ("*No one yet. Be the first: contribute a strategy that reaches **ARL above 5** under its pre-registered protocol "
                "and your name goes here, with a link to your record.*")
    return "\n".join(f"- **{p['name']}** ({p.get('link', '')}): [{p['record']}](records/{p['record']}.json), ARL {p['arl']}" for p in people)


def catalog(rows: list[dict]) -> str:
    out = ["# Catalog: every record", "",
           "Generated by `tools/build_catalog.py` from `records/`; do not edit by hand. Sorted by category, then by ARL and",
           "doubled-cost Sharpe. Sharpe and drawdown are on the validation window of the record. Not investment advice.", "",
           "The category is the second part of the id, unless the record names another one in `notes.signal_family`: ids are permanent,",
           "so a strategy whose code turned out to follow another signal keeps its id and moves to the right category.", ""]
    by_cat: dict[str, list[dict]] = {}
    for x in rows:
        by_cat.setdefault(x["category"], []).append(x)
    names = {"TSM": "Time-series momentum and trend", "MR": "Mean reversion", "XSM": "Cross-sectional momentum", "XSR": "Cross-sectional reversal",
             "FAC": "Factor characteristics", "CAR": "Carry, basis and funding", "SA": "Statistical arbitrage and relative value",
             "SEA": "Seasonality and calendar", "MAC": "Intermarket timing", "VOL": "Volatility timing", "ALC": "Allocation books"}
    for cat in sorted(by_cat, key=lambda c: (-len(by_cat[c]), c)):
        out += [f"## {names.get(cat, cat)} ({cat}, {len(by_cat[cat])})", "",
                "| Id | Strategy | Asset | Verdict | ARL | Gate | Sharpe | Sharpe, 2x costs | Reproduce |", "|---|---|---|---|---:|---|---:|---:|---|"]
        for x in sorted(by_cat[cat], key=rank_key):
            out.append(f"| [{x['id']}](../records/{x['id']}.json) | {x['name']} | {x['asset']} | {x['verdict']} | {x['arl']} | "
                       f"{'passed' if x['gate'] else 'failed'} | {num(x['sharpe'])} | {num(x['x2'])} | {x['how']} |")
        out.append("")
    return "\n".join(out)


def replace_block(text: str, name: str, body: str) -> str:
    pat = re.compile(rf"(<!-- BEGIN {name} -->)\n.*?(<!-- END {name} -->)", re.S)
    if not pat.search(text):
        raise SystemExit(f"README.md has no {name} block")
    return pat.sub(lambda m: m.group(1) + "\n" + body + "\n" + m.group(2), text)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    sp = specs()
    rows = [row(r, sp.get(r["catalog_id"], {})) for r in records()]
    readme_p, cat_p = ROOT / "README.md", ROOT / "docs" / "catalog.md"
    readme = readme_p.read_text(encoding="utf-8")
    new = replace_block(replace_block(replace_block(readme, "SUMMARY", summary(rows)), "LEADERBOARD", leaderboard(rows)), "THANKS", contributors())
    cat = catalog(rows) + "\n"
    stale = [p.name for p, t in ((readme_p, new), (cat_p, cat)) if not p.exists() or p.read_text(encoding="utf-8") != t]
    if a.check:
        if stale:
            print("out of date: " + ", ".join(stale) + " (run python3 tools/build_catalog.py)")
            return 1
        print("catalog and README are current")
        return 0
    readme_p.write_text(new, encoding="utf-8")
    cat_p.write_text(cat, encoding="utf-8")
    print(f"{len(rows)} records; wrote README.md blocks and docs/catalog.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
